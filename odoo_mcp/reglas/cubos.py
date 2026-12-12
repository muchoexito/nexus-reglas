"""Reglas de cubos (públicas, ficha 025): tipos de cubo y columnas con que una fila indica su empresa."""

TIPOS_CUBO = ("stock", "ventas", "cuentas_por_cobrar", "cuentas_por_pagar", "general")
# Columnas con que un cubo puede indicar la empresa de cada fila (cubo de varias empresas).
COLUMNAS_EMPRESA = ("company_id", "empresa")  # id de res.company | nombre de la empresa
