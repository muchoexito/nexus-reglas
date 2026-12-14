"""Formato YAML v1 de las tools declarativas (P-23, ficha 022 §1).

Lectura y **validación estática**: no se conecta a nada. Es el mismo
código que usa la CI del repositorio de tools, el Pull en Nexus develop y
el servidor de producción, para que nunca digan cosas distintas.

Reglas (Ley 21.719 y frontera del servidor):

- Odoo: solo modelos de reporte y campos de la lista blanca del producto
  (``odoo_client.CAMPOS_PERMITIDOS``); métricas solo ``sum``.
- Cubos y tablas: no hay lista fija de tablas (cada cliente es distinto). La
  tool elige sus tablas por tipo (``cubo: stock``) o nombra una tabla en uso
  en el cliente (``tabla: stock_quant``, ficha 031). Toda
  columna usada se **declara** con su clase; las dimensiones declaran
  ``personal: no``; un nombre que parece dato personal (rut, cliente,
  vendedor, correo…) bloquea la tool.
- Solo agregados por dimensiones declaradas: nunca filas sueltas.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from ..reglas.cubos import COLUMNAS_EMPRESA, COLUMNAS_PERMITIDAS, SENSIBLES, TIPOS_CUBO
from ..reglas.odoo import CAMPOS_PERMITIDOS, GRANULARIDADES_FECHA, OPERADORES_PERMITIDOS

FORMATO = 1
NOMBRE = re.compile(r"^[a-z][a-z0-9_]{2,40}$")
COLUMNA = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
TABLA = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
CLAVE = re.compile(r"^[a-z][a-z0-9_]{0,30}$")
MAX_BYTES = 20_000          # por archivo
MAX_TOOLS = 100             # por carpeta
MAX_METRICAS = 6
MAX_DIMENSIONES = 12
MAX_FILTROS = 6
MAX_VALORES_FILTRO = 50
MAX_DIAS = 731
TOP_MAXIMO = 50

# Odoo: modelos de reporte que una tool declarativa puede consultar y, de cada uno, qué es métrica
# (con su clase) y qué es dimensión. Todo dentro de CAMPOS_PERMITIDOS (lo verifica una prueba).
MODELOS_ODOO: dict[str, dict] = {
    "sale.report": {
        "metricas": {"price_subtotal": "monto", "price_total": "monto", "product_uom_qty": "cantidad"},
        "dimensiones": {"date", "state", "company_id", "team_id", "product_id", "categ_id"},
        "fechas": {"date"},
    },
    "account.invoice.report": {
        "metricas": {"price_subtotal": "monto", "price_total": "monto", "inventory_value": "monto",
                     "quantity": "cantidad"},
        "dimensiones": {"invoice_date", "move_type", "state", "company_id", "product_id", "product_categ_id"},
        "fechas": {"invoice_date"},
    },
    "account.move": {
        "metricas": {"amount_untaxed_signed": "monto", "amount_total_signed": "monto"},
        "dimensiones": {"invoice_date", "move_type", "state", "company_id"},
        "fechas": {"invoice_date"},
    },
}
AGREGADOS_ODOO = frozenset({"sum"})
AGREGADOS_CUBO = frozenset({"sum", "avg", "min", "max", "count"})
CLASES = frozenset({"monto", "cantidad", "fecha", "dimension"})
OPERADORES_CUBO = frozenset({"=", "!=", "<", "<=", ">", ">=", "in", "not in"})
EMPRESA = "empresa"  # dimensión especial: la empresa de cada fila (nombre desde Odoo)

# Palabras (partes del nombre separadas por «_») que indican un posible dato personal.
PALABRAS_PERSONALES = frozenset({
    "rut", "run", "dni", "vat", "email", "correo", "mail", "fono", "telefono", "celular", "movil", "phone",
    "direccion", "domicilio", "address", "calle", "vendedor", "vendedora", "seller", "salesperson", "cliente",
    "clientes", "customer", "partner", "nombre", "nombres", "apellido", "apellidos", "persona", "empleado",
    "trabajador", "employee", "contacto", "contact", "usuario", "user", "firstname", "lastname", "fullname",
    # Ficha 031, fase 3 (hallazgo de la 026): usuarios de Odoo, texto libre, referencias y secretos.
    "uid", "narration", "note", "notes", "nota", "notas", "comment", "comments", "comentario", "comentarios",
    "ref", "reference", "referencia", "origin", "token",
    "password", "secret", "signature",
})
COMBINACIONES_PERSONALES = ("full_name", "first_name", "last_name")

_METRICA = re.compile(r"^(sum|avg|min|max|count)\(\s*([a-z_][a-z0-9_]*|\*)\s*\)$")
_RATIO = re.compile(r"^ratio\(\s*([a-z][a-z0-9_]*)\s*,\s*([a-z][a-z0-9_]*)\s*\)$")
_ANTIGUEDAD = re.compile(r"^antiguedad\(\s*([a-z_][a-z0-9_]*)\s*\)$")


class FormatoInvalido(Exception):
    """Errores de una tool, en lenguaje claro (``errores``: lista de textos)."""

    def __init__(self, archivo: str, errores: list[str]) -> None:
        self.archivo = archivo
        self.errores = errores
        super().__init__(f"{archivo}: " + "; ".join(errores))


@dataclass(frozen=True)
class Metrica:
    nombre: str
    agregado: str           # sum | avg | min | max | count | ratio
    columna: str | None     # None en count(*) y ratio
    clase: str              # monto | cantidad | porcentaje
    ratio: tuple[str, str] | None = None  # (numerador, denominador): nombres de otras métricas

    @property
    def titulo(self) -> str:
        if self.agregado == "ratio":
            return _titulo(self.nombre.removesuffix("_pct")) + " %"
        return _titulo(self.nombre)


@dataclass(frozen=True)
class Dimension:
    nombre: str
    columna: str | None     # None en la dimensión especial «empresa»
    funcion: str | None     # day | week | month | quarter | year | antiguedad | None

    @property
    def titulo(self) -> str:
        return _titulo(self.nombre)

    @property
    def temporal(self) -> bool:
        return self.funcion in GRANULARIDADES_FECHA


@dataclass(frozen=True)
class ToolDeclarada:
    nombre: str
    titulo: str
    descripcion: str
    origen: str                       # odoo | cubo
    metricas: tuple[Metrica, ...]
    dimensiones: tuple[Dimension, ...]
    modelo: str | None = None         # odoo
    cubo: str | None = None           # cubo: tipo (019)
    tabla: str | None = None          # cubo: una tabla en uso en el cliente (ficha 031), en vez de un tipo
    fecha: str | None = None
    filtro_fijo: tuple[tuple, ...] = ()
    columnas: dict = field(default_factory=dict)  # cubo: columna -> {"clase", "personal"}
    periodo_max_dias: int | None = None
    top_defecto: int = 15
    top_maximo: int = TOP_MAXIMO
    archivo: str = ""

    @property
    def usa_empresa(self) -> bool:
        return True  # todas las tools aceptan filtrar por empresa (dentro de las de la persona)

    def dimension(self, nombre: str) -> Dimension:
        return next(d for d in self.dimensiones if d.nombre == nombre)

    def campos_declarados(self) -> list[str]:
        """Campos (Odoo) o columnas (cubo) que usa la tool, para explicar una falla de estructura."""
        vistos: list[str] = []
        for c in ([self.fecha] if self.fecha else []) + [m.columna for m in self.metricas] + \
                 [d.columna for d in self.dimensiones] + [f[0] for f in self.filtro_fijo]:
            if c and c != "*" and c not in vistos:
                vistos.append(c)
        return vistos


def _titulo(clave: str) -> str:
    texto = clave.replace("_", " ")
    return texto[:1].upper() + texto[1:]


def parece_personal(nombre: str) -> bool:
    """¿El nombre de una columna o dimensión sugiere un dato de persona? (no es una barrera completa:
    la declaración ``personal: no`` la firma quien escribe y la revisa quien aprueba el PR)."""
    n = nombre.lower()
    if any(c in n for c in COMBINACIONES_PERSONALES):
        return True
    return any(p in PALABRAS_PERSONALES for p in n.split("_"))


# -- Lectura -----------------------------------------------------------------
def leer_archivo(ruta: Path, tools_base: frozenset[str] = frozenset()) -> ToolDeclarada:
    try:
        crudo = ruta.read_bytes()
    except OSError:
        raise FormatoInvalido(ruta.name, ["no se pudo leer el archivo"]) from None
    if len(crudo) > MAX_BYTES:
        raise FormatoInvalido(ruta.name, [f"el archivo supera {MAX_BYTES // 1000} KB"])
    try:
        datos = yaml.safe_load(crudo.decode("utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        linea = getattr(getattr(exc, "problem_mark", None), "line", None)
        donde = f" (línea {linea + 1})" if linea is not None else ""
        raise FormatoInvalido(ruta.name, [f"YAML inválido{donde}"]) from None
    tool = parsear(datos, ruta.name, tools_base)
    if ruta.stem != tool.nombre:
        raise FormatoInvalido(ruta.name, [f"el archivo debe llamarse {tool.nombre}.yml"])
    return tool


def leer_carpeta(carpeta: Path, tools_base: frozenset[str] = frozenset()
                 ) -> tuple[dict[str, ToolDeclarada], dict[str, list[str]]]:
    """Todas las ``*.yml`` de una carpeta: (válidas por nombre, errores por archivo)."""
    validas: dict[str, ToolDeclarada] = {}
    errores: dict[str, list[str]] = {}
    if not carpeta.is_dir():
        return validas, errores
    archivos = sorted(p for p in carpeta.iterdir() if p.suffix in (".yml", ".yaml") and p.is_file())
    if len(archivos) > MAX_TOOLS:
        errores[carpeta.name] = [f"hay más de {MAX_TOOLS} tools; se leen solo las primeras {MAX_TOOLS}"]
        archivos = archivos[:MAX_TOOLS]
    for ruta in archivos:
        try:
            tool = leer_archivo(ruta, tools_base)
        except FormatoInvalido as exc:
            errores[ruta.name] = exc.errores
            continue
        if tool.nombre in validas:
            errores[ruta.name] = [f"el nombre «{tool.nombre}» ya está usado por otra tool"]
            continue
        validas[tool.nombre] = tool
    return validas, errores


# -- Validación ----------------------------------------------------------------
def parsear(datos: object, archivo: str = "tool", tools_base: frozenset[str] = frozenset()) -> ToolDeclarada:
    """Valida un YAML ya cargado. Junta todos los errores antes de rechazar."""
    e: list[str] = []
    if not isinstance(datos, dict):
        raise FormatoInvalido(archivo, ["el archivo debe ser un objeto YAML (clave: valor)"])
    conocidas = {"formato", "nombre", "titulo", "descripcion", "origen", "modelo", "cubo", "tabla", "fecha", "filtro_fijo",
                 "metricas", "agrupar_por", "columnas", "parametros"}
    sobran = sorted(set(map(str, datos)) - conocidas)
    if sobran:
        e.append(f"claves no reconocidas: {', '.join(sobran)}")
    if datos.get("formato") != FORMATO:
        e.append(f"«formato» debe ser {FORMATO}")

    nombre = datos.get("nombre")
    if not isinstance(nombre, str) or not NOMBRE.match(nombre):
        e.append("«nombre» debe ser snake_case de 3 a 41 caracteres (a-z, 0-9, _)")
        nombre = "tool"
    elif nombre in tools_base:
        e.append(f"«{nombre}» es una tool base de Nexus: use otro nombre")
    titulo = datos.get("titulo")
    if not isinstance(titulo, str) or not 3 <= len(titulo.strip()) <= 60:
        e.append("«titulo» es obligatorio (3 a 60 caracteres)")
        titulo = nombre
    descripcion = datos.get("descripcion")
    if not isinstance(descripcion, str) or not 20 <= len(descripcion.strip()) <= 1000:
        e.append("«descripcion» es obligatoria (20 a 1000 caracteres): explique qué entrega y distinga empresa, "
                 "marca, categoría y cliente")
        descripcion = ""

    origen = datos.get("origen")
    if origen not in ("odoo", "cubo"):
        e.append("«origen» debe ser odoo o cubo")
        raise FormatoInvalido(archivo, e)

    top_defecto, top_maximo, max_dias = _parametros(datos.get("parametros"), e)
    columnas: dict = {}
    modelo = cubo = tabla = None
    if origen == "odoo":
        modelo = datos.get("modelo")
        if modelo not in MODELOS_ODOO:
            e.append(f"«modelo» debe ser uno de: {', '.join(sorted(MODELOS_ODOO))}")
            raise FormatoInvalido(archivo, e)
        for clave in ("cubo", "tabla", "columnas"):
            if clave in datos:
                e.append(f"«{clave}» solo aplica a tools de cubos y tablas")
    elif "tabla" in datos:
        # Ficha 031: una tabla registrada en «Cubos y tablas» del cliente (se verifica en el Pull y al usarla).
        tabla = datos.get("tabla")
        if "cubo" in datos:
            e.append("use «cubo» (un tipo) o «tabla» (una tabla), no ambos")
        if not isinstance(tabla, str) or not TABLA.match(tabla):
            e.append("«tabla» debe ser el nombre de una tabla (a-z, 0-9, _)")
            tabla = None
        if "modelo" in datos:
            e.append("«modelo» solo aplica a tools de Odoo")
        columnas = _columnas(datos.get("columnas"), e)
        if tabla in SENSIBLES:  # ficha 031, fase 3: solo columnas permitidas de esa tabla
            permitidas = COLUMNAS_PERMITIDAS.get(tabla, frozenset())
            if not permitidas:
                e.append(f"«tabla»: {tabla} tiene datos de personas o secretos y no se permite en tools")
            else:
                fuera = sorted(set(columnas) - permitidas)
                if fuera:
                    e.append(f"«tabla» {tabla} tiene datos personales: no se permiten las columnas "
                             f"{', '.join(fuera)} (permitidas: {', '.join(sorted(permitidas))})")
    else:
        cubo = datos.get("cubo")
        if cubo not in TIPOS_CUBO or cubo == "general":
            e.append(f"«cubo» debe ser un tipo de cubo: {', '.join(t for t in TIPOS_CUBO if t != 'general')} "
                     "(o nombre una tabla con «tabla»)")
        if "modelo" in datos:
            e.append("«modelo» solo aplica a tools de Odoo")
        columnas = _columnas(datos.get("columnas"), e)

    fecha = datos.get("fecha")
    if fecha is not None:
        if not isinstance(fecha, str):
            e.append("«fecha» debe ser el nombre de un campo o columna")
            fecha = None
        elif origen == "odoo" and fecha not in MODELOS_ODOO[modelo]["fechas"]:
            e.append(f"«fecha» en {modelo} debe ser: {', '.join(sorted(MODELOS_ODOO[modelo]['fechas']))}")
        elif origen == "cubo" and columnas.get(fecha, {}).get("clase") != "fecha":
            e.append(f"«fecha»: la columna «{fecha}» debe estar declarada con clase: fecha")
    if fecha and max_dias is None:
        e.append("con «fecha» se requiere parametros.periodo.max_dias")
    if not fecha and max_dias is not None:
        e.append("parametros.periodo requiere «fecha»")

    metricas = _metricas(datos.get("metricas"), origen, modelo, columnas, e)
    dimensiones = _dimensiones(datos.get("agrupar_por"), origen, modelo, columnas, e)
    filtros = _filtros(datos.get("filtro_fijo"), origen, modelo, columnas, e)

    if origen == "cubo":
        usadas = {m.columna for m in metricas} | {d.columna for d in dimensiones} | {f[0] for f in filtros}
        if fecha:
            usadas.add(fecha)
        sin_uso = sorted(set(columnas) - usadas - {None, "*"})
        if sin_uso:
            e.append(f"columnas declaradas que no se usan: {', '.join(sin_uso)}")

    if e:
        raise FormatoInvalido(archivo, e)
    return ToolDeclarada(
        nombre=nombre, titulo=titulo.strip(), descripcion=" ".join(descripcion.split()), origen=origen,
        metricas=metricas, dimensiones=dimensiones, modelo=modelo, cubo=cubo, tabla=tabla, fecha=fecha, filtro_fijo=filtros,
        columnas=columnas, periodo_max_dias=max_dias, top_defecto=top_defecto, top_maximo=top_maximo,
        archivo=archivo)


def _entero(valor, minimo: int, maximo: int) -> int | None:
    if isinstance(valor, int) and not isinstance(valor, bool) and minimo <= valor <= maximo:
        return valor
    return None


def _parametros(p, e: list[str]) -> tuple[int, int, int | None]:
    if p is None:
        p = {}
    if not isinstance(p, dict):
        e.append("«parametros» debe ser un objeto")
        return 15, TOP_MAXIMO, None
    sobran = sorted(set(map(str, p)) - {"periodo", "top"})
    if sobran:
        e.append(f"parámetros no reconocidos: {', '.join(sobran)} (se permiten periodo y top; la empresa la "
                 "agrega Nexus)")
    max_dias = None
    if "periodo" in p:
        periodo = p["periodo"]
        max_dias = _entero(periodo.get("max_dias") if isinstance(periodo, dict) else None, 1, MAX_DIAS)
        if max_dias is None:
            e.append(f"parametros.periodo.max_dias debe ser un entero entre 1 y {MAX_DIAS}")
    top = p.get("top", {})
    if not isinstance(top, dict):
        e.append("parametros.top debe ser un objeto {defecto, maximo}")
        return 15, TOP_MAXIMO, max_dias
    maximo = _entero(top.get("maximo", TOP_MAXIMO), 1, TOP_MAXIMO)
    if maximo is None:
        e.append(f"parametros.top.maximo debe estar entre 1 y {TOP_MAXIMO}")
        maximo = TOP_MAXIMO
    defecto = _entero(top.get("defecto", min(15, maximo)), 1, maximo)
    if defecto is None:
        e.append("parametros.top.defecto debe estar entre 1 y el máximo")
        defecto = min(15, maximo)
    return defecto, maximo, max_dias


def _columnas(crudas, e: list[str]) -> dict:
    if not isinstance(crudas, dict) or not crudas:
        e.append("«columnas» es obligatoria en cubos: declare cada columna usada con su clase")
        return {}
    columnas = {}
    for col, d in crudas.items():
        col = str(col)
        if not COLUMNA.match(col):
            e.append(f"columna «{col}»: nombre inválido")
            continue
        if col in COLUMNAS_EMPRESA:
            e.append(f"columna «{col}»: la empresa la maneja Nexus (use la dimensión «empresa»)")
            continue
        if not isinstance(d, dict) or d.get("clase") not in CLASES:
            e.append(f"columna «{col}»: declare clase: monto, cantidad, fecha o dimension")
            continue
        sobran = sorted(set(map(str, d)) - {"clase", "personal"})
        if sobran:
            e.append(f"columna «{col}»: claves no reconocidas: {', '.join(sobran)}")
        personal = d.get("personal")
        if d["clase"] == "dimension":
            if personal is True:
                e.append(f"columna «{col}»: una dimensión con datos personales no se permite (los alias de "
                         "personas jurídicas llegarán en otra versión del formato)")
            elif personal is not False:
                e.append(f"columna «{col}»: una dimensión debe declarar «personal: no» (revisado por quien "
                         "escribe y quien aprueba el PR)")
        if parece_personal(col):
            e.append(f"columna «{col}»: el nombre sugiere un dato personal (RUT, cliente, vendedor, contacto…); "
                     "no se permite")
        columnas[col] = {"clase": d["clase"], "personal": personal is True}
    return columnas


def _metricas(crudas, origen: str, modelo: str | None, columnas: dict, e: list[str]) -> tuple[Metrica, ...]:
    if not isinstance(crudas, dict) or not crudas:
        e.append("«metricas» es obligatoria (al menos una)")
        return ()
    if len(crudas) > MAX_METRICAS:
        e.append(f"máximo {MAX_METRICAS} métricas")
    metricas: list[Metrica] = []
    ratios: list[tuple[str, str, str]] = []
    for nombre, expr in crudas.items():
        nombre = str(nombre)
        if not CLAVE.match(nombre):
            e.append(f"métrica «{nombre}»: nombre inválido (snake_case)")
            continue
        if not isinstance(expr, str):
            e.append(f"métrica «{nombre}»: debe ser texto, p. ej. sum(columna)")
            continue
        expr = expr.strip()
        r = _RATIO.match(expr)
        if r:
            ratios.append((nombre, r.group(1), r.group(2)))
            continue
        m = _METRICA.match(expr)
        if not m:
            e.append(f"métrica «{nombre}»: use sum(...), avg(...), min(...), max(...), count(*) o ratio(a, b)")
            continue
        agregado, col = m.groups()
        if origen == "odoo":
            if agregado not in AGREGADOS_ODOO:
                e.append(f"métrica «{nombre}»: en Odoo solo se permite sum(...)")
                continue
            clase = MODELOS_ODOO[modelo]["metricas"].get(col)
            if clase is None:
                e.append(f"métrica «{nombre}»: «{col}» no es una métrica permitida en {modelo} "
                         f"({', '.join(sorted(MODELOS_ODOO[modelo]['metricas']))})")
                continue
        else:
            if agregado == "count":
                if col != "*":
                    e.append(f"métrica «{nombre}»: use count(*)")
                    continue
                clase, col = "cantidad", None
            else:
                clase = columnas.get(col, {}).get("clase")
                if clase not in ("monto", "cantidad"):
                    e.append(f"métrica «{nombre}»: la columna «{col}» debe estar declarada con clase monto o cantidad")
                    continue
        metricas.append(Metrica(nombre, agregado, col, clase))
    base = {m.nombre for m in metricas}
    for nombre, num, den in ratios:
        if num not in base or den not in base:
            e.append(f"métrica «{nombre}»: ratio(a, b) debe usar otras métricas de la tool (no ratios)")
            continue
        metricas.append(Metrica(nombre, "ratio", None, "porcentaje", (num, den)))
    if metricas and all(m.agregado == "ratio" for m in metricas):
        e.append("se requiere al menos una métrica que no sea ratio")
    return tuple(metricas)


def _dimensiones(crudas, origen: str, modelo: str | None, columnas: dict, e: list[str]) -> tuple[Dimension, ...]:
    if not isinstance(crudas, dict) or not crudas:
        e.append("«agrupar_por» es obligatoria (al menos una dimensión)")
        return ()
    if len(crudas) > MAX_DIMENSIONES:
        e.append(f"máximo {MAX_DIMENSIONES} dimensiones")
    dims: list[Dimension] = []
    for nombre, expr in crudas.items():
        nombre = str(nombre)
        if not CLAVE.match(nombre):
            e.append(f"dimensión «{nombre}»: nombre inválido (snake_case)")
            continue
        if parece_personal(nombre):
            e.append(f"dimensión «{nombre}»: el nombre sugiere un dato personal; no se permite")
            continue
        if not isinstance(expr, str):
            e.append(f"dimensión «{nombre}»: debe ser texto (columna, columna:month, antiguedad(columna) o empresa)")
            continue
        expr = expr.strip()
        if expr == EMPRESA:
            dims.append(Dimension(nombre, None, None))
            continue
        a = _ANTIGUEDAD.match(expr)
        if a:
            col, funcion = a.group(1), "antiguedad"
        else:
            col, _, funcion = expr.partition(":")
            funcion = funcion or None
            if funcion is not None and funcion not in GRANULARIDADES_FECHA:
                e.append(f"dimensión «{nombre}»: use :{', :'.join(sorted(GRANULARIDADES_FECHA))}")
                continue
        if origen == "odoo":
            info = MODELOS_ODOO[modelo]
            if funcion == "antiguedad":
                e.append(f"dimensión «{nombre}»: antiguedad(...) solo aplica a cubos")
                continue
            if col == "company_id":
                e.append(f"dimensión «{nombre}»: para agrupar por empresa use «empresa»")
                continue
            if col not in info["dimensiones"]:
                e.append(f"dimensión «{nombre}»: «{col}» no es una dimensión permitida en {modelo}")
                continue
            if (funcion is not None) != (col in info["fechas"]):
                e.append(f"dimensión «{nombre}»: las fechas se agrupan con granularidad (p. ej. {col}:month)")
                continue
        else:
            clase = columnas.get(col, {}).get("clase")
            if funcion is not None and clase != "fecha":
                e.append(f"dimensión «{nombre}»: «{col}» debe estar declarada con clase: fecha")
                continue
            if funcion is None and clase != "dimension":
                e.append(f"dimensión «{nombre}»: «{col}» debe estar declarada con clase: dimension")
                continue
        dims.append(Dimension(nombre, col, funcion))
    return tuple(dims)


def _filtros(crudos, origen: str, modelo: str | None, columnas: dict, e: list[str]) -> tuple[tuple, ...]:
    if crudos is None:
        return ()
    if not isinstance(crudos, list) or len(crudos) > MAX_FILTROS:
        e.append(f"«filtro_fijo» debe ser una lista de hasta {MAX_FILTROS} condiciones [campo, operador, valor]")
        return ()
    filtros = []
    for f in crudos:
        if not isinstance(f, list) or len(f) != 3 or not isinstance(f[0], str):
            e.append("«filtro_fijo»: cada condición es [campo, operador, valor]")
            continue
        campo, op, valor = f
        if origen == "odoo":
            if campo not in CAMPOS_PERMITIDOS[modelo] or campo == "company_id":
                e.append(f"«filtro_fijo»: el campo «{campo}» no está permitido en {modelo}")
                continue
            if op not in OPERADORES_PERMITIDOS:
                e.append(f"«filtro_fijo»: operador «{op}» no permitido")
                continue
        else:
            if campo not in columnas:
                e.append(f"«filtro_fijo»: la columna «{campo}» debe estar declarada")
                continue
            if op not in OPERADORES_CUBO:
                e.append(f"«filtro_fijo»: operador «{op}» no permitido ({', '.join(sorted(OPERADORES_CUBO))})")
                continue
        if op in ("in", "not in"):
            if (not isinstance(valor, list) or not 1 <= len(valor) <= MAX_VALORES_FILTRO
                    or not all(_escalar(v) for v in valor)):
                e.append(f"«filtro_fijo»: «{op}» requiere una lista de 1 a {MAX_VALORES_FILTRO} valores simples")
                continue
            valor = tuple(valor)
        elif not _escalar(valor):
            e.append("«filtro_fijo»: el valor debe ser texto, número o verdadero/falso")
            continue
        filtros.append((campo, op, valor))
    return tuple(filtros)


def _escalar(v) -> bool:
    return isinstance(v, (str, int, float, bool)) and (not isinstance(v, str) or len(v) <= 100)
