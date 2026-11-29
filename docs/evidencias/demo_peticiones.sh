#!/usr/bin/env bash
# Recorrido de demostración del API con curl.
# Uso: con la app corriendo (python app.py), ejecutar:  bash docs/evidencias/demo_peticiones.sh
# OJO: modifica db.json (crea un producto, una categoría y un favorito).
BASE="${BASE_URL:-http://127.0.0.1:5000}"

req() {  # req MÉTODO RUTA [TOKEN] [JSON]
  local method=$1 path=$2 token=$3 body=$4
  echo "\$ curl -X $method $path${token:+  (Authorization: $token)}${body:+  $body}"
  local args=(-s -o /tmp/resp.json -w "%{http_code}" -X "$method" "$BASE$path")
  [ -n "$token" ] && args+=(-H "Authorization: $token")
  [ -n "$body" ] && args+=(-H "Content-Type: application/json" -d "$body")
  local code; code=$(curl "${args[@]}")
  echo "  -> HTTP $code  $(head -c 160 /tmp/resp.json | tr -d '\n' | tr -s ' ')"
  echo
}

TOKEN=$(curl -s -X POST "$BASE/auth" -H "Content-Type: application/json" \
        -d '{"username":"student","password":"desingp"}' | python3 -c "import sys,json; print(json.load(sys.stdin).get('token',''))")

req POST /auth "" '{"username":"student","password":"desingp"}'
echo "# 1. ¿Sirve el token que entrega el login?"
req GET /products/1 "$TOKEN"
echo "# 2. ¿Crear producto exige token?"
req POST /products "" '{"name":"Cap","category":"men","price":9}'
echo "# 3. Crear producto (con el token que acepta cada versión)"
WORKING=${WORKING_TOKEN:-$TOKEN}
req POST /products "$WORKING" '{"name":"Cap","category":"men","price":9}'
echo "# 4. Categoría duplicada"
req POST /categories "$WORKING" '{"name":"men"}'
echo "# 5. Borrar categoría por id"
req DELETE /categories/4 "$WORKING"
echo "# 6. Favoritos: agregar, listar, borrar"
req POST /favorites "$WORKING" '{"user_id":1,"product_id":2}'
req GET /favorites "$WORKING"
req DELETE /favorites "$WORKING" '{"user_id":1,"product_id":2}'
echo "# 7. Validación de datos"
req POST /products "$WORKING" '{"name":"","price":"abc"}'
