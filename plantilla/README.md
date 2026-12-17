# Tools de Systcom Nexus — __CLIENTE__

Este repositorio contiene las **tools** (consultas) que Systcom Nexus ofrece a
las personas de __CLIENTE__ desde su asistente de IA. Cada tool es un archivo
YAML en `tools/`. Nexus las ejecuta sobre los datos de la empresa en **solo
lectura** y entrega **solo totales agrupados**, nunca filas sueltas ni datos de
personas.

**Este archivo es la guía completa para desarrollar.** Sirve para trabajar a
mano o con cualquier asistente de IA: si usa uno, pídale que lea este README
antes de escribir o cambiar una tool. No necesita acceso a Nexus ni a los
datos de la empresa: todo lo necesario está aquí y en el ZIP.

## Índice

1. [Qué trae el ZIP](#1-qué-trae-el-zip)
2. [Requisitos](#2-requisitos)
3. [Puesta en marcha](#3-puesta-en-marcha)
4. [Ramas y flujo de trabajo](#4-ramas-y-flujo-de-trabajo)
5. [Cómo escribir una tool](#5-cómo-escribir-una-tool)
6. [Datos personales (Ley 21.719)](#6-datos-personales-ley-21719)
7. [Cómo se revisa: local y CI](#7-cómo-se-revisa-local-y-ci)
8. [Errores frecuentes](#8-errores-frecuentes)
9. [Límites](#9-límites)

## 1. Qué trae el ZIP

Lo descarga Systcom o el administrador de la empresa desde la consola de Nexus
(cliente → **Tools** → **Descargar CI (.zip)**). Se descomprime en la **raíz**
del repositorio.

| Archivo | Para qué |
|---|---|
| `README.md` | Esta guía |
| `nexus.yml` | Identifica al cliente en Nexus (`cliente`), la versión del formato (`formato`) y la versión de las reglas con que se revisa (`validador`). No se edita salvo que Systcom lo indique |
| `nexus-estructura.json` | Las tablas que la empresa tiene **en uso** en Nexus, con sus columnas y tipos (sin datos). La revisión lo usa para comprobar que cada tool lea tablas y columnas que existen |
| `validar.sh` | Revisión en su computador, igual a la de la CI |
| `.github/workflows/validar.yml` | La CI: revisa las tools en cada push y en cada PR |
| `.github/pull_request_template.md` | Plantilla de PR con el checklist Ley 21.719 |
| `ejemplos/` | Tools de ejemplo, solo de referencia (no se cargan) |

Las tools van en la carpeta `tools/`, que usted crea. Solo se cargan los
archivos `tools/*.yml`.

## 2. Requisitos

- **Git** y una cuenta con acceso al repositorio en GitHub.
- **Docker**, para `./validar.sh` (descarga la imagen pública del validador).
- Un editor de texto. Opcional: el asistente de IA que prefiera.

## 3. Puesta en marcha

### Repositorio nuevo

1. Cree una carpeta para el proyecto y descomprima el ZIP en su raíz (en Mac y
   Linux, `.github/` queda oculta: en Finder, `Cmd + Shift + .` para verla).
2. Cree la carpeta `tools/`. Si quiere partir de un ejemplo, cópielo desde
   `ejemplos/` a `tools/` y ajústelo.
3. Inicie el repositorio en la rama `develop` y súbalo al repositorio que
   Systcom creó para la empresa (privado, `nexus-tools-<cliente>`):

   ```bash
   git init -b develop
   git add .
   git commit -m "Repositorio de tools de Nexus"
   git remote add origin git@github.com:<organización>/nexus-tools-<cliente>.git
   git push -u origin develop
   ```

4. Cree `staging` y `main` desde `develop` y súbalas:

   ```bash
   git branch staging && git branch main
   git push origin staging main
   ```

5. **Conexión con Nexus**: en la consola (cliente → **Tools** →
   **Repositorio**) se registra la URL SSH del repositorio y Nexus genera una
   llave. Pegue la **llave pública** en GitHub → *Settings* → *Deploy keys*,
   **sin** permiso de escritura (Nexus solo lee). Luego **Probar** en la
   consola.
6. Si su plan de GitHub lo permite (en repositorios privados no está en el
   plan gratuito), proteja `staging` y `main` en *Settings* → *Branches* para
   que solo se actualicen por PR. Sin esa protección, la CI igual marca ❌
   todo push directo a esas ramas y Nexus solo carga en producción lo que
   pasó por staging.

### Repositorio que ya existe

Copie en su raíz `.github/`, `nexus.yml`, `validar.sh`,
`nexus-estructura.json` y `ejemplos/`. **No reemplace `tools/`**. Si ya tiene
`.github/pull_request_template.md`, agregue a la suya la sección «Checklist
Ley 21.719». Si ya tiene un `README.md`, guarde esta guía con otro nombre.

## 4. Ramas y flujo de trabajo

| Rama | Para qué | Cómo llega a Nexus |
|---|---|---|
| `develop` | Trabajo diario | No se carga. Se revisa con `./validar.sh` y la CI |
| `staging` | Versión candidata | Botón **Pull** del canal staging en la consola |
| `main` | Producción | Botón **Pull** del canal producción; solo acepta tools idénticas a las validadas en staging |

Se avanza **solo por PR**: `develop` → `staging` → `main`. Un push directo a
`staging` o `main`, o un PR que venga de otra rama, no pasa la revisión.

Ciclo de una tool:

1. Escriba o cambie la tool en `develop` (o en una rama de trabajo con PR hacia
   `develop`) y revise con `./validar.sh`.
2. PR `develop` → `staging`. Complete la descripción y marque el **checklist
   Ley 21.719**: lo marca una **persona** que revisó la tool.
3. Con la CI en ✅, se hace el merge y alguien con acceso a la consola hace
   **Pull** de staging. La consola muestra el estado de cada tool.
4. Pruebe la tool desde el asistente de IA conectado al Nexus de staging.
5. PR `staging` → `main`, mismo checklist. Tras el merge, **Pull** de
   producción: la consola pide confirmar la revisión frente a la Ley 21.719 y
   queda registrado quién la hizo.

Nexus vuelve a revisar cada tool en cada Pull: **una tool que no cumple no se
carga**, con o sin CI. Las demás se cargan igual.

## 5. Cómo escribir una tool

### 5.1 Reglas generales

- Un archivo por tool: `tools/<nombre>.yml`, con el mismo nombre que su campo
  `nombre`.
- `nombre`: snake_case, de 3 a 41 caracteres (`a-z`, `0-9`, `_`), único. No
  puede repetir el nombre de una tool propia de Nexus.
- `titulo`: de 3 a 60 caracteres. Es lo que ve el administrador y el asistente.
- `descripcion`: de 20 a 1000 caracteres. El asistente la usa para elegir la
  tool: diga qué entrega y distinga **empresa** (la razón social que vende o
  compra), **marca**, **categoría** y **cliente**.
- Claves permitidas: `formato`, `nombre`, `titulo`, `descripcion`, `origen`,
  `modelo`, `cubo`, `tabla`, `fecha`, `filtro_fijo`, `metricas`,
  `agrupar_por`, `columnas` y `parametros`. Cualquier otra se rechaza.
- `formato: 1` siempre.

### 5.2 Origen de los datos

| `origen` | Lee | Se indica con |
|---|---|---|
| `odoo` | Un reporte estándar de Odoo, en vivo | `modelo` |
| `cubo` | Todas las tablas de la empresa de un **tipo** de cubo (al cierre de su última carga) | `cubo: stock`, `ventas`, `cuentas_por_cobrar` o `cuentas_por_pagar` |
| `cubo` | **Una tabla** que la empresa tiene en uso en Nexus (está en `nexus-estructura.json`) | `tabla: <nombre>` |

### 5.3 Tools sobre Odoo (`origen: odoo`)

Solo estos modelos y campos:

| `modelo` | Métricas (solo `sum`) | Dimensiones | `fecha` |
|---|---|---|---|
| `sale.report` | `price_subtotal`, `price_total`, `product_uom_qty` | `date`, `state`, `company_id`, `team_id`, `product_id`, `categ_id` | `date` |
| `account.invoice.report` | `price_subtotal`, `price_total`, `inventory_value`, `quantity` | `invoice_date`, `move_type`, `state`, `company_id`, `product_id`, `product_categ_id` | `invoice_date` |
| `account.move` | `amount_untaxed_signed`, `amount_total_signed` | `invoice_date`, `move_type`, `state`, `company_id` | `invoice_date` |

Ejemplo (`ejemplos/ventas_por_categoria.yml`):

```yaml
formato: 1
nombre: ventas_por_categoria
titulo: Ventas por categoría
descripcion: >
  Venta neta confirmada por categoría de producto o por mes. «Empresa» es la
  razón social que vende; «categoría» describe el producto. No identifica
  clientes ni vendedores.
origen: odoo
modelo: sale.report
fecha: date
filtro_fijo:
  - [state, in, [sale, done]]
metricas:
  neto: sum(price_subtotal)
agrupar_por:
  categoria: categ_id
  mes: date:month
parametros:
  periodo: {max_dias: 366}
  top: {defecto: 10, maximo: 50}
```

### 5.4 Tools sobre cubos y tablas (`origen: cubo`)

Las tablas son distintas en cada empresa, así que **cada columna que use la
tool se declara** en `columnas` con su clase:

| `clase` | Qué es | Uso |
|---|---|---|
| `monto` | Dinero | Métricas |
| `cantidad` | Unidades, conteos | Métricas |
| `fecha` | Fecha o fecha y hora | `fecha` y dimensiones de tiempo |
| `dimension` | Algo por lo que se agrupa (marca, bodega, tramo…) | Dimensiones y filtros. Debe declarar `personal: no` |

`personal: no` lo **firma quien escribe la tool**: afirma que esa columna no
identifica a una persona. Lo revisa quien aprueba el PR.

No declare la columna de empresa (`company_id` o `empresa`): la maneja Nexus.
Para agrupar por empresa use la dimensión especial `empresa`.

Ejemplo (`ejemplos/cxc_por_tramo.yml`):

```yaml
formato: 1
nombre: cxc_por_tramo
titulo: Cuentas por cobrar por tramo
descripcion: >
  Saldo por cobrar por tramo de antigüedad del vencimiento y por empresa, desde
  los cubos de cuentas por cobrar (cierre de su última carga). «Empresa» es la
  razón social que emite la factura. No identifica clientes ni documentos.
origen: cubo
cubo: cuentas_por_cobrar
metricas:
  saldo: sum(sld_peso)
agrupar_por:
  tramo: antiguedad(fecha_vencimiento)
  empresa: empresa
columnas:
  sld_peso: {clase: monto}
  fecha_vencimiento: {clase: fecha}
parametros:
  top: {defecto: 10, maximo: 20}
```

Columnas que todo cubo de su tipo tiene (así se reconoce el tipo): **stock**
`almacen`, `numero_articulo`, `cantidad`, `costo`, `fecha_actual`, `marca`,
`categoria`, `temporada`, `genero`, `tipo_articulo`; **ventas** `fecha`, `sku`,
`qty`, `total_wo_tax`; **cuentas por cobrar o pagar** `fecha_vencimiento`,
`sld_peso`, `documento`, `cuenta`. Otras columnas de sus cubos aparecen en
`nexus-estructura.json`.

Con `tabla:` en vez de `cubo:` la tool lee una sola tabla. Las columnas deben
existir en `nexus-estructura.json` con un tipo coherente (montos y cantidades
numéricos; fechas `date` o `timestamp`).

**Tablas con datos de personas.** En `account_move`, `sale_order` y
`res_partner` solo se aceptan columnas de montos, fechas y estados (la lista
exacta está en `COLUMNAS_PERMITIDAS`, en
`odoo_mcp/reglas/cubos.py` de https://github.com/muchoexito/nexus-reglas).
`res_users`, `hr_employee`, `hr_contract`, `mail_message`,
`res_partner_bank`, `res_users_apikeys` e `ir_config_parameter` no se pueden
usar.

### 5.5 Métricas (`metricas`)

| Expresión | Dónde | Resultado |
|---|---|---|
| `sum(col)` | Odoo y cubos | Suma |
| `avg(col)`, `min(col)`, `max(col)` | Solo cubos | Promedio, mínimo, máximo |
| `count(*)` | Solo cubos | Cantidad de filas del grupo |
| `ratio(a, b)` | Solo cubos | Porcentaje a / b entre **otras** métricas de la tool (p. ej. margen sobre venta) |

Entre 1 y 6 métricas; al menos una que no sea `ratio`.

### 5.6 Dimensiones (`agrupar_por`)

El asistente solo puede agrupar por las dimensiones que la tool declara (hasta
12).

| Expresión | Qué hace |
|---|---|
| `columna` | Agrupa por esa columna |
| `columna:month` | Fechas por `day`, `week`, `month`, `quarter` o `year` (las fechas siempre llevan granularidad) |
| `antiguedad(columna)` | Solo cubos: tramos de antigüedad desde esa fecha |
| `empresa` | La empresa de cada fila (nombre desde Odoo) |

### 5.7 Fecha, filtros y parámetros

- `fecha`: el campo o columna con que se filtra el período. Si hay `fecha`, se
  exige `parametros.periodo.max_dias` (de 1 a 731).
- `filtro_fijo`: hasta 6 condiciones `[campo, operador, valor]` que siempre se
  aplican. Operadores: `=`, `!=`, `<`, `<=`, `>`, `>=`, `in`, `not in` (en Odoo
  también `ilike`). Con `in` y `not in`, una lista de 1 a 50 valores simples.
- `parametros.top: {defecto, maximo}`: cuántos grupos muestra (máximo 50); el
  resto se suma en «Otros».

### 5.8 Lo que Nexus agrega siempre

La tool no puede quitarlo: solo lectura; filtro por las empresas que cada
persona puede ver; Top N con «Otros»; pie con la fuente y la fecha de los
datos; límite de filas y de tiempo; errores en lenguaje claro.

## 6. Datos personales (Ley 21.719)

Una tool **nunca** entrega datos que identifiquen a una persona natural:
nombres, RUT, correo, teléfono, dirección, clientes personas, vendedores,
empleados, usuarios, texto libre (notas, comentarios, referencias) ni
secretos.

- La revisión rechaza columnas y dimensiones cuyo nombre sugiere un dato
  personal (`rut`, `email`, `correo`, `fono`, `telefono`, `direccion`,
  `vendedor`, `cliente`, `nombre`, `usuario`, `uid`, `nota`, `comentario`,
  `ref`, `token`, …).
- Ese filtro por nombre **no basta** (una columna puede llamarse `campo7`):
  por eso `personal: no` lo firma quien escribe y el checklist del PR lo marca
  una persona que revisó.
- Ante la duda, agrupe por algo que no sea una persona (categoría, marca,
  bodega, tramo, mes) o consulte a Systcom antes de escribir la tool.

## 7. Cómo se revisa: local y CI

**En su computador**:

```bash
./validar.sh
```

Descarga la imagen pública `ghcr.io/muchoexito/nexus-reglas` en la versión
indicada en `nexus.yml` (`validador:`) y revisa `tools/` sin red (`--network
none`). Muestra ✅ o ❌ por tool con el motivo.

**La CI** (`.github/workflows/validar.yml`) corre sola en cada push y en cada
PR, con la misma imagen:

1. Revisa el formato y las reglas de cada tool (listas blancas, datos
   personales, nombres reservados, límites) y, con `nexus-estructura.json`,
   que las tablas estén en uso y las columnas existan con el tipo correcto.
2. En un PR revisa además el flujo: el origen correcto (`develop` →
   `staging`, `staging` → `main`) y el checklist Ley 21.719 completo. En un
   push a `staging` o `main` revisa el PR que trajo el cambio; si no hubo PR,
   falla.
3. Deja el resultado en el PR como tabla ✅/❌ por tool, y en la pestaña
   **Actions** de GitHub.

La CI no se conecta a nada ni usa datos ni secretos (solo el permiso temporal
de GitHub para comentar el PR). Es un **aviso temprano**: la revisión que
decide es la que hace Nexus en cada Pull.

**`nexus-estructura.json` desactualizado.** Si la empresa agrega o cambia
tablas en Nexus (consola → «Cubos y tablas» → «Registrar recursos»), descargue
el ZIP de nuevo y reemplace solo este archivo.

## 8. Errores frecuentes

| Mensaje | Qué hacer |
|---|---|
| `el archivo debe llamarse <nombre>.yml` | El nombre del archivo y el campo `nombre` deben coincidir |
| `claves no reconocidas` | Quite la clave: el formato solo acepta las de 5.1 |
| `«columnas» es obligatoria en cubos` | Declare cada columna usada con su `clase` |
| `una dimensión debe declarar «personal: no»` | Revise que no identifique personas y declárelo |
| `el nombre sugiere un dato personal` | Use otra columna o dimensión; no se puede publicar |
| `las fechas se agrupan con granularidad` | Use `columna:month` (o `day`, `week`, `quarter`, `year`) |
| `con «fecha» se requiere parametros.periodo.max_dias` | Agregue `parametros: {periodo: {max_dias: 366}}` |
| `Falta el checklist Ley 21.719` / casillas sin marcar | Use la plantilla del PR y márquelo después de revisar |
| `Push directo a «staging»` | Los cambios a `staging` y `main` van por PR |

## 9. Límites

| Límite | Valor |
|---|---|
| Tools por repositorio | 100 |
| Tamaño de cada archivo | 20 KB |
| Métricas por tool | 6 |
| Dimensiones por tool | 12 |
| Condiciones en `filtro_fijo` | 6 (listas de hasta 50 valores) |
| Período máximo | 731 días |
| Top N | 50 |

Las reglas completas son públicas: https://github.com/muchoexito/nexus-reglas
