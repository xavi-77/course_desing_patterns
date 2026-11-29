from endpoints.base import ProtectedResource


class CategoryListResource(ProtectedResource):
    """/categories"""

    def __init__(self, auth, service):
        super().__init__(auth)
        self._service = service

    def get(self):
        return self._service.list(), 200

    def post(self):
        category = self._service.create(self.payload())
        return {"message": "Category added successfully", "category": category}, 201

    def delete(self):
        # Contrato del README: DELETE /categories con {"name": ...} en el cuerpo.
        self._service.delete_by_name(self.payload())
        return {"message": "Category removed successfully"}, 200


class CategoryResource(ProtectedResource):
    """/categories/<category_id>"""

    def __init__(self, auth, service):
        super().__init__(auth)
        self._service = service

    def get(self, category_id):
        return self._service.get(category_id), 200

    def delete(self, category_id):
        self._service.delete_by_id(category_id)  # D7: antes TypeError -> 500
        return {"message": "Category removed successfully"}, 200
