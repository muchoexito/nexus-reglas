# Tools de Systcom Nexus — __CLIENTE__

Consultas (tools) que Systcom Nexus ofrece a las personas de __CLIENTE__,
escritas en YAML. Las reglas y el formato son públicos: https://github.com/muchoexito/nexus-reglas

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

## Cómo revisar

- **En local**: `./validar.sh` (misma revisión que la CI).
- **CI**: GitHub la corre sola en cada push y PR, y deja el resultado
  (✅/❌ por tool) en el PR.

La revisión usa el validador público de Nexus (solo reglas): nunca se conecta
a nada ni usa datos. Es un aviso temprano: Nexus vuelve a aplicar las mismas
reglas en cada Pull, y una tool que no cumple no se carga.
