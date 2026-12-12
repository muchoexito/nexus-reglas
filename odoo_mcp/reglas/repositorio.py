"""Reglas del repositorio de tools (públicas, ficha 025): flujo de ramas y checklist de la Ley 21.719.

- Un PR hacia ``staging`` solo desde ``develop``; hacia ``main`` solo desde ``staging``.
- Esos PR llevan el checklist Ley 21.719 con todas sus casillas marcadas (lo marca una persona).
- Sin push directo a ``staging`` ni ``main``.
"""

from __future__ import annotations

import re

RAMA_ORIGEN = {"staging": "develop", "main": "staging"}
CHECKLIST = re.compile(r"^\s*[-*]\s*\[( |x|X)\]", re.MULTILINE)


def reglas_pr(evento: dict) -> list[str]:
    """Reglas del PR. En un push a ``staging``/``main`` la CI entrega el PR mergeado de ese commit
    (así un PR mergeado sin repetir la revisión igual queda en rojo) o ``push_directo``."""
    if evento.get("push_directo"):
        return [f"Push directo a «{evento['push_directo']}» sin PR: los cambios deben pasar por un PR."]
    pr = evento.get("pull_request")
    if not pr:
        return []
    base, origen = pr["base"]["ref"], pr["head"]["ref"]
    problemas = []
    if base in RAMA_ORIGEN and origen != RAMA_ORIGEN[base]:
        problemas.append(f"Un PR hacia «{base}» debe venir de «{RAMA_ORIGEN[base]}» (viene de «{origen}»).")
    if base in RAMA_ORIGEN:
        casillas = CHECKLIST.findall(pr.get("body") or "")
        if not casillas:
            problemas.append("Falta el checklist Ley 21.719 en la descripción del PR.")
        elif any(c == " " for c in casillas):
            problemas.append("El checklist Ley 21.719 tiene casillas sin marcar.")
    return problemas
