from core.errors import NotFoundError
from core.validation import Field, validate

PRODUCT_SCHEMA = {
    "name": Field("str"),
    "category": Field("str"),
    "price": Field("number", min_value=0),
}


class ProductService:
    def __init__(self, products):
        self._products = products

    def list(self, category=None):
        if category:
            return self._products.by_category(category)
        return self._products.list()

    def get(self, product_id):
        product = self._products.get(product_id)
        if product is None:
            raise NotFoundError("Product not found")
        return product

    def create(self, payload):
        data = validate(payload, PRODUCT_SCHEMA)
        return self._products.add({"name": data["name"], "price": data["price"], "category": data["category"]})
