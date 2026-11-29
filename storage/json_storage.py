import json
import os
import tempfile
import threading
from copy import deepcopy
from pathlib import Path


class StorageError(RuntimeError):
    """El archivo de datos no existe o no tiene el formato esperado."""


class JsonStorage:
  
    def __init__(self, path):
        self._path = Path(path)
        self._lock = threading.RLock()
        self._data = self._load()

    @property
    def path(self):
        return self._path

    def read(self, collection):
        with self._lock:
            return deepcopy(self._data.get(collection, []))

    def update(self, collection, mutator):
        
        with self._lock:
            items = deepcopy(self._data.get(collection, []))
            result = mutator(items)
            self._data[collection] = items
            self._flush()
            return deepcopy(result)

    def _load(self):
        if not self._path.exists():
            raise StorageError(f"No se encontró la base de datos: {self._path}")
        try:
            with self._path.open(encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise StorageError(f"JSON inválido en {self._path}: {exc}") from exc
        if not isinstance(data, dict):
            raise StorageError(f"Se esperaba un objeto JSON en {self._path}")
        return data

    def _flush(self):
        fd, tmp = tempfile.mkstemp(dir=self._path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._data, fh, indent=4, ensure_ascii=False)
                fh.write("\n")
            os.replace(tmp, self._path)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise
