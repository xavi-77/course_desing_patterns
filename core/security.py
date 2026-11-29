import hmac
from abc import ABC, abstractmethod

from core.errors import UnauthorizedError


class TokenProvider(ABC):
    @abstractmethod
    def issue(self, username):
        """Devuelve un token para el usuario autenticado."""

    @abstractmethod
    def is_valid(self, token):
        """Indica si el token es válido."""


class StaticTokenProvider(TokenProvider):
    """Un único token fijo, configurable. El MISMO valor se emite y se valida (D1)."""

    def __init__(self, token):
        if not token:
            raise ValueError("Se requiere un token no vacío")
        self._token = token

    def issue(self, username):
        return self._token

    def is_valid(self, token):
        return hmac.compare_digest(str(token), self._token)


class AuthService:
    def __init__(self, users, token_provider):
        self._users = dict(users)  # {usuario: contraseña}
        self._tokens = token_provider

    def login(self, username, password):
        expected = self._users.get(username or "")
        if expected is None or not hmac.compare_digest(str(password or ""), expected):
            raise UnauthorizedError("unauthorized")
        return self._tokens.issue(username)

    def verify(self, authorization_header):
        token = self._extract(authorization_header)
        if not token:
            raise UnauthorizedError("Unauthorized access token not found")
        if not self._tokens.is_valid(token):
            raise UnauthorizedError("Unauthorized invalid token")

    @staticmethod
    def _extract(header):
        # Se acepta el token "crudo" (como en el original) o con prefijo "Bearer ".
        if not header:
            return None
        header = header.strip()
        if header.lower().startswith("bearer "):
            return header[7:].strip()
        return header
