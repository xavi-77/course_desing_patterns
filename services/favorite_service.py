from core.errors import ConflictError, NotFoundError
from core.validation import Field, validate

FAVORITE_SCHEMA = {
    "user_id": Field("int", min_value=1),
    "product_id": Field("int", min_value=1),
}


class FavoriteService:
    def __init__(self, favorites, products):
        self._favorites = favorites
        self._products = products

    def list(self):
        return self._favorites.list()

    def add(self, payload):
        data = validate(payload, FAVORITE_SCHEMA)
        if self._products.get(data["product_id"]) is None:  # D10
            raise NotFoundError("Product not found")
        if self._favorites.exists(data["user_id"], data["product_id"]):
            raise ConflictError("Product is already in favorites")
        return self._favorites.add({"user_id": data["user_id"], "product_id": data["product_id"]})

    def remove(self, payload):
        data = validate(payload, FAVORITE_SCHEMA)
        if not self._favorites.remove_pair(data["user_id"], data["product_id"]):
            raise NotFoundError("Favorite not found")
