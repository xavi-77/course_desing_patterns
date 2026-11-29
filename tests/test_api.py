import json

import pytest

from tests.conftest import read_db

PROTECTED_GETS = ["/products", "/products/1", "/categories", "/categories/1", "/favorites"]


class TestAuth:
    def test_login_ok_devuelve_token(self, client):
        r = client.post("/auth", json={"username": "student", "password": "desingp"})
        assert r.status_code == 200
        assert r.get_json()["token"]

    def test_login_credenciales_invalidas(self, client):
        r = client.post("/auth", json={"username": "student", "password": "mala"})
        assert r.status_code == 401

    def test_token_del_login_es_aceptado(self, client):  # D1
        token = client.post("/auth", json={"username": "student", "password": "desingp"}).get_json()["token"]
        assert client.get("/products", headers={"Authorization": token}).status_code == 200

    @pytest.mark.parametrize("url", PROTECTED_GETS)
    def test_sin_token_401(self, client, url):
        assert client.get(url).status_code == 401

    @pytest.mark.parametrize("url", PROTECTED_GETS)
    def test_token_invalido_401(self, client, url):
        assert client.get(url, headers={"Authorization": "otro"}).status_code == 401

    def test_crear_producto_exige_token(self, client):  # D2
        r = client.post("/products", json={"name": "Cap", "category": "men", "price": 9})
        assert r.status_code == 401

class TestProducts:
    def test_listar(self, client, auth_headers):
        r = client.get("/products", headers=auth_headers)
        assert r.status_code == 200
        assert [p["id"] for p in r.get_json()] == [1, 2, 3]

    def test_obtener_por_id(self, client, auth_headers):
        r = client.get("/products/2", headers=auth_headers)
        assert r.status_code == 200
        assert r.get_json()["name"] == "Dress"

    def test_producto_inexistente_404(self, client, auth_headers):
        assert client.get("/products/999", headers=auth_headers).status_code == 404

    def test_filtrar_por_categoria_sin_distinguir_mayusculas(self, client, auth_headers):
        r = client.get("/products?category=MEN", headers=auth_headers)
        assert [p["name"] for p in r.get_json()] == ["T-Shirt"]

    def test_crear(self, client, auth_headers):
        r = client.post("/products", json={"name": "Cap", "category": "men", "price": 9}, headers=auth_headers)
        assert r.status_code == 201
        assert r.get_json()["product"]["name"] == "Cap"

    def test_crear_guarda_una_sola_vez(self, client, auth_headers, db_path):  # D3
        client.post("/products", json={"name": "Cap", "category": "men", "price": 9}, headers=auth_headers)
        assert [p["name"] for p in read_db(db_path)["products"]].count("Cap") == 1

    def test_ids_unicos_tras_huecos(self, db_path, auth_headers):  # D4
        # Con un hueco (id 2 borrado), len()+1 repetiría el id 3.
        from app import create_app
        from config import Config

        data = read_db(db_path)
        data["products"] = [p for p in data["products"] if p["id"] != 2]
        db_path.write_text(json.dumps(data), encoding="utf-8")
        client = create_app(Config(db_path=db_path)).test_client()

        r = client.post("/products", json={"name": "Cap", "category": "men", "price": 9}, headers=auth_headers)
        assert r.get_json()["product"]["id"] == 4
        ids = [p["id"] for p in read_db(db_path)["products"]]
        assert len(ids) == len(set(ids))

    def test_respuesta_crear_usa_message(self, client, auth_headers):  # D5
        r = client.post("/products", json={"name": "Cap", "category": "men", "price": 9}, headers=auth_headers)
        assert "message" in r.get_json()

    def test_crear_sin_campos_400(self, client, auth_headers):
        r = client.post("/products", json={"name": "Cap"}, headers=auth_headers)
        assert r.status_code == 400


class TestCategories:
    def test_listar(self, client, auth_headers):
        r = client.get("/categories", headers=auth_headers)
        assert [c["name"] for c in r.get_json()] == ["men", "women", "kids"]

    def test_obtener_por_id(self, client, auth_headers):
        assert client.get("/categories/2", headers=auth_headers).get_json()["name"] == "women"

    def test_categoria_inexistente_404(self, client, auth_headers):
        assert client.get("/categories/99", headers=auth_headers).status_code == 404

    def test_crear(self, client, auth_headers, db_path):
        r = client.post("/categories", json={"name": "girls"}, headers=auth_headers)
        assert r.status_code == 201
        assert "girls" in [c["name"] for c in read_db(db_path)["categories"]]

    def test_crear_duplicada_409(self, client, auth_headers):  # D6
        assert client.post("/categories", json={"name": "men"}, headers=auth_headers).status_code == 409

    def test_eliminar_por_nombre(self, client, auth_headers, db_path):
        r = client.delete("/categories", json={"name": "kids"}, headers=auth_headers)
        assert r.status_code == 200
        assert "kids" not in [c["name"] for c in read_db(db_path)["categories"]]

    def test_eliminar_inexistente_404(self, client, auth_headers):
        assert client.delete("/categories", json={"name": "nope"}, headers=auth_headers).status_code == 404

    def test_eliminar_por_id(self, client, auth_headers):  # D7
        assert client.delete("/categories/3", headers=auth_headers).status_code == 200


