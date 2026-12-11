# Back-End Development — Songs Service

A Flask REST API backed by MongoDB and PyMongo. This service is the Songs microservice in the IBM Back-End Development Capstone.

## Requirements

- Python 3.12 or newer
- MongoDB 6.0 or newer
- Dependencies in `requirements.txt`

## Configuration

Set the MongoDB connection details as environment variables. Do not commit credentials.

| Variable | Purpose |
| --- | --- |
| `MONGODB_SERVICE` | MongoDB host or hostname |
| `MONGODB_PORT` | Optional MongoDB port |
| `MONGODB_USERNAME` | Optional database username |
| `MONGODB_PASSWORD` | Optional database password |
| `MONGODB_AUTH_SOURCE` | Authentication database; defaults to `admin` |

Example for a local MongoDB instance:

```bash
export MONGODB_SERVICE=127.0.0.1
export MONGODB_PORT=27017
export MONGODB_USERNAME=root
export MONGODB_PASSWORD='your-password'
export MONGODB_AUTH_SOURCE=admin
python app.py
```

The application connects to the `songs` database and `songs` collection. The 20 starter records in `backend/data/songs.json` are inserted only when the collection is empty. Existing records are never dropped or overwritten at startup.

The Flask app can be imported without MongoDB configured so that route tests can run without a database. Database-backed requests return HTTP 503 until a MongoDB connection is configured.

## API

| Method | Endpoint | Success response |
| --- | --- | --- |
| GET | `/health` | `200 {"status":"OK"}` |
| GET | `/count` | `200 {"count":20}` (initial data) |
| GET | `/song` | `200 {"songs":[...]}` |
| POST | `/song` | `201` with inserted ID |
| GET | `/song/{id}` | `200` with song; `404` if missing |
| PUT | `/song/{id}` | `200` with updated song; `404` if missing |
| DELETE | `/song/{id}` | `204`; `404` if missing |

A song has the following shape:

```json
{
  "id": 1,
  "title": "Song title",
  "lyrics": "Song lyrics"
}
```

## Run tests

```bash
python -m pip install -r requirements.txt
pytest
```

The test suite uses an isolated in-memory collection implementation. It validates the REST contract without requiring a running MongoDB server. A configured MongoDB instance is still required to run the service with persistent data.
