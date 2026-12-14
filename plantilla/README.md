# Tools de Systcom Nexus — __CLIENTE__

Consultas (tools) que Systcom Nexus ofrece a las personas de __CLIENTE__,
escritas en YAML. Las reglas y el formato son públicos: https://github.com/muchoexito/nexus-reglas

## Cómo instalar esta CI

Sirve para un repositorio nuevo o uno que ya existe, antes o después de
registrarlo en Nexus. La CI es **recomendada, no obligatoria**: Nexus valida
cada tool en cada Pull igual.

1. Copie en la **raíz** del repositorio:
   - la carpeta `.github/` (en Mac y Linux está oculta: en Finder,
     `Cmd + Shift + .` para verla);
   - `nexus.yml`, `validar.sh` y `nexus-estructura.json`.
2. Si el repositorio ya tiene `.github/pull_request_template.md`, agregue al
   suyo la sección «Checklist Ley 21.719».
3. **No reemplace `tools/`**: sus tools se quedan como están. El ejemplo
   (`ventas_por_categoria.yml`) es solo de referencia; cópielo a `tools/`
   solo si quiere usarlo.
4. Cree las ramas `develop`, `staging` y `main` si no existen, y haga push.
5. En GitHub, la CI aparece en la pestaña **Actions** y deja su resultado en
   cada PR.

## Ramas

| Rama | Para qué | Dónde se carga |
|---|---|---|
| `develop` | trabajo de los colaboradores | — (se revisa en local con `./validar.sh` y en la CI) |
| `staging` | candidata revisada | Nexus de staging (botón **Pull staging** en la consola) |
| `main` | producción | Nexus de producción (botón **Pull**; solo si las tools son idénticas a las validadas en staging) |

Se avanza solo por PR: `develop` → `staging` → `main`.

## Cómo escribir una tool

1. Un archivo por tool en `tools/`, con el mismo nombre que su campo `nombre`.
2. Solo agregados (sumas, conteos, promedios) por las dimensiones que declara.
3. Nunca columnas que identifiquen personas (RUT, nombres, correo, teléfono,
   dirección, vendedor, empleado). Las dimensiones se declaran `personal: no`
   y eso lo firma quien escribe la tool.
4. La descripción distingue **empresa** (razón social), **marca**,
   **categoría** y **cliente**.
5. **Origen** de los datos:
   - `origen: odoo` con un `modelo` de reporte de Odoo (lista blanca).
   - `origen: cubo` con `cubo: <tipo>` (stock, ventas, cuentas por
     cobrar o pagar) para leer todos los cubos de ese tipo, o con
     `tabla: <nombre>` para leer **una tabla** que el cliente tenga en uso
     en Nexus (consola → «Cubos y tablas»). En las tablas con datos
     personales (`account_move`, `sale_order`, `res_partner`, …) solo
     se aceptan las columnas de `COLUMNAS_PERMITIDAS`, publicada en
     `odoo_mcp/reglas/cubos.py` (montos, fechas, estados; nunca el
     socio, los usuarios ni el texto libre).

## Estructura de las tablas (`nexus-estructura.json`)

Lo entrega la consola de Nexus en el ZIP de la CI: los nombres y tipos de
las columnas de las tablas **en uso** del cliente, sin datos ni conexión. Con
él, la CI verifica que cada tool use tablas en uso y columnas que existen con
el tipo correcto (montos y cantidades numéricos; fechas date o timestamp).
Si el cliente agrega o cambia tablas en «Cubos y tablas», descargue el ZIP de
nuevo y reemplace este archivo. Nexus hace la misma verificación en cada Pull
con la estructura vigente.

## Cómo revisar

- **En local**: `./validar.sh` (misma revisión que la CI).
- **CI**: GitHub la corre sola en cada push y PR, y deja el resultado
  (✅/❌ por tool) en el PR.

La revisión usa el validador público de Nexus (solo reglas): nunca se conecta
a nada ni usa datos. Es un aviso temprano: Nexus vuelve a aplicar las mismas
reglas en cada Pull, y una tool que no cumple no se carga.
