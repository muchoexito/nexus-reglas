"""Valida una carpeta de tools YAML sin conectarse a nada (P-23; lo usa la CI del repositorio, P-24).

    python -m odoo_mcp.declarativas.validar tools/
    python -m odoo_mcp.declarativas.validar --json tools/   (para el agente: {"validas": {archivo: título}, "errores": {archivo: [..]}})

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


def validar(carpeta: Path) -> tuple[dict, dict[str, list[str]]]:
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
    return validas, errores


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    como_json = "--json" in args
    if como_json:
        args.remove("--json")
    if len(args) != 1:
        print("Uso: python -m odoo_mcp.declarativas.validar <carpeta>")
        return 2
    carpeta = Path(args[0])
    if not carpeta.is_dir():
        print(f"No existe la carpeta {carpeta}")
        return 2
    validas, errores = validar(carpeta)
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
