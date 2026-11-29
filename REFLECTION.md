# Refactorización de la API de tienda con patrones de diseño

> **Entrega:** código original (tag `v0-original`) y refactorizado (`main`), con un
> commit por decisión. Este documento cubre los pasos 2 a 8 de la actividad:
> análisis, problemas, soluciones, decisiones, evidencias, revisión de pares y reflexión.

## Índice
1. [Análisis inicial](#1-análisis-inicial)
2. [Problemas identificados](#2-problemas-identificados)
3. [Soluciones y patrones aplicados](#3-soluciones-y-patrones-aplicados)
4. [Cómo se aplicaron: historial de commits](#4-cómo-se-aplicaron-historial-de-commits)
5. [Supuestos y decisiones de diseño](#5-supuestos-y-decisiones-de-diseño)
6. [Diagramas y evidencias](#6-diagramas-y-evidencias)
7. [Resultados: antes y después](#7-resultados-antes-y-después)
8. [Revisión con un par](#8-revisión-con-un-par)
9. [Reflexión](#9-reflexión)
10. [Referencias](#10-referencias)

---

## 1. Análisis inicial

El proyecto es una API REST en **Flask + Flask-RESTful** con cuatro grupos de
endpoints (`/auth`, `/products`, `/categories`, `/favorites`) que guarda los datos
en `db.json`. Estructura original:

```
app.py                       registra los recursos (y carga db.json sin usarlo)
endpoints/auth.py            login con credenciales fijas -> token fijo
endpoints/products.py        GET (lista, por id, por categoría) y POST
endpoints/categories.py      GET, POST, DELETE
endpoints/favorites.py       GET, POST, DELETE
utils/database_connection.py lectura/escritura del JSON para todas las colecciones
```

**Ejecución.** Seguí el README y recorrí todos los endpoints con un script de
`curl` ([`docs/evidencias/demo_peticiones.sh`](docs/evidencias/demo_peticiones.sh)).
Lo primero que encontré es que **el flujo documentado no funciona**: el token que
entrega `/auth` (`abcd12345`) es rechazado por todos los endpoints, que validan
contra `abcd1234`. Para "congelar" el comportamiento antes de tocar nada, escribí
**pruebas de contrato** (commit `v0-pruebas`) a partir de lo que promete el README.
Las 10 que fallan con el código original quedaron marcadas con `xfail` estricto,
una por defecto (D1-D10).

![Pruebas sobre el código original](docs/capturas/pruebas_antes.png)

---

## 2. Problemas identificados

### 2.1 Defectos funcionales (comprobados con pruebas)

| #   | Defecto | Dónde | Causa raíz |
|-----|---------|-------|------------|
| D1  | El token del login es rechazado por todos los endpoints | `auth.py` vs `is_valid_token` | Constante duplicada con valores distintos (`abcd12345` / `abcd1234`) |
| D2  | `POST /products` no exige token | `products.py` | La verificación se copia a mano en cada método y aquí se olvidó |
| D3  | Cada producto o categoría creado **se guarda dos veces** | recurso + `DatabaseConnection` | `self.products` **es la misma lista** que `db.data['products']`; se hace `append` en ambos |
| D4  | Ids repetidos (`id = len(lista) + 1`) | `products.py`, `categories.py` | Con huecos o duplicados, `len()+1` choca con un id existente. `db.json` ya traía los ids 21 y 23 repetidos |
| D5  | Clave `mensaje` en vez de `message` | `POST /products` | Inconsistencia en el formato de respuesta |
| D6  | Se aceptan categorías duplicadas | `categories.py` | `if name in categories` compara un `str` contra una lista de `dict` (siempre es falso) |
| D7  | `DELETE /categories/<id>` responde 500 | `categories.py` | La ruta existe pero `delete()` no recibe `category_id` (`TypeError`) |
| D8  | Los favoritos nunca se guardan (aunque responde 201) | `favorites.py` | Usa `favorites.json`, que no existe; el error solo se imprime con `print` |
| D9  | `DELETE /favorites` responde 500 | `favorites.py` | Llama a `save_favorites()`, que no existe en `DatabaseConnection` |
| D10 | Se aceptan favoritos de productos inexistentes | `favorites.py` | No hay validación de reglas de negocio |

### 2.2 Code smells y problemas de diseño

| #   | Smell / problema | Evidencia en el código | Principio afectado |
|-----|------------------|------------------------|--------------------|
| S1  | **Código duplicado** | `is_valid_token()` copiado en 3 archivos; el bloque "leer header → validar → 401" repetido **7 veces**; `get_X`/`add_X` repetido por colección en `DatabaseConnection` | DRY |
| S2  | **God class / baja cohesión** | `DatabaseConnection` conoce productos, categorías y favoritos, y además abre y escribe el archivo | SRP |
| S3  | **Alto acoplamiento** | Cada recurso hace `DatabaseConnection('db.json')` dentro de su constructor: depende de una clase concreta y de un nombre de archivo | DIP |
| S4  | **Responsabilidades mezcladas** | Un método de recurso autentica, parsea, valida, aplica reglas, persiste y arma la respuesta HTTP | SRP |
| S5  | **Estado mutable compartido (aliasing)** | El recurso guarda una referencia a la lista interna del "conector" (causa de D3) | Encapsulamiento |
| S6  | **Valores mágicos / secretos en el código** | `'student'`, `'desingp'`, `'abcd12345'`, `'abcd1234'`, `'db.json'` | Configuración |
| S7  | **Manejo de errores silencioso** | `print("Error: ...")` y se responde éxito igual; `if self.data:` trata un `{}` válido como error | Fail fast |
| S8  | **Rendimiento / E/S innecesaria** | Flask-RESTful crea el recurso en **cada petición**, así que el JSON se relee siempre | — |
| S9  | **Un recurso para colección e ítem** | `ProductsResource` atiende `/products` y `/products/<id>` con parámetros opcionales; `POST /products/1` termina en `TypeError` | SRP / ISP |
| S10 | **Código muerto y ruido** | `app.py` carga `db.json` y nunca lo usa; imports sin usar (`Blueprint`, `Api`, `json`, `Flask`); `print("*****", args)`; `parse_args()` antes de `add_argument` | Clean code |
| S11 | **Ruta relativa al directorio de trabajo** | `open('db.json')` falla si la app se lanza desde otra carpeta | Robustez |
| S12 | **`debug=True` fijo** | Ante un error 500 se devuelve la página del depurador de Werkzeug con trazas y código fuente (ver captura); en producción eso filtra información interna y habilita la consola de depuración | Seguridad |
| S13 | **API obsoleta** | `reqparse` está marcado como obsoleto por Flask-RESTful | Mantenibilidad |
| S14 | **Sin pruebas ni dependencias declaradas** | No hay tests, ni `requirements.txt`, ni `.gitignore` (el zip trae `__pycache__`) | — |
| S15 | **Inconsistencias menores** | Typos (`acces`, `wrond`), códigos HTTP y formatos de error distintos por endpoint | Clean code |

![Arquitectura original](docs/diagramas/01_arquitectura_antes.png)

---

## 3. Soluciones y patrones aplicados

Escogí cada patrón por un problema concreto de la tabla anterior. No busqué
"usar la mayor cantidad de patrones".

### 3.1 Repository (+ clase base genérica): S1, S2, S3, S5, D3, D4, D8, D9
*Problema:* `DatabaseConnection` repetía el mismo código por colección, mezclaba el
acceso al archivo con el conocimiento de cada entidad y le faltaban operaciones.

*Solución:* dos niveles con una responsabilidad cada uno.
- `JsonStorage` solo sabe leer y escribir el documento. **Devuelve copias**
  (`deepcopy`), con lo que desaparece el aliasing que causaba D3. Escribe de forma
  **atómica** (archivo temporal + `os.replace`) dentro de un candado, para que
  generar el id y guardar ocurran juntos.
- `JsonRepository` implementa el CRUD una sola vez (`list`, `get`, `find`, `add`,
  `remove`). `ProductRepository`, `CategoryRepository` y `FavoriteRepository` solo
  declaran su colección y sus consultas propias (`by_category`, `get_by_name`,
  `exists`, ...). Los ids se calculan con `max(id) + 1` (D4).

```python
class ProductRepository(JsonRepository):
    collection = "products"

    def by_category(self, category):
        wanted = category.strip().lower()
        return self.find(lambda p: str(p.get("category", "")).lower() == wanted)
```

### 3.2 Template Method: S1, S4, D2
Lo apliqué en dos lugares:

**a) Recursos HTTP** (`endpoints/base.py`). `BaseResource.dispatch_request()`
fija el algoritmo de toda petición: *gancho `before_request()` → método HTTP →
traducir `AppError` a JSON*. `ProtectedResource` solo redefine el gancho:

```python
class BaseResource(Resource):
    def dispatch_request(self, *args, **kwargs):
        try:
            self.before_request()                     # paso variable
            return super().dispatch_request(*args, **kwargs)
        except AppError as error:
            return error.to_response()                # 400/401/404/409 uniformes

class ProtectedResource(BaseResource):
    def before_request(self):
        self._auth.verify(request.headers.get("Authorization"))
```

Con esto desaparecen las 7 copias del chequeo de token, y **es imposible olvidarlo**
en un método nuevo de un recurso protegido, que es justo lo que causaba D2.

**b) Repositorios.** `JsonRepository.add()` es el método plantilla y
`_prepare_new()` el gancho: la base asigna `id`, y `FavoriteRepository` lo redefine
porque un favorito es la relación `(user_id, product_id)` y no lleva id propio.

### 3.3 Strategy: S6, D1
`AuthService` no sabe cómo se emiten ni se validan los tokens: lo delega en un
`TokenProvider`. Hoy se usa `StaticTokenProvider`, que **emite y valida el mismo
valor** tomado de la configuración (D1). Para pasar a JWT basta con escribir otro
`TokenProvider`; los endpoints no cambian. La prueba
`test_strategy_intercambiable` lo demuestra con un proveedor distinto.
Además, la comparación usa `hmac.compare_digest`, que tarda lo mismo sin importar
dónde difieran los valores.

### 3.4 Application Factory + inyección de dependencias (patrón creacional): S3, S8, S11, S12
`create_app(config)` es el único lugar donde se crean objetos concretos. Arma el
grafo una sola vez (*storage → repositorios → servicios → recursos*) y entrega las
dependencias por constructor (`resource_class_kwargs` de Flask-RESTful). En
consecuencia:
- los recursos y servicios dependen de lo que reciben, no de clases concretas (DIP);
- el JSON se carga una vez al arrancar y no en cada petición (S8);
- las pruebas crean apps independientes con su propia BD temporal;
- `config.py` concentra rutas absolutas (S11), credenciales y `debug` (desactivado
  por defecto, S12), todo sobrescribible por variables de entorno (S6).

### 3.5 Capa de servicios + validación declarativa: S4, S9, S13, D5, D6, D7, D10
- `ProductService`, `CategoryService` y `FavoriteService` contienen las reglas de
  negocio: categorías únicas sin distinguir mayúsculas (D6), favorito solo de
  producto existente y sin duplicar (D10), etc. Lanzan errores de dominio
  (`NotFoundError`, `ConflictError`, `ValidationError`) que no saben nada de HTTP.
- `core/validation.py` reemplaza a `reqparse` con esquemas declarativos y errores
  por campo: `{"errors": {"price": "must be a number"}}`.
- Los recursos quedaron como **controladores delgados** (2-3 líneas por método) y
  se separaron en colección/ítem (`ProductListResource` / `ProductResource`), lo
  que corrige D7 y hace que `POST /products/1` responda 405 en lugar de 500.

### 3.6 Patrones considerados y descartados
| Patrón | Por qué no |
|--------|-----------|
| **Singleton** para la conexión | Garantiza una sola instancia, pero con estado global, y eso complica probar con BDs distintas. La raíz de composición ya crea una sola instancia sin estado global. |
| **Decorator** (`@require_token`) | Resolvería la duplicación, pero hay que acordarse de ponerlo en cada método: es el mismo riesgo que produjo D2. El Template Method lo hace obligatorio por herencia. |
| **Facade** sobre los servicios | Con tres servicios pequeños no aporta. Lo reconsideraría si un endpoint tuviera que coordinar varios. |
| **Observer** (p. ej. borrar favoritos al borrar un producto) | Hoy no existe la operación de borrar producto. |

### 3.7 Relación con SOLID
| Principio | Antes | Después |
|-----------|-------|---------|
| **S**RP | El recurso autentica, valida, persiste y responde | Cada capa tiene una sola razón para cambiar |
| **O**CP | Cambiar la autenticación obliga a editar 4 archivos | Nuevo `TokenProvider` o nuevo repositorio sin modificar el código existente |
| **L**SP | — | Cualquier `TokenProvider` o repositorio sustituye al otro (las pruebas de servicios usan repositorios en memoria) |
| **I**SP | Un recurso con métodos para colección e ítem | Recursos colección/ítem separados |
| **D**IP | `DatabaseConnection('db.json')` dentro del recurso | Dependencias inyectadas desde `create_app` |

---

## 4. Cómo se aplicaron: historial de commits

Cada commit deja la suite de pruebas en verde. Las marcas `xfail` se quitan en el
mismo commit que corrige el defecto.

| Commit / tag | Contenido | Pruebas |
|--------------|-----------|---------|
| `v0-original` | Código original sin cambios (sin `__pycache__`) | — |
| `v0-pruebas` | `.gitignore`, `requirements.txt` y pruebas de contrato | 25 ✔ · 10 xfail |
| `refactor: almacenamiento JSON + Repository + fábrica...` | `config.py`, `create_app()`, `JsonStorage`, repositorios. Corrige D3, D4, D8, D9 | 36 ✔ · 6 xfail |
| `refactor: autenticación centralizada...` | `AuthService` + `TokenProvider`, `BaseResource`/`ProtectedResource`. Corrige D1, D2 | 47 ✔ · 4 xfail |
| `refactor: capa de servicios, validación...` | Servicios, validación, errores, recursos colección/ítem. Corrige D5, D6, D7, D10 | 67 ✔ |
| `data: elimina productos duplicados...` | Quita los registros 21 y 23 duplicados de `db.json` | 67 ✔ |
| `docs: ...` | README, este documento, diagramas, capturas y evidencias | 67 ✔ |

```bash
git log --oneline --decorate        # ver el historial
git diff v0-original main --stat    # resumen de todos los cambios
git checkout v0-pruebas && pytest -rx   # reproducir los defectos originales
```

---

## 5. Supuestos y decisiones de diseño

1. **Se conserva el contrato del README**: mismas rutas, métodos, credenciales,
   cuerpo `{"name"}` en `DELETE /categories` y token "crudo" en `Authorization`
   (además se acepta el prefijo `Bearer `).
2. **Token unificado en `abcd12345`**, el que entrega `/auth`. Era la única forma de
   que el flujo login → petición funcionara. Un cliente que tenía `abcd1234` puesto a
   mano debe hacer login o definir `API_TOKEN=abcd1234`.
3. **Cambios de contrato deliberados** (todos corrigen defectos): `mensaje` →
   `message`; duplicados responden **409 Conflict**; borrar un favorito inexistente
   responde **404** (antes 200 sin hacer nada); los favoritos de productos
   inexistentes se rechazan con **404**; `POST /categories` devuelve también la
   categoría creada.
4. **Los favoritos viven en `db.json`**, que ya tenía la clave `"favorites": []`.
   `favorites.json` nunca existió.
5. **Se mantiene Flask-RESTful**, porque es la tecnología del curso, pero solo se usan
   `Resource` y `Api`. `reqparse` (obsoleto) se reemplazó por validación propia, que
   sigue aceptando datos de formulario por compatibilidad.
6. **Datos:** se eliminaron solo los duplicados exactos (ids 21 y 23). Hay una
   inconsistencia que **no** corregí para no inventar datos: hay productos con
   categoría `accessories`, que no existe en `categories`. Por eso **no** se valida
   que la categoría de un producto nuevo exista. Queda como mejora pendiente.
7. **Borrar una categoría no borra ni modifica sus productos** (igual que antes).
8. **Concurrencia:** el candado protege los hilos de *un* proceso. Con varios
   procesos (p. ej. gunicorn con varios workers) haría falta una BD real; el
   patrón Repository permite cambiar `JsonStorage` sin tocar servicios.
9. **Caché en memoria:** los datos se leen al arrancar. Si se edita `db.json` a mano
   con la app encendida, hay que reiniciarla.
10. **Seguridad:** el usuario y el token fijos son de demostración (lo dice el
    enunciado: *fake token*). En un sistema real se usaría un `TokenProvider` con
    JWT y contraseñas con hash.
11. **Tamaño del código:** el total de líneas creció (≈257 → ≈517 sin contar pruebas),
    porque ahora hay capas, documentación y validación. A cambio, los endpoints
    bajaron de 177 a 103 líneas y ya no hay lógica duplicada. Lo considero un
    intercambio razonable, pero para un proyecto de este tamaño se podría discutir
    si tres capas son demasiadas.

---

## 6. Diagramas y evidencias

Las fuentes Mermaid están en [`docs/diagramas/`](docs/diagramas) (GitHub las
muestra directamente) junto con su versión PNG.

### Arquitectura después
![Arquitectura refactorizada](docs/diagramas/02_arquitectura_despues.png)

### Diagrama de clases (patrones señalados)
![Diagrama de clases](docs/diagramas/03_clases.png)

### Secuencia de una petición protegida (`POST /products`)
![Secuencia](docs/diagramas/04_secuencia_peticion.png)

### Capturas: mismo script de `curl` antes y después

| Antes (`v0-original`) | Después (`main`) |
|---|---|
| ![antes](docs/capturas/demo_antes.png) | ![después](docs/capturas/demo_despues.png) |

Después de dos `POST /products`, el original deja el producto guardado **4 veces**
y la categoría `men` triplicada. La versión refactorizada lo guarda una vez, con un
id único.

Salidas completas en texto: [`docs/evidencias/`](docs/evidencias).

---

## 7. Resultados: antes y después

| Indicador | Antes | Después |
|-----------|-------|---------|
| Flujo login → petición protegida | ❌ 401 | ✅ 200 |
| Defectos comprobados (D1-D10) | 10 | 0 |
| Copias de la verificación de token | 7 (+1 método sin verificar) | 1 (`ProtectedResource`) |
| Copias de `is_valid_token` | 3 | 0 |
| Lecturas del archivo JSON | 1 por petición | 1 al arrancar |
| Errores 500 en el recorrido de demostración | 2 | 0 |
| Pruebas automatizadas | 0 | 67 (contrato, servicios, seguridad, almacenamiento) |
| Dependencias declaradas | Solo en el README | `requirements.txt` |

---

## 8. Revisión con un par

> **Por completar con la revisión real.** Comparte el enlace del repositorio y este
> documento con tu compañero o compañera. Abajo hay preguntas guía y una tabla
> para registrar la retroalimentación y lo que hiciste con ella.

**Revisor/a:** ____________________ **Fecha:** ____________ **Medio:** (reunión / comentarios en GitHub)

Preguntas guía para quien revisa:
1. ¿Se entiende el problema que resuelve cada patrón? ¿Alguno parece forzado?
2. ¿El historial de commits permite seguir los cambios uno por uno?
3. ¿Las pruebas pasan en tu equipo (`pip install -r requirements.txt && pytest`)?
4. ¿Hay algún smell que no se haya detectado o un defecto nuevo introducido?
5. ¿Los cambios de contrato (sección 5.3) están justificados?

| # | Sugerencia recibida | ¿La acepto? | Acción tomada (commit) |
|---|---------------------|-------------|------------------------|
| 1 | | | |
| 2 | | | |
| 3 | | | |

**Revisión que hice del proyecto de mi compañero/a:** (resumen y enlace)

---

## 9. Reflexión

> **Borrador para adaptar con tu propia experiencia.** Lo escribí a partir de lo que
> pasó en el proceso; ajusta lo que no coincida con lo que viviste.

**¿Qué fue lo más fácil?** Detectar los code smells evidentes: la función
`is_valid_token` copiada en tres archivos y el mismo bloque de validación repetido
saltan a la vista con solo leer el código. También fue directo aplicar Repository,
porque la duplicación de `DatabaseConnection` "pedía" una clase base.

**¿Qué fue lo más desafiante?** Separar *síntomas* de *causas*. Por ejemplo, los
productos duplicados en `db.json` parecían un problema de datos. Al ejecutar el
código vi que cada `POST` guardaba dos veces el producto, porque el recurso y el
conector compartían la misma lista. Sin ejecutar el software y sin pruebas, eso no
lo habría encontrado. Otro reto fue decidir **qué no cambiar**: había que corregir
defectos sin romper el contrato que usan los clientes, y documentar cada cambio
de contrato como una decisión explícita.

**¿Qué patrones encontré más útiles?** El **Template Method** en los recursos,
porque además de quitar duplicación hace imposible olvidar la autenticación, que
era la causa de un defecto real (D2). La **inyección de dependencias con una
fábrica** fue la que más valor dio en la práctica: gracias a ella pude probar los
servicios con repositorios en memoria y crear una app con una BD temporal en cada
prueba.

**¿Qué haría distinto?** Escribir las pruebas de contrato *antes* de leer el código
en detalle me sirvió como red de seguridad; lo haría desde el primer minuto en
futuros proyectos. También aprendí que un patrón tiene sentido cuando nombra la
solución a un problema que ya se vio en el código, no al revés: descarté Singleton
y Decorator porque, en este contexto, crearían o mantendrían problemas.

---

## 10. Referencias

- Gamma, E., Helm, R., Johnson, R., & Vlissides, J. (1994). *Design Patterns: Elements of Reusable Object-Oriented Software*. Addison-Wesley.
- Fowler, M. (2002). *Patterns of Enterprise Application Architecture* (Repository, Service Layer). Addison-Wesley.
- Fowler, M. (2018). *Refactoring: Improving the Design of Existing Code* (2.ª ed.). Addison-Wesley.
- Refactoring Guru. (s.f.). *Template Method*, *Strategy*, *Code Smells*. https://refactoring.guru/design-patterns
- Sarcar, V. (2020). *Design Patterns in C#. A Hands-on Guide with Real-world Examples*. Apress. https://doi.org/10.1007/978-1-4842-6062-3
- van Niekerk, J., & Futcher, L. (2015). The Use of Software Design Patterns to Teach Secure Software Design: An Integrated Approach. *WISE 2015*, IFIP AICT 453. Springer. https://doi.org/10.1007/978-3-319-18500-2_7
- Vogt, P. (2019). Patterns in software design. *Landscape Ecology, 34*, 2083–2089. https://doi.org/10.1007/s10980-019-00797-9
- Universidad Tecnológica de Bolívar. (2023). *Problemas de diseño de software y posibles soluciones aplicando patrones de diseño* [presentación interactiva].
- Documentación de Flask: *Application Factories*. https://flask.palletsprojects.com/en/stable/patterns/appfactories/
