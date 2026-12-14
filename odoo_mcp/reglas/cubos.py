"""Reglas de cubos (públicas, ficha 025): tipos de cubo y columnas con que una fila indica su empresa."""

TIPOS_CUBO = ("stock", "ventas", "cuentas_por_cobrar", "cuentas_por_pagar", "general")
# Columnas con que un cubo puede indicar la empresa de cada fila (cubo de varias empresas).
COLUMNAS_EMPRESA = ("company_id", "empresa")  # id de res.company | nombre de la empresa
# Tablas de Odoo con datos personales o secretos. Se pueden registrar (ficha 031), pero ninguna tool las lee hasta
# que existan las reglas de columnas permitidas (ficha 031, fase 3). La consola usa la misma lista.
SENSIBLES = ("res_users", "res_partner", "hr_employee", "res_users_apikeys", "ir_config_parameter",
             "mail_message", "account_move", "sale_order", "hr_contract", "res_partner_bank")
