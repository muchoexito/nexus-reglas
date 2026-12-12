#!/usr/bin/env bash
# Verifica la imagen de reglas antes de publicarla. Si algo no cuadra, la borra y termina con error.
#
#   ./verificar.sh <imagen:etiqueta> <carpeta-del-repositorio-público>
#
# - /app contiene exactamente el README y los archivos de odoo_mcp/ de la carpeta;
# - regla fija (no depende de la carpeta): en todo el disco, lo único de Nexus permitido es odoo_mcp/reglas
#   y cuatro archivos de odoo_mcp/declarativas; nada con forma de secreto;
# - solo las cuatro etiquetas conocidas, y el origen apunta a muchoexito/nexus-reglas.
set -euo pipefail
imagen=${1:?uso: verificar.sh <imagen:etiqueta> <carpeta>}
carpeta=$(cd "${2:?uso: verificar.sh <imagen:etiqueta> <carpeta>}" && pwd)

fallo() { echo "❌ $*" >&2; docker image rm -f "$imagen" >/dev/null 2>&1 || true; exit 1; }

esperado=$( (echo /app/README.md; cd "$carpeta" && find odoo_mcp -type f -name '*.py' | sed 's#^#/app/#') | sort)
real=$(docker run --rm --network none --entrypoint find "$imagen" /app -type f | sort)
[ "$esperado" = "$real" ] || fallo "/app no coincide con el repositorio:
$(diff <(echo "$esperado") <(echo "$real") || true)"

permitido='^/app/odoo_mcp(/reglas|/declarativas)?$|^/app/odoo_mcp/__init__\.py$|^/app/odoo_mcp/reglas/[a-z_]+\.py$|^/app/odoo_mcp/declarativas/(__init__|formato|validar|revision)\.py$'
encontrados=$(docker run --rm --network none --user 0 --entrypoint sh "$imagen" -c \
  "find / -xdev \( -path /proc -o -path /sys \) -prune -o \( -path '*odoo_mcp*' -o -name 'nexus_*' \
   -o -name '*.env' -o -name '*.key' -o -name '*.ovpn' \) -print" \
  | grep -Ev "$permitido" || true)
[ -z "$encontrados" ] || fallo "la imagen contiene archivos no permitidos:
$encontrados"

claves=$(docker image inspect "$imagen" --format '{{range $k, $v := .Config.Labels}}{{$k}}{{"\n"}}{{end}}' | grep -v '^$' | sort | tr '\n' ' ')
[ "$claves" = "org.opencontainers.image.description org.opencontainers.image.source org.opencontainers.image.title org.opencontainers.image.vendor " ] \
  || fallo "etiquetas no permitidas: $claves"
fuente=$(docker image inspect "$imagen" --format '{{index .Config.Labels "org.opencontainers.image.source"}}')
[ "$fuente" = "https://github.com/muchoexito/nexus-reglas" ] || fallo "origen no permitido: $fuente"

echo "✅ $imagen: solo reglas ($(echo "$real" | wc -l | tr -d ' ') archivos en /app)"
