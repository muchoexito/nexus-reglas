"""Revisión de un repositorio de tools con las reglas públicas de Nexus (CI pública, ficha 025).

    python -m odoo_mcp.declarativas.revision <carpeta-del-repositorio>

1. **Formato y reglas** de cada tool de ``tools/`` (``validar.py``): formato v1, listas blancas, sin
   datos de personas naturales, límites; en las de Odoo, la llamada que haría Nexus pasa por las reglas
   de Odoo sin conectarse.
2. **Reglas del repositorio** en un PR de GitHub (``GITHUB_EVENT_PATH``): flujo develop → staging → main
   y checklist Ley 21.719 marcado.
3. **Resumen** en Markdown por la salida estándar (la CI lo deja en el PR).

Nunca se conecta a nada ni usa datos. Nexus vuelve a aplicar estas reglas en cada Pull: la CI es un
aviso temprano, no la barrera. Código de salida 0 si todo pasa, 1 si algo falla.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable
from pathlib import Path

from ..reglas.repositorio import reglas_pr
from .formato import ToolDeclarada
from .validar import leer_estructura, validar

ESTRUCTURA = "nexus-estructura.json"  # ficha 031: la deja Nexus en el ZIP de la CI (tablas en uso, sin datos)

# Resultado de una tool de cubos: (sin problemas, texto de la fila).
RevisarCubo = Callable[[ToolDeclarada], tuple[bool, str]]


def _cubo_solo_reglas(tool: ToolDeclarada) -> tuple[bool, str]:
    return True, f"✅ {tool.titulo} (cubos: formato y reglas)"


def revisar(repo: Path, evento: dict | None = None, revisar_cubo: RevisarCubo = _cubo_solo_reglas
            ) -> tuple[bool, str]:
    carpeta = repo / "tools"
    lineas = ["## Revisión de tools Nexus", ""]
    if not carpeta.is_dir():
        return False, "\n".join(lineas + ["❌ No existe la carpeta `tools/`."])
    estructura = leer_estructura(repo / ESTRUCTURA)
    validas, errores = validar(carpeta, estructura)

    filas: list[tuple[str, str]] = []
    ok = not errores
    for nombre, tool in sorted(validas.items()):
        if tool.origen == "cubo":
            bien, texto = revisar_cubo(tool)
            ok = ok and bien
            filas.append((tool.archivo, texto))
        else:
            filas.append((tool.archivo, f"✅ {tool.titulo} (Odoo: formato y lista blanca)"))
    for archivo, e in sorted(errores.items()):
        filas.append((archivo, "❌ " + "; ".join(e)))

    if estructura is None and any(t.origen == "cubo" for t in validas.values()):
        lineas += [f"ℹ️ Sin `{ESTRUCTURA}`: no se verificaron tablas ni columnas de las tools de cubos y tablas "
                   "(descárguelo con el ZIP de la CI desde la consola de Nexus).", ""]
    lineas += ["| Tool | Resultado |", "|---|---|"]
    lineas += [f"| `{a}` | {r} |" for a, r in filas] or ["| — | No hay archivos .yml en `tools/` |"]
    reglas = reglas_pr(evento or {})
    if reglas:
        ok = False
        lineas += ["", "### Reglas del repositorio", ""] + [f"- ❌ {r}" for r in reglas]
    lineas += ["", "**Resultado: ✅ todo en orden**" if ok else "**Resultado: ❌ hay observaciones**"]
    return ok, "\n".join(lineas)


def evento_github() -> dict | None:
    if not os.environ.get("GITHUB_EVENT_PATH"):
        return None
    try:
        return json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main(argv: list[str] | None = None, revisar_cubo: RevisarCubo = _cubo_solo_reglas,
         programa: str = "odoo_mcp.declarativas.revision") -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(f"Uso: python -m {programa} <carpeta-del-repositorio>")
        return 2
    ok, resumen = revisar(Path(args[0]), evento_github(), revisar_cubo)
    print(resumen)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
