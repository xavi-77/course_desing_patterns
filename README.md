# API de tienda: refactorización con patrones de diseño

API REST sencilla (Flask + Flask-RESTful) para productos, categorías y favoritos,
con persistencia en un archivo JSON.

El proyecto original era *"a simple implementation of a REST API with poor coding
practices and no software design"*. Este repositorio guarda ese código intacto
(tag **`v0-original`**) y, commit por commit, su refactorización aplicando patrones
de diseño, código limpio y principios SOLID.

**Análisis completo, decisiones y diagramas:** [REFLECTION.md](REFLECTION.md)

---

## Cómo ejecutar

Requisitos: Python 3.10 o superior.

```bash
python -m venv venv
source venv/bin/activate          # Windows (PowerShell): venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py                     # http://127.0.0.1:5000
```

Con Insomnia o Postman, primero hace login en `POST /auth` y luego envía el token
en el encabezado `Authorization` (se acepta el token solo o con el prefijo `Bearer `).

### Configuración (variables de entorno opcionales)

| Variable       | Por defecto           | Uso                                    |
|----------------|-----------------------|----------------------------------------|
| `DB_PATH`      | `db.json` del proyecto | Archivo de datos                      |
| `API_USERNAME` | `student`             | Usuario de demostración                |
| `API_PASSWORD` | `desingp`             | Contraseña de demostración             |
| `API_TOKEN`    | `abcd12345`           | Token que emite y acepta la API        |
| `FLASK_DEBUG`  | `false`               | Modo depuración (nunca en producción)  |

### Pruebas

```bash
pytest -v
```

Para ver los defectos del código original: `git checkout v0-pruebas && pytest -rx`
(commit de pruebas sobre el código original; los 10 defectos aparecen como `XFAIL`).
Para volver: `git checkout main`.

---

## Endpoints

Todos, salvo `/auth`, exigen el encabezado `Authorization`.
Los errores siempre tienen la forma `{"message": "...", "errors": {...opcional}}`.

| Método | Ruta                          | Cuerpo                                      | Respuestas            |
|--------|-------------------------------|---------------------------------------------|-----------------------|
| POST   | `/auth`                       | `{"username", "password"}`                  | 200 `{token}`, 401    |
| GET    | `/products`                   | (opcional `?category=men`)                  | 200, 401              |
| GET    | `/products/<id>`              | —                                           | 200, 401, 404         |
| POST   | `/products`                   | `{"name", "category", "price"}`             | 201, 400, 401         |
| GET    | `/categories`                 | —                                           | 200, 401              |
| GET    | `/categories/<id>`            | —                                           | 200, 401, 404         |
| POST   | `/categories`                 | `{"name"}`                                  | 201, 400, 401, 409    |
| DELETE | `/categories`                 | `{"name"}`                                  | 200, 400, 401, 404    |
| DELETE | `/categories/<id>`            | —                                           | 200, 401, 404         |
| GET    | `/favorites`                  | —                                           | 200, 401              |
| POST   | `/favorites`                  | `{"user_id", "product_id"}`                 | 201, 400, 401, 404, 409 |
| DELETE | `/favorites`                  | `{"user_id", "product_id"}`                 | 200, 400, 401, 404    |

Script de demostración con `curl` (con la app corriendo):
`bash docs/evidencias/demo_peticiones.sh`

---

## Estructura

```
app.py                 create_app(): fábrica de la app y raíz de composición (DI)
config.py              configuración centralizada (variables de entorno)
endpoints/             capa HTTP: controladores delgados
  base.py              BaseResource / ProtectedResource (Template Method)
core/
  security.py          AuthService + TokenProvider (Strategy)
  validation.py        validación declarativa de entradas
  errors.py            errores de la aplicación -> códigos HTTP
services/              reglas de negocio (ProductService, CategoryService, FavoriteService)
storage/
  json_storage.py      acceso al archivo JSON (copias, candado, escritura atómica)
  repositories.py      patrón Repository
tests/                 pruebas de contrato, de servicios, de seguridad y de almacenamiento
docs/                  diagramas, capturas y evidencias de ejecución
```
