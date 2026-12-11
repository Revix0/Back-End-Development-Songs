"""API contract tests using an isolated in-memory Mongo-compatible collection."""

import copy
import json
from pathlib import Path

import pytest

from backend import app


class InsertResult:
    inserted_id = "test-object-id"


class DeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class FakeCollection:
    def __init__(self):
        self.documents = [
            {**song, "_id": f"object-{song['id']}"}
            for song in json.loads(
                (Path(__file__).parents[1] / "backend/data/songs.json").read_text()
            )
        ]

    def count_documents(self, query):
        return len(self.documents)

    def find(self, query):
        return iter(copy.deepcopy(self.documents))

    def find_one(self, query):
        return copy.deepcopy(next(
            (doc for doc in self.documents if doc.get("id") == query.get("id")),
            None,
        ))

    def insert_one(self, document):
        stored = {**copy.deepcopy(document), "_id": "new-object-id"}
        self.documents.append(stored)
        return InsertResult()

    def update_one(self, query, update):
        document = next(
            (doc for doc in self.documents if doc.get("id") == query.get("id")),
            None,
        )
        if document is not None:
            document.update(copy.deepcopy(update.get("$set", {})))

    def delete_one(self, query):
        document = next(
            (doc for doc in self.documents if doc.get("id") == query.get("id")),
            None,
        )
        if document is None:
            return DeleteResult(0)
        self.documents.remove(document)
        return DeleteResult(1)


@pytest.fixture()
def collection(monkeypatch):
    fake = FakeCollection()
    monkeypatch.setattr(app, "mongo_client", object(), raising=False)
    monkeypatch.setattr("backend.routes._get_collection", lambda: fake)
    return fake


@pytest.fixture()
def client(collection):
    return app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "OK"}


def test_count(client):
    response = client.get("/count")
    assert response.status_code == 200
    assert response.get_json() == {"count": 20}


def test_list_songs(client):
    response = client.get("/song")
    assert response.status_code == 200
    assert len(response.get_json()["songs"]) == 20


def test_get_song_by_id(client):
    response = client.get("/song/1")
    assert response.status_code == 200
    assert response.get_json()["id"] == 1


def test_get_missing_song(client):
    response = client.get("/song/999")
    assert response.status_code == 404
    assert response.get_json()["message"] == "song with id 999 not found"


def test_create_song(client):
    response = client.post(
        "/song", json={"id": 21, "title": "New song", "lyrics": "New lyrics"}
    )
    assert response.status_code == 201
    assert response.get_json()["inserted id"] == "new-object-id"


def test_create_duplicate_song(client):
    response = client.post(
        "/song", json={"id": 1, "title": "Duplicate", "lyrics": "Duplicate lyrics"}
    )
    assert response.status_code == 302
    assert response.get_json()["Message"] == "song with id 1 already present"


def test_update_song(client):
    response = client.put(
        "/song/1", json={"title": "Updated title", "lyrics": "Updated lyrics"}
    )
    assert response.status_code == 200
    assert response.get_json()["title"] == "Updated title"
    assert response.get_json()["id"] == 1


def test_update_missing_song(client):
    response = client.put("/song/999", json={"title": "Missing"})
    assert response.status_code == 404


def test_delete_song(client):
    response = client.delete("/song/1")
    assert response.status_code == 204
    assert response.data == b""


def test_delete_missing_song(client):
    response = client.delete("/song/999")
    assert response.status_code == 404
