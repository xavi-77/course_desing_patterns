import pytest

from core.errors import ConflictError, NotFoundError, ValidationError
from services.category_service import CategoryService
from services.favorite_service import FavoriteService
from services.product_service import ProductService


class InMemoryRepo:
    def __init__(self, items=None, with_ids=True):
        self.items = list(items or [])
        self.with_ids = with_ids

    def list(self):
        return [dict(i) for i in self.items]

    def get(self, item_id):
        return next((dict(i) for i in self.items if i.get("id") == item_id), None)

    def add(self, data):
        item = dict(data)
        if self.with_ids:
            item = {"id": max((i["id"] for i in self.items), default=0) + 1, **item}
        self.items.append(item)
        return dict(item)

    def by_category(self, c):
        return [i for i in self.items if i["category"].lower() == c.lower()]

    def get_by_name(self, n):
        return next((i for i in self.items if i["name"].lower() == n.lower()), None)

    def remove_by_name(self, n):
        before = len(self.items)
        self.items = [i for i in self.items if i["name"].lower() != n.lower()]
        return before - len(self.items)

    def remove_by_id(self, item_id):
        before = len(self.items)
        self.items = [i for i in self.items if i["id"] != item_id]
        return before - len(self.items)

    def exists(self, u, p):
        return any(i["user_id"] == u and i["product_id"] == p for i in self.items)

    def remove_pair(self, u, p):
        before = len(self.items)
        self.items = [i for i in self.items if not (i["user_id"] == u and i["product_id"] == p)]
        return before - len(self.items)


def test_producto_create_normaliza_y_valida():
    service = ProductService(InMemoryRepo())
    product = service.create({"name": "  Cap ", "category": "men", "price": "9"})
    assert product == {"id": 1, "name": "Cap", "price": 9.0, "category": "men"}
    with pytest.raises(ValidationError):
        service.create({"name": "Cap", "category": "men", "price": True})


def test_producto_inexistente():
    with pytest.raises(NotFoundError):
        ProductService(InMemoryRepo()).get(1)


def test_categoria_duplicada_y_borrado():
    service = CategoryService(InMemoryRepo([{"id": 1, "name": "men"}]))
    with pytest.raises(ConflictError):
        service.create({"name": "Men"})
    service.delete_by_id(1)
    with pytest.raises(NotFoundError):
        service.delete_by_name({"name": "men"})


def test_favorito_requiere_producto_existente():
    service = FavoriteService(InMemoryRepo(with_ids=False), InMemoryRepo([{"id": 5, "name": "x", "category": "c"}]))
    with pytest.raises(NotFoundError):
        service.add({"user_id": 1, "product_id": 6})
    assert service.add({"user_id": "1", "product_id": 5}) == {"user_id": 1, "product_id": 5}
    with pytest.raises(ValidationError):
        service.add({"user_id": 1.5, "product_id": 5})
