# Reglas de tools Nexus

Reglas públicas de **Systcom Nexus** para escribir tools de consulta, y la CI
que las aplica. Lo que hay aquí es todo lo que un desarrollador necesita para
trabajar en el repositorio de tools de un cliente; nada de esto da acceso a
Nexus ni a datos.

## Qué es una tool

Una consulta que Nexus ofrece a las personas de una empresa desde su asistente
de IA. Se escribe en YAML (un archivo por tool, en `tools/`) y Nexus la ejecuta
sobre los datos del cliente, **solo lectura** y **solo agregados**.

## Qué hay en este repositorio

| Carpeta | Contenido |
|---|---|
| `odoo_mcp/reglas/` | Las reglas: listas blancas de Odoo y de cubos, nombres reservados, flujo del repositorio |
| `odoo_mcp/declarativas/` | Formato de las tools y el validador que aplica las reglas |
| `plantilla/` | La CI para el repositorio de tools de un cliente (la misma que se descarga desde la consola de Nexus) y una tool de ejemplo |
| `Dockerfile`, `verificar.sh` | Cómo se construye y se revisa la imagen `ghcr.io/muchoexito/nexus-reglas` |

Este repositorio se actualiza automáticamente desde Nexus: los cambios no se
hacen aquí.

## Qué revisa

1. **Formato** de cada tool (versión 1 del formato de Nexus).
2. **Listas blancas**: solo modelos, campos, operadores, agregaciones y
   granularidades permitidos; límites de filas y de período.
3. **Datos personales (Ley 21.719)**: ninguna columna que identifique a
   personas naturales (RUT, nombres, correo, teléfono, dirección, vendedor,
   empleado). Las dimensiones se declaran `personal: no` y eso lo firma quien
   escribe la tool.
4. **Nombres reservados**: una tool no puede llamarse como una del producto.
5. **Flujo del repositorio** (en un PR): `develop` → `staging` → `main`, sin
   push directo a `staging` ni `main`, y el checklist Ley 21.719 marcado por
   una persona.

El resultado queda en el PR como una tabla ✅/❌ por tool.

## La CI es un aviso temprano, no la barrera

Nexus vuelve a aplicar estas mismas reglas cada vez que alguien carga las
tools desde la consola (Pull), y a producción solo llegan las tools que
pasaron por staging. Una tool que no cumple no se carga, haya o no CI.

## Uso

En el repositorio de tools, copie el contenido de `plantilla/` en la raíz
(o descárguelo desde la consola de Nexus). La CI corre sola en cada push y PR.
Para revisar en su computador:

```bash
docker run --rm --network none -v "$PWD:/repo:ro" ghcr.io/muchoexito/nexus-reglas:latest /repo
```

Etiquetas: `latest` (versión estable), `develop` (en pruebas). El repositorio
de tools elige la suya en `nexus.yml` (`validador:`).
