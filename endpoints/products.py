from flask import request

from endpoints.base import ProtectedResource


class ProductListResource(ProtectedResource):
    """/products"""

    def __init__(self, auth, service):
        super().__init__(auth)
        self._service = service

    def get(self):
        return self._service.list(category=request.args.get("category")), 200

    def post(self):
        product = self._service.create(self.payload())
        return {"message": "Product added", "product": product}, 201


class ProductResource(ProtectedResource):


    def __init__(self, auth, service):
        super().__init__(auth)
        self._service = service

    def get(self, product_id):
        return self._service.get(product_id), 200
