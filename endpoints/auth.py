from endpoints.base import BaseResource


class AuthenticationResource(BaseResource):
    def __init__(self, auth):
        self._auth = auth

    def post(self):
        payload = self.payload()
        if not isinstance(payload, dict):
            payload = {}
        token = self._auth.login(payload.get("username"), payload.get("password"))
        return {"token": token}, 200
