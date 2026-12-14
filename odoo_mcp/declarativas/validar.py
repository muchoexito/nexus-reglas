"""Valida una carpeta de tools YAML sin conectarse a nada (P-23; lo usa la CI del repositorio, P-24).

    python -m odoo_mcp.declarativas.validar tools/
    python -m odoo_mcp.declarativas.validar --json tools/   (para el agente: {"validas": {archivo: título}, "errores": {archivo: [..]}})
    python -m odoo_mcp.declarativas.validar --estructura nexus-estructura.json tools/

Con ``--estructura`` (ficha 031) se verifica además que las tablas y columnas que usa cada tool de cubos y
tablas existan en el cliente y tengan un tipo coherente con su clase. La estructura (solo nombres y tipos de
las tablas en uso, sin datos) la entrega Nexus en el ZIP de la CI y la usa también en cada Pull.

Por cada tool: formato v1, reglas del producto (listas blancas, datos personales, límites) y, en las
de Odoo, la llamada que haría el motor pasada por la validación de las reglas de Odoo. Código de salida 0
si todas son válidas, 1 si alguna falla.

Público (ficha 025): va en la imagen del validador; solo depende de ``reglas/`` y del formato.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from ..reglas.nombres import RESERVADOS, TOOLS_PRODUCTO
from ..reglas.odoo import OdooError, validar_sin_conexion
from .formato import leer_carpeta

# El catálogo del producto (solo existe dentro de Nexus; no va en la imagen pública).
CATALOGO = Path(__file__).resolve().parent.parent / "catalogo"


# Tipos de PostgreSQL (``format_type``, sin precisión) aceptados por clase de columna.
NUMERICOS = frozenset({"smallint", "integer", "bigint", "numeric", "real", "double precision", "money"})
FECHAS = frozenset({"date", "timestamp without time zone", "timestamp with time zone"})


def _tipo_base(tipo: str) -> str:
    return tipo.split("(")[0].strip().lower()


def contra_estructura(tool, estructura: dict) -> list[str]:
    """Ficha 031: tablas y columnas de una tool de cubos/tablas frente a la estructura del cliente."""
    tablas = estructura.get("tablas") if isinstance(estructura, dict) else None
    if not isinstance(tablas, dict):
        return []
    if tool.tabla:
        if tool.tabla not in tablas:
            return [f"la tabla {tool.tabla} no está en uso en Nexus: regístrela en «Cubos y tablas» y descargue de "
                    "nuevo el ZIP de la CI"]
        destino = {tool.tabla: tablas[tool.tabla]}
    else:  # por tipo: se revisan las tablas de ese tipo que ya estén en uso (si no hay, Nexus lo explica al usarla)
        destino = {n: t for n, t in tablas.items() if isinstance(t, dict) and t.get("tipo") == tool.cubo}
    errores = []
    for nombre, t in sorted(destino.items()):
        columnas = t.get("columnas") if isinstance(t, dict) else None
        if not isinstance(columnas, dict) or not columnas:
            continue  # tabla registrada antes de la ficha 031: sin columnas que comparar
        for col, d in sorted(tool.columnas.items()):
            if col not in columnas:
                errores.append(f"{nombre}: no tiene la columna «{col}»")
                continue
            tipo = _tipo_base(str(columnas[col]))
            if d["clase"] in ("monto", "cantidad") and tipo not in NUMERICOS:
                errores.append(f"{nombre}.{col}: es {tipo}; una columna de clase {d['clase']} debe ser numérica")
            elif d["clase"] == "fecha" and tipo not in FECHAS:
                errores.append(f"{nombre}.{col}: es {tipo}; una columna de clase fecha debe ser date o timestamp")
    return errores


def leer_estructura(ruta: Path | None) -> dict | None:
    if ruta is None or not ruta.is_file():
        return None
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return datos if isinstance(datos, dict) else None


def validar(carpeta: Path, estructura: dict | None = None) -> tuple[dict, dict[str, list[str]]]:
    # Una carpeta de cliente no puede repetir tools del producto ni del catálogo.
    base = TOOLS_PRODUCTO if carpeta.resolve() == CATALOGO else RESERVADOS
    validas, errores = leer_carpeta(carpeta, base)
    for nombre, tool in list(validas.items()):
        if tool.origen == "odoo":
            try:
                validar_sin_conexion(tool)
            except OdooError as exc:
                errores[tool.archivo] = [str(exc)]
                del validas[nombre]
        elif estructura is not None:
            problemas = contra_estructura(tool, estructura)
            if problemas:
                errores[tool.archivo] = problemas
                del validas[nombre]
    return validas, errores


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    como_json = "--json" in args
    if como_json:
        args.remove("--json")
    ruta_estructura = None
    if "--estructura" in args:
        i = args.index("--estructura")
        if i + 1 >= len(args):
            print("Uso: --estructura <archivo.json>")
            return 2
        ruta_estructura = Path(args[i + 1])
        del args[i:i + 2]
    if len(args) != 1:
        print("Uso: python -m odoo_mcp.declarativas.validar [--json] [--estructura archivo.json] <carpeta>")
        return 2
    carpeta = Path(args[0])
    if not carpeta.is_dir():
        print(f"No existe la carpeta {carpeta}")
        return 2
    validas, errores = validar(carpeta, leer_estructura(ruta_estructura))
    if como_json:
        print(json.dumps({"validas": {t.archivo: t.titulo for t in validas.values()}, "errores": errores},
                         ensure_ascii=False))
        return 1 if errores else 0
    print("| Tool | Resultado |\n|---|---|")
    for nombre, tool in sorted(validas.items()):
        print(f"| {tool.archivo} | ✅ {tool.titulo} ({tool.origen}) |")
    for archivo, e in sorted(errores.items()):
        print(f"| {archivo} | ❌ {'; '.join(e)} |")
    if not validas and not errores:
        print("| — | No hay archivos .yml |")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