class TestFavorites:
    def test_listar_vacio(self, client, auth_headers):
        r = client.get("/favorites", headers=auth_headers)
        assert r.status_code == 200
        assert r.get_json() == []

    def test_agregar_persiste(self, client, auth_headers, db_path):  # D8
        r = client.post("/favorites", json={"user_id": 1, "product_id": 2}, headers=auth_headers)
        assert r.status_code == 201
        assert read_db(db_path)["favorites"] == [{"user_id": 1, "product_id": 2}]
        assert client.get("/favorites", headers=auth_headers).get_json() == [{"user_id": 1, "product_id": 2}]

    def test_eliminar(self, client, auth_headers, db_path):  # D9
        client.post("/favorites", json={"user_id": 1, "product_id": 2}, headers=auth_headers)
        r = client.delete("/favorites", json={"user_id": 1, "product_id": 2}, headers=auth_headers)
        assert r.status_code == 200
        assert read_db(db_path)["favorites"] == []

    def test_favorito_de_producto_inexistente_404(self, client, auth_headers):  # D10
        r = client.post("/favorites", json={"user_id": 1, "product_id": 999}, headers=auth_headers)
        assert r.status_code == 404


class TestValidacionYErrores:
    def test_errores_de_validacion_detallados(self, client, auth_headers):
        r = client.post("/products", json={"name": " ", "price": "abc"}, headers=auth_headers)
        assert r.status_code == 400
        assert r.get_json()["errors"] == {
            "name": "must be a non-empty string",
            "category": "is required",
            "price": "must be a number",
        }

    def test_precio_negativo_400(self, client, auth_headers):
        r = client.post("/products", json={"name": "x", "category": "men", "price": -1}, headers=auth_headers)
        assert r.status_code == 400

    def test_cuerpo_que_no_es_objeto_400(self, client, auth_headers):
        r = client.post("/products", json=[1, 2], headers=auth_headers)
        assert r.status_code == 400

    def test_acepta_formulario_como_reqparse(self, client, auth_headers):
        r = client.post("/products", data={"name": "Cap", "category": "men", "price": "9.5"}, headers=auth_headers)
        assert r.status_code == 201
        assert r.get_json()["product"]["price"] == 9.5

    def test_post_sobre_item_405(self, client, auth_headers):
        assert client.post("/products/1", json={}, headers=auth_headers).status_code == 405

    def test_login_sin_cuerpo_401(self, client):
        assert client.post("/auth").status_code == 401

    def test_acepta_bearer(self, client, auth_headers):
        headers = {"Authorization": "Bearer " + auth_headers["Authorization"]}
        assert client.get("/products", headers=headers).status_code == 200

    def test_categoria_creada_se_devuelve(self, client, auth_headers):
        r = client.post("/categories", json={"name": "girls"}, headers=auth_headers)
        assert r.get_json()["category"] == {"id": 4, "name": "girls"}

    def test_categoria_duplicada_sin_distinguir_mayusculas(self, client, auth_headers):
        assert client.post("/categories", json={"name": "MEN"}, headers=auth_headers).status_code == 409

    def test_favorito_duplicado_409(self, client, auth_headers):
        body = {"user_id": 1, "product_id": 2}
        client.post("/favorites", json=body, headers=auth_headers)
        assert client.post("/favorites", json=body, headers=auth_headers).status_code == 409

    def test_eliminar_favorito_inexistente_404(self, client, auth_headers):
        r = client.delete("/favorites", json={"user_id": 1, "product_id": 2}, headers=auth_headers)
        assert r.status_code == 404

    def test_los_cambios_se_ven_en_peticiones_siguientes(self, client, auth_headers):
        client.post("/products", json={"name": "Cap", "category": "men", "price": 9}, headers=auth_headers)
        names = [p["name"] for p in client.get("/products?category=men", headers=auth_headers).get_json()]
        assert names == ["T-Shirt", "Cap"]
