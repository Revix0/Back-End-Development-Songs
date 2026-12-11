"""MongoDB-backed REST API for songs."""

import json
import os
from pathlib import Path

from bson import json_util
from flask import jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from . import app

DATA_FILE = Path(__file__).resolve().parent / "data" / "songs.json"


def _mongo_client():
    """Build a MongoDB client from the lab's environment variables."""
    service = os.getenv("MONGODB_SERVICE")
    if not service:
        return None

    port = os.getenv("MONGODB_PORT")
    username = os.getenv("MONGODB_USERNAME")
    password = os.getenv("MONGODB_PASSWORD")
    auth_source = os.getenv("MONGODB_AUTH_SOURCE", "admin")

    host = f"{service}:{port}" if port else service
    if username and password:
        return MongoClient(
            host=host,
            username=username,
            password=password,
            authSource=auth_source,
            serverSelectionTimeoutMS=3000,
        )
    return MongoClient(host=host, serverSelectionTimeoutMS=3000)


def _get_collection():
    """Return the configured MongoDB songs collection, or None in test mode."""
    client = getattr(app, "mongo_client", None)
    if client is None:
        return None
    return client.songs.songs


def _seed_collection(collection):
    """Load starter songs only when the collection is empty."""
    if collection.count_documents({}) == 0:
        with DATA_FILE.open(encoding="utf-8") as file:
            songs = json.load(file)
        if songs:
            collection.insert_many(songs)


def parse_json(data):
    """Convert MongoDB values such as ObjectId into JSON-compatible values."""
    return json.loads(json_util.dumps(data))


# Initialize MongoDB when configured. Importing the Flask app without a
# database is supported so unit tests can exercise routes independently.
try:
    app.mongo_client = _mongo_client()
    if app.mongo_client is not None:
        app.mongo_client.admin.command("ping")
        _seed_collection(_get_collection())
except PyMongoError:
    app.logger.exception("Could not connect to MongoDB")
    app.mongo_client = None


@app.route("/health", methods=["GET"])
def healthz():
    return jsonify(status="OK"), 200


@app.route("/count", methods=["GET"])
def count():
    collection = _get_collection()
    if collection is None:
        return jsonify(count=0), 200
    try:
        return jsonify(count=collection.count_documents({})), 200
    except PyMongoError:
        app.logger.exception("Could not count songs")
        return jsonify(message="database unavailable"), 503


@app.route("/song", methods=["GET"])
def songs():
    collection = _get_collection()
    if collection is None:
        return jsonify(songs=[]), 200
    try:
        return jsonify(songs=parse_json(list(collection.find({})))), 200
    except PyMongoError:
        app.logger.exception("Could not list songs")
        return jsonify(message="database unavailable"), 503


@app.route("/song", methods=["POST"])
def create_song():
    collection = _get_collection()
    if collection is None:
        return jsonify(message="database unavailable"), 503

    song = request.get_json(silent=True)
    if not isinstance(song, dict) or "id" not in song:
        return jsonify(message="request body must be a JSON object containing id"), 400

    try:
        if collection.find_one({"id": song["id"]}):
            return jsonify(Message=f"song with id {song['id']} already present"), 302
        result = collection.insert_one(song)
        return jsonify({"inserted id": parse_json(result.inserted_id)}), 201
    except PyMongoError:
        app.logger.exception("Could not create song")
        return jsonify(message="database unavailable"), 503


@app.route("/song/<int:id>", methods=["GET"])
def get_song_by_id(id):
    collection = _get_collection()
    if collection is None:
        return jsonify(message="database unavailable"), 503
    try:
        song = collection.find_one({"id": id})
        if song is None:
            return jsonify(message=f"song with id {id} not found"), 404
        return jsonify(parse_json(song)), 200
    except PyMongoError:
        app.logger.exception("Could not retrieve song")
        return jsonify(message="database unavailable"), 503


@app.route("/song/<int:id>", methods=["PUT"])
def update_song(id):
    collection = _get_collection()
    if collection is None:
        return jsonify(message="database unavailable"), 503

    song = request.get_json(silent=True)
    if not isinstance(song, dict):
        return jsonify(message="request body must be a JSON object"), 400
    song.pop("_id", None)
    song["id"] = id

    try:
        existing = collection.find_one({"id": id})
        if existing is None:
            return jsonify(message="song not found"), 404

        collection.update_one({"id": id}, {"$set": song})
        updated = collection.find_one({"id": id})
        return jsonify(parse_json(updated)), 200
    except PyMongoError:
        app.logger.exception("Could not update song")
        return jsonify(message="database unavailable"), 503


@app.route("/song/<int:id>", methods=["DELETE"])
def delete_song(id):
    collection = _get_collection()
    if collection is None:
        return jsonify(message="database unavailable"), 503
    try:
        result = collection.delete_one({"id": id})
        if result.deleted_count == 0:
            return jsonify(message="song not found"), 404
        return "", 204
    except PyMongoError:
        app.logger.exception("Could not delete song")
        return jsonify(message="database unavailable"), 503
