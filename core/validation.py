from core.errors import ValidationError


class Field:
    def __init__(self, kind, required=True, min_value=None):
        if kind not in {"str", "int", "number"}:
            raise ValueError(f"Tipo de campo no soportado: {kind}")
        self.kind = kind
        self.required = required
        self.min_value = min_value

    def clean(self, value):
        """Devuelve el valor normalizado o lanza ValueError con el motivo."""
        if self.kind == "str":
            if not isinstance(value, str) or not value.strip():
                raise ValueError("must be a non-empty string")
            return value.strip()

        if isinstance(value, bool):  # True/False no son números válidos aquí
            raise ValueError(f"must be a{'n integer' if self.kind == 'int' else ' number'}")
        try:
            if self.kind == "int":
                if isinstance(value, float) and not value.is_integer():
                    raise ValueError
                number = int(value)
            else:
                number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"must be a{'n integer' if self.kind == 'int' else ' number'}") from None
        if self.min_value is not None and number < self.min_value:
            raise ValueError(f"must be >= {self.min_value}")
        return number


def validate(payload, schema):
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object")

    cleaned, errors = {}, {}
    for name, field in schema.items():
        value = payload.get(name)
        if value is None or value == "":
            if field.required:
                errors[name] = "is required"
            continue
        try:
            cleaned[name] = field.clean(value)
        except ValueError as exc:
            errors[name] = str(exc)

    if errors:
        raise ValidationError("Invalid request data", details=errors)
    return cleaned
