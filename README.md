# MERKAGRO Local · 1.3.0 1.2

## Novedades de la versión 1.2

- Panel compacto con total de todos los proveedores y detalle individual.
- Fecha de recepción por factura: verde de 0 a 25 días, amarillo de 26 a 30, rojo después de 30.
- Búsqueda por nombre o palabra clave al recibir facturas y registrar abonos.
- Pagos distribuidos explícitamente entre varias facturas, completos o parciales; las canceladas permanecen tachadas.
- Número de recibo obligatorio en pagos de efectivo y observaciones automáticas.
- Reporte de turno compacto: campos vacíos equivalen a cero.
- Compras de contado y gastos por mes, con categorías de servicios, nómina, arriendo, transporte, alimentación, mantenimiento y otros.

## Migración segura

La actualización conserva los saldos y crea una copia previa. Los abonos históricos con referencias ambiguas quedan por conciliar: el usuario selecciona a qué facturas corresponden sin registrar otro pago.

Compras y gastos se recuperan del Excel original archivado en el computador, sin descargar datos comerciales de GitHub. Las fechas escritas como texto se identifican; cuando solo se conoce el mes no se inventa un día. Las categorías iniciales se sugieren a partir del concepto y pueden corregirse.

Aplicación para Windows de facturas pendientes por pagar y reporte de turno. Funciona sin internet para registrar datos. Solo necesita conexión para buscar y descargar actualizaciones.

## Módulo Proveedores (1.3.0)

La nueva sección **Proveedores** permite crear y editar nombre/razón social, NIT/documento, persona de contacto, teléfono, correo, dirección y observaciones. Solo el nombre es obligatorio. Puede buscar por cualquiera de esos datos y abrir las facturas del proveedor desde la misma lista.

También puede editar al proveedor seleccionado desde **Facturas pendientes → Editar proveedor**. Se conserva el mismo identificador y su relación con facturas, abonos, conciliaciones y saldos. No se fusionan cuentas ni se modifican los datos originales de procedencia del Excel. La edición queda en la bitácora y se rechaza si otra ventana ya cambió el registro. Los nombres y documentos duplicados se detectan; los documentos pueden dejarse vacíos.

La migración añade campos vacíos a los proveedores existentes y crea un respaldo previo de la base. No borra ni reemplaza los datos comerciales. Las versiones 1.1 y 1.2 pueden recibir esta versión por el actualizador, al usar **Cerrar programa** después de descargarla.

## Descargar

[Descargar la última versión](https://github.com/ElMachoProgramador/merkagro-local/releases/latest/download/MerkagroLocal.exe).

El ejecutable público comienza sin información comercial. Los Excel, facturas y bases de datos de usuarios no se publican en este repositorio. En equipos que ya tienen MERKAGRO, se conserva `%LOCALAPPDATA%\MerkagroLocal`.

Quien tenga la versión 1.0 debe reemplazar una sola vez su ejecutable por la versión 1.1 o posterior. Después de eso, el programa consulta este repositorio al abrir y cada cuatro horas, descarga publicaciones verificadas y las instala al cerrar mediante el botón «Cerrar programa». Vuelve a abrirse al terminar. Cerrar solo la pestaña no cierra el servicio local.

## Funciones

- Facturas y abonos por proveedor, pesos colombianos sin decimales, fecha corregible.
- Saldos automáticos y consulta del historial.
- Conteo por denominaciones, solo cantidades editables.
- Recaudo = billetes de 100.000 y 50.000. Base = resto del efectivo.
- Base local SQLite y copias de seguridad.
- Actualizaciones HTTPS verificadas por firma Ed25519, tamaño y SHA-256.

## Publicar una actualización

1. Modificar el código y aumentar `VERSION` en `updater.py` (ejemplo: `1.2.0`).
2. Ejecutar las pruebas: `python -m unittest test_business.py test_updates.py test_suppliers.py`.
3. Construir en Windows: `python build_release.py` (requiere `pip install -r requirements-build.txt`). El resultado es `release-public/MerkagroLocal.exe`, sin datos comerciales.
4. En el equipo del propietario, firmar: `python preparar_actualizaciones.py --repo ElMachoProgramador/merkagro-local --exe release-public/MerkagroLocal.exe --version 1.2.0 --out release-public`.
5. Publicar un Release estable con etiqueta `v1.2.0` y adjuntar **ambos** archivos: `MerkagroLocal.exe` y `update.json`. No sustituir archivos dentro de versiones ya publicadas: usar un número nuevo.

Cambiar código en GitHub no actualiza directamente a los usuarios. Es necesaria una publicación estable con ejecutable y manifiesto firmado. Este paso evita distribuir cambios incompletos o sin verificar.

La clave privada de publicación está fuera del repositorio, en el equipo del propietario. No se incluye en el programa, GitHub, copias de usuarios ni artefactos públicos. Debe respaldarse privadamente para poder firmar versiones futuras. La clave pública está en `assets/update_channel.json`. No reemplazarla al construir versiones nuevas.

## Compilación automática

GitHub Actions prueba y construye el ejecutable al cambiar `main` o al ejecutar el flujo manualmente. El artefacto resultante es candidato a publicación; el propietario lo firma antes de publicar. No se almacenan credenciales de firma en GitHub.

## Datos y recuperación

El programa guarda los datos en `%LOCALAPPDATA%\MerkagroLocal`, fuera del ejecutable. Antes de actualizar crea una copia local de la base. Una actualización reemplaza únicamente el programa, no las facturas ni los conteos. Si falla el reemplazo, intenta restaurar el ejecutable anterior y registra el resultado en `actualizaciones/instalacion.log`.

Los equipos desconectados siguen funcionando; buscan actualizaciones cuando vuelva la conexión y se abra el programa o llegue la siguiente comprobación. El programa debe estar encendido para comprobar el canal.

Repositorio oficial: https://github.com/ElMachoProgramador/merkagro-local
Referencia del servicio de publicaciones: https://docs.github.com/en/rest/releases/releases
