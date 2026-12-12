"""Nombres reservados (públicos, ficha 025): una tool de cliente no puede llamarse como una del producto.

Una prueba del servidor verifica que coincidan con las tools programadas y con el catálogo.
"""

# Tools programadas del servidor.
TOOLS_PRODUCTO = frozenset({"estado_servidor", "resumen_ventas", "resumen_facturacion", "cuentas_por_cobrar",
                            "comparativo_ventas", "stock_cubos"})
# Tools del catálogo del producto (YAML que trae Nexus).
TOOLS_CATALOGO = frozenset({"ventas_cubos", "cuentas_por_cobrar_cubos", "cuentas_por_pagar_cubos"})

RESERVADOS = TOOLS_PRODUCTO | TOOLS_CATALOGO
