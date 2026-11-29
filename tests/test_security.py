import pytest

from core.errors import UnauthorizedError
from core.security import AuthService, StaticTokenProvider, TokenProvider


@pytest.fixture
def auth():
    return AuthService({"student": "desingp"}, StaticTokenProvider("tok"))


def test_login_emite_el_token_que_luego_se_valida(auth):
    token = auth.login("student", "desingp")
    auth.verify(token)  # no lanza


@pytest.mark.parametrize("user,pwd", [("student", "x"), ("otro", "desingp"), (None, None)])
def test_login_invalido(auth, user, pwd):
    with pytest.raises(UnauthorizedError):
        auth.login(user, pwd)


def test_acepta_prefijo_bearer(auth):
    auth.verify("Bearer tok")


@pytest.mark.parametrize("header,msg", [(None, "not found"), ("", "not found"), ("mal", "invalid")])
def test_verify_rechaza(auth, header, msg):
    with pytest.raises(UnauthorizedError, match=msg):
        auth.verify(header)


def test_strategy_intercambiable():
    """Cualquier TokenProvider sirve: AuthService no depende del mecanismo concreto."""

    class UserTokenProvider(TokenProvider):
        def issue(self, username):
            return f"token-{username}"

        def is_valid(self, token):
            return token.startswith("token-")

    auth = AuthService({"ana": "1"}, UserTokenProvider())
    assert auth.login("ana", "1") == "token-ana"
    auth.verify("token-ana")
