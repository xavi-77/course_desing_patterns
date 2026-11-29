import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _env_bool(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "si", "sí"}


@dataclass(frozen=True)
class Config:
    # Ruta absoluta: ya no depende del directorio desde el que se ejecute la app.
    db_path: Path = BASE_DIR / "db.json"
    debug: bool = False
    # Credenciales y token de demostración del enunciado. En un despliegue real
    # se definen por variables de entorno y nunca se versionan.
    api_username: str = "student"
    api_password: str = "desingp"
    api_token: str = "abcd12345"

    @classmethod
    def from_env(cls):
        return cls(
            db_path=Path(os.getenv("DB_PATH", BASE_DIR / "db.json")),
            debug=_env_bool("FLASK_DEBUG", False),
            api_username=os.getenv("API_USERNAME", cls.api_username),
            api_password=os.getenv("API_PASSWORD", cls.api_password),
            api_token=os.getenv("API_TOKEN", cls.api_token),
        )
