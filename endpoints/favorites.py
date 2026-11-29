from endpoints.base import ProtectedResource


class FavoritesResource(ProtectedResource):
    """/favorites"""

    def __init__(self, auth, service):
        super().__init__(auth)
        self._service = service

    def get(self):
        return self._service.list(), 200

    def post(self):
        favorite = self._service.add(self.payload())
        return {"message": "Product added to favorites", "favorite": favorite}, 201

    def delete(self):
        self._service.remove(self.payload())
        return {"message": "Product removed from favorites"}, 200
