import json

import pytest

from storage.json_storage import JsonStorage, StorageError
from storage.repositories import CategoryRepository, FavoriteRepository, ProductRepository
from tests.conftest import read_db


@pytest.fixture
def storage(db_path):
    return JsonStorage(db_path)


def test_archivo_inexistente_lanza_error_claro(tmp_path):
    with pytest.raises(StorageError):
        JsonStorage(tmp_path / "no_existe.json")


def test_json_invalido_lanza_error_claro(tmp_path):
    bad = tmp_path / "db.json"
    bad.write_text("{ no es json", encoding="utf-8")
    with pytest.raises(StorageError):
        JsonStorage(bad)


def test_lectura_devuelve_copias(storage):
    products = ProductRepository(storage)
    products.list().append({"id": 99})
    products.get(1)["name"] = "cambiado"
    assert [p["id"] for p in products.list()] == [1, 2, 3]
    assert products.get(1)["name"] == "T-Shirt"


def test_add_asigna_max_mas_uno_y_persiste(storage, db_path):
    products = ProductRepository(storage)
    products.remove(lambda p: p["id"] == 2)
    new = products.add({"name": "Cap", "category": "men", "price": 9.0})
    assert new["id"] == 4
    assert [p["id"] for p in read_db(db_path)["products"]] == [1, 3, 4]


def test_escritura_no_deja_temporales(storage, db_path):
    CategoryRepository(storage).add({"name": "girls"})
    assert [p.name for p in db_path.parent.iterdir()] == ["db.json"]
    json.loads(db_path.read_text(encoding="utf-8"))  # sigue siendo JSON válido


def test_categorias_por_nombre_sin_distinguir_mayusculas(storage):
    categories = CategoryRepository(storage)
    assert categories.get_by_name("MEN")["id"] == 1
    assert categories.remove_by_name(" Women ") == 1
    assert categories.get_by_name("women") is None


def test_favoritos_sin_id_propio(storage):
    favorites = FavoriteRepository(storage)
    assert favorites.add({"user_id": 1, "product_id": 2}) == {"user_id": 1, "product_id": 2}
    assert favorites.exists(1, 2)
    assert favorites.remove_pair(1, 2) == 1
    assert not favorites.exists(1, 2)
