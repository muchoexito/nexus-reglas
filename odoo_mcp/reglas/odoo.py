"""Reglas de Odoo de Nexus (públicas, ficha 025): qué se puede consultar y cómo.

Listas blancas de modelos, campos, métodos, operadores, agregadores y granularidades, límites de filas y
la validación de una llamada **sin conectarse**. El servidor (``odoo_client``) aplica estas mismas reglas
antes de cada consulta; la CI de los repositorios de tools las aplica a cada tool declarada.
Sin dependencias del servidor: solo biblioteca estándar.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..declarativas.formato import Dimension, ToolDeclarada


class OdooError(Exception):
    """Error con mensaje apto para el usuario final (sin detalles internos)."""


METODOS_PERMITIDOS = frozenset({"read_group", "search_read"})

# Ley 21.719: no se incluyen campos de identificación de personas
# (nombre de cliente, vendedor, RUT, email, teléfono, dirección).
CAMPOS_PERMITIDOS: dict[str, frozenset[str]] = {
    "res.company": frozenset({"id", "name", "currency_id"}),
    "sale.report": frozenset({
        "date", "state", "company_id", "team_id", "product_id", "categ_id",
        "price_subtotal", "price_total", "product_uom_qty", "order_reference",
    }),
    "account.invoice.report": frozenset({
        "invoice_date", "move_type", "state", "company_id", "product_id",
        "product_categ_id", "price_subtotal", "quantity",
        # P-14: bruto y costo (costo estándar actual, con signo contable: negativo en facturas).
        "price_total", "inventory_value",
    }),
    "account.move": frozenset({
        "invoice_date", "move_type", "state", "company_id", "amount_untaxed_signed",
        "amount_total_signed",  # P-14: bruto (IVA = bruto − neto)
    }),
    "account.account": frozenset({"id", "account_type"}),
    # Uso interno: el RUT solo se usa en el servidor para clasificar persona
    # natural/jurídica (Ley 21.719) y NUNCA se incluye en una respuesta.
    "res.partner": frozenset({"id", "vat", "is_company"}),
    "account.move.line": frozenset({
        "date_maturity", "amount_residual", "account_id", "parent_state",
        "reconciled", "company_id",
        # Solo se agrupa por partner cuando es empresa (persona jurídica);
        # las personas naturales se devuelven únicamente agregadas.
        "partner_id", "partner_id.is_company",
    }),
    # Catálogo técnico (P-12): solo el código de los idiomas activos, para
    # elegir el idioma del contexto. No contiene datos de negocio ni personales.
    "res.lang": frozenset({"code", "active"}),
}

OPERADORES_PERMITIDOS = frozenset({"=", "!=", "<", "<=", ">", ">=", "in", "not in", "ilike"})
AGREGADORES_PERMITIDOS = frozenset({"sum", "count_distinct"})
GRANULARIDADES_FECHA = frozenset({"day", "week", "month", "quarter", "year"})
KWARGS_PERMITIDOS = {
    "read_group": frozenset({"orderby", "limit", "lazy"}),
    "search_read": frozenset({"fields", "order", "limit"}),
}
LIMITE_MAXIMO_FILAS = 200
MAX_VALORES_LISTA = 500
TIPOS_ESCALARES = (str, int, float, bool, type(None))


# -- Validación ---------------------------------------------------------------
def _validar_campo(modelo: str, campo: str) -> None:
    if campo not in CAMPOS_PERMITIDOS[modelo]:
        raise OdooError(f"Campo no permitido en {modelo}: {campo}")


def _validar_fields(modelo: str, fields: list) -> None:
    if not isinstance(fields, list) or not fields:
        raise OdooError("Se requiere una lista explícita de campos.")
    for f in fields:
        if not isinstance(f, str):
            raise OdooError("Especificación de campo inválida.")
        campo, _, agregador = f.partition(":")
        _validar_campo(modelo, campo)
        if agregador and agregador not in AGREGADORES_PERMITIDOS:
            raise OdooError(f"Agregador no permitido: {agregador}")


def _validar_groupby(modelo: str, groupby: list) -> None:
    if not isinstance(groupby, list) or len(groupby) > 1:
        raise OdooError("Se permite agrupar por un solo campo.")
    for g in groupby:
        campo, _, granularidad = str(g).partition(":")
        _validar_campo(modelo, campo)
        if granularidad and granularidad not in GRANULARIDADES_FECHA:
            raise OdooError(f"Granularidad no permitida: {granularidad}")


def _validar_orden(modelo: str, orden: str | None) -> None:
    if not orden:
        return
    for parte in orden.split(","):
        tokens = parte.split()
        if not tokens or len(tokens) > 2 or (len(tokens) == 2 and tokens[1].lower() not in ("asc", "desc")):
            raise OdooError("Orden inválido.")
        _validar_campo(modelo, tokens[0].partition(":")[0])


def _validar_valor(valor: Any) -> None:
    if isinstance(valor, (list, tuple)):
        if len(valor) > MAX_VALORES_LISTA or not all(isinstance(v, TIPOS_ESCALARES) for v in valor):
            raise OdooError("Valor de filtro inválido.")
    elif not isinstance(valor, TIPOS_ESCALARES):
        raise OdooError("Valor de filtro inválido.")


def _validar_domain(modelo: str, domain: list) -> None:
    if not isinstance(domain, list):
        raise OdooError("Filtro inválido.")
    for cond in domain:
        # Solo tripletas: se prohíben '|', '&', '!' para que nadie pueda
        # anular por OR el filtro de empresa u otros filtros obligatorios.
        if not isinstance(cond, (list, tuple)) or len(cond) != 3:
            raise OdooError("Filtro inválido: solo se permiten condiciones simples.")
        campo, operador, valor = cond
        _validar_campo(modelo, campo)
        if operador not in OPERADORES_PERMITIDOS:
            raise OdooError(f"Operador no permitido: {operador}")
        _validar_valor(valor)


def _validar_limite(metodo: str, args: list, kwargs: dict) -> None:
    agrupa = metodo == "read_group" and bool(args[2])
    if metodo == "search_read" or agrupa:
        limite = kwargs.get("limit")
        if not isinstance(limite, int) or not 1 <= limite <= LIMITE_MAXIMO_FILAS:
            raise OdooError(f"Toda consulta debe tener un límite entre 1 y {LIMITE_MAXIMO_FILAS} filas.")


def validar_llamada(modelo: str, metodo: str, args: list, kwargs: dict) -> None:
    if metodo not in METODOS_PERMITIDOS:
        raise OdooError(f"Método no permitido: {metodo}")
    if modelo not in CAMPOS_PERMITIDOS:
        raise OdooError(f"Modelo no permitido: {modelo}")
    desconocidos = set(kwargs) - KWARGS_PERMITIDOS[metodo]
    if desconocidos:
        raise OdooError(f"Parámetros no permitidos: {', '.join(sorted(desconocidos))}")

    if metodo == "read_group":
        if len(args) != 3:
            raise OdooError("read_group requiere dominio, campos y agrupación.")
        domain, fields, groupby = args
        _validar_domain(modelo, domain)
        _validar_fields(modelo, fields)
        _validar_groupby(modelo, groupby)
        _validar_orden(modelo, kwargs.get("orderby"))
    else:  # search_read
        if len(args) != 1:
            raise OdooError("search_read requiere solo el dominio como argumento posicional.")
        _validar_domain(modelo, args[0])
        _validar_fields(modelo, kwargs.get("fields"))
        _validar_orden(modelo, kwargs.get("order"))
    _validar_limite(metodo, args, kwargs)


# -- Tools declaradas ----------------------------------------------------------

def groupby_odoo(dim: Dimension) -> str:
    """Agrupación de ``read_group`` para una dimensión (sin dimensión: por empresa)."""
    if dim.columna is None:
        return "company_id"
    return f"{dim.columna}:{dim.funcion}" if dim.funcion else dim.columna


def validar_sin_conexion(tool: ToolDeclarada) -> None:
    """Arma las llamadas que haría la tool y las pasa por ``validar_llamada`` (sin conectarse a Odoo)."""
    sumas = [m for m in tool.metricas if m.agregado == "sum"]
    if not sumas:
        raise OdooError("La tool no tiene métricas sum().")
    campos = list(dict.fromkeys(f"{m.columna}:sum" for m in sumas))
    dominio = [list(f) for f in tool.filtro_fijo]
    if tool.fecha:
        dominio.append([tool.fecha, ">=", "2026-01-01"])
    for dim in tool.dimensiones:
        validar_llamada(tool.modelo, "read_group", [dominio, campos, [groupby_odoo(dim)]],
                        {"lazy": False, "orderby": f"{sumas[0].columna} desc", "limit": tool.top_maximo})
