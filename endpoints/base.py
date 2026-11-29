from flask import request
from flask_restful import Resource

from core.errors import AppError


class BaseResource(Resource):
    def dispatch_request(self, *args, **kwargs):
        try:
            self.before_request()
            return super().dispatch_request(*args, **kwargs)
        except AppError as error:
            return error.to_response()

    def before_request(self):
        """Gancho: por defecto no hace nada."""

    @staticmethod
    def payload():
        data = request.get_json(silent=True)
        if data is None and request.form:
            data = request.form.to_dict()
        return data if data is not None else {}


class ProtectedResource(BaseResource):
    def __init__(self, auth):
        self._auth = auth

    def before_request(self):
        self._auth.verify(request.headers.get("Authorization"))
