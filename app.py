"""Punto de entrada y raíz de composición de la aplicación.

create_app() es una fábrica (Application Factory): construye la app y arma el
grafo de objetos una sola vez —almacenamiento -> repositorios -> servicios ->
recursos— inyectando cada dependencia por constructor. Ningún componente crea
sus propias dependencias, por eso las pruebas pueden usar otra BD fácilmente.
"""
from flask import Flask
from flask_restful import Api

from config import Config
from core.security import AuthService, StaticTokenProvider
from endpoints.auth import AuthenticationResource
from endpoints.categories import CategoryListResource, CategoryResource
from endpoints.favorites import FavoritesResource
from endpoints.products import ProductListResource, ProductResource
from services.category_service import CategoryService
from services.favorite_service import FavoriteService
from services.product_service import ProductService
from storage.json_storage import JsonStorage
from storage.repositories import CategoryRepository, FavoriteRepository, ProductRepository


def create_app(config=None):
    config = config or Config.from_env()

    app = Flask(__name__)
    app.config["APP_CONFIG"] = config

    # --- Datos
    storage = JsonStorage(config.db_path)
    product_repo = ProductRepository(storage)
    category_repo = CategoryRepository(storage)
    favorite_repo = FavoriteRepository(storage)

    # --- Lógica de negocio
    auth = AuthService(
        users={config.api_username: config.api_password},
        token_provider=StaticTokenProvider(config.api_token),
    )
    products = ProductService(product_repo)
    categories = CategoryService(category_repo)
    favorites = FavoriteService(favorite_repo, product_repo)

    # --- HTTP
    api = Api(app)
    api.add_resource(AuthenticationResource, "/auth",
                     resource_class_kwargs={"auth": auth})
    api.add_resource(ProductListResource, "/products",
                     resource_class_kwargs={"auth": auth, "service": products})
    api.add_resource(ProductResource, "/products/<int:product_id>",
                     resource_class_kwargs={"auth": auth, "service": products})
    api.add_resource(CategoryListResource, "/categories",
                     resource_class_kwargs={"auth": auth, "service": categories})
    api.add_resource(CategoryResource, "/categories/<int:category_id>",
                     resource_class_kwargs={"auth": auth, "service": categories})
    api.add_resource(FavoritesResource, "/favorites",
                     resource_class_kwargs={"auth": auth, "service": favorites})
    return app


if __name__ == "__main__":
    cfg = Config.from_env()
    create_app(cfg).run(debug=cfg.debug)
