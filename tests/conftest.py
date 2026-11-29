import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SEED = {
    "products": [
        {"id": 1, "name": "T-Shirt", "price": 20.99, "category": "men"},
        {"id": 2, "name": "Dress", "price": 45.99, "category": "women"},
        {"id": 3, "name": "Socks", "price": 7.99, "category": "kids"},
    ],
    "categories": [
        {"id": 1, "name": "men"},
        {"id": 2, "name": "women"},
        {"id": 3, "name": "kids"},
    ],
    "favorites": [],
}

@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "db.json"
    path.write_text(json.dumps(SEED, indent=4), encoding="utf-8")
    return path


@pytest.fixture
def app(db_path):
    from app import create_app
    from config import Config

    application = create_app(Config(db_path=db_path))
    application.config["TESTING"] = True
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    """Obtiene el token como lo haría un cliente real: haciendo login (D1 corregido)."""
    r = client.post("/auth", json={"username": "student", "password": "desingp"})
    return {"Authorization": r.get_json()["token"]}


def read_db(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
