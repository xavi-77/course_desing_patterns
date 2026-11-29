from core.errors import ConflictError, NotFoundError
from core.validation import Field, validate

CATEGORY_SCHEMA = {"name": Field("str")}


class CategoryService:
    def __init__(self, categories):
        self._categories = categories

    def list(self):
        return self._categories.list()

    def get(self, category_id):
        category = self._categories.get(category_id)
        if category is None:
            raise NotFoundError("Category not found")
        return category

    def create(self, payload):
        name = validate(payload, CATEGORY_SCHEMA)["name"]
        if self._categories.get_by_name(name) is not None:
            raise ConflictError("Category already exists")
        return self._categories.add({"name": name})

    def delete_by_name(self, payload):
        name = validate(payload, CATEGORY_SCHEMA)["name"]
        if not self._categories.remove_by_name(name):
            raise NotFoundError("Category not found")

    def delete_by_id(self, category_id):
        if not self._categories.remove_by_id(category_id):
            raise NotFoundError("Category not found")
