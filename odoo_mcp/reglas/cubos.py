"""Reglas de cubos (públicas, ficha 025): tipos de cubo y columnas con que una fila indica su empresa."""

TIPOS_CUBO = ("stock", "ventas", "cuentas_por_cobrar", "cuentas_por_pagar", "general")
# Columnas con que un cubo puede indicar la empresa de cada fila (cubo de varias empresas).
COLUMNAS_EMPRESA = ("company_id", "empresa")  # id de res.company | nombre de la empresa
# Tablas de Odoo con datos personales o secretos. Se pueden registrar (ficha 031) y una tool solo puede usarlas
# nombrándolas (``tabla:``) y con columnas de COLUMNAS_PERMITIDAS (fase 3). La consola usa la misma lista.
SENSIBLES = ("res_users", "res_partner", "hr_employee", "res_users_apikeys", "ir_config_parameter",
             "mail_message", "account_move", "sale_order", "hr_contract", "res_partner_bank")

# Ficha 031, fase 3 (cierra el hallazgo de la 026): columnas que una tool puede usar en cada tabla sensible.
# Solo montos, fechas, estados y agrupaciones que no identifican personas (diario, moneda, equipo, país).
# Nunca: partner_id, *_user_id, *_uid, ref, narration, access_token, invoice_origin, payment_reference, name.
# La empresa de cada fila (company_id) la maneja Nexus. Una tabla sin entrada (o vacía) no se puede usar.
COLUMNAS_PERMITIDAS = {
    "account_move": frozenset({
        "date", "invoice_date", "invoice_date_due", "move_type", "state", "payment_state", "journal_id",
        "currency_id", "amount_untaxed", "amount_tax", "amount_total", "amount_residual", "amount_untaxed_signed",
        "amount_tax_signed", "amount_total_signed", "amount_residual_signed"}),
    "sale_order": frozenset({
        "date_order", "state", "invoice_status", "team_id", "currency_id", "amount_untaxed", "amount_tax",
        "amount_total"}),
    "res_partner": frozenset({"is_company", "country_id", "active"}),
    # Sin columnas permitidas (personas, credenciales, salarios, mensajes, cuentas bancarias):
    "res_users": frozenset(), "res_users_apikeys": frozenset(), "ir_config_parameter": frozenset(),
    "hr_employee": frozenset(), "hr_contract": frozenset(), "mail_message": frozenset(),
    "res_partner_bank": frozenset(),
}
