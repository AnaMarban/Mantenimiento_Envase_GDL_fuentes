# CEMEX GDL · Mantenimiento Envase

Página con cuatro programas y menú arriba: **Programa de Mantenimiento**, **Reporte de Fallas Envase**, **Reportes Dynamix** y **Biblioteca de Equipos**.

## Publicarla en Netlify con datos compartidos
Para que lo que se carga o se aprueba lo vean todos, el sitio guarda los datos en Netlify (función `netlify/functions/datos.mjs` + Netlify Blobs). Eso solo funciona si el sitio se publica desde GitHub; arrastrar la carpeta a Netlify publica la página, pero sin guardar.

1. **GitHub:** crea un repositorio nuevo (privado) y sube todo el contenido de esta carpeta (arrastra los archivos y carpetas en “Add file → Upload files”).
2. **Netlify:** en el sitio *mantenimientocemex* → *Site configuration → Build & deploy → Link repository* → elige el repositorio. Netlify toma la configuración de `netlify.toml` (no hay que escribir comando de build).
3. **Clave de edición:** *Site configuration → Environment variables → Add a variable* → nombre `CLAVE_EDICION`, valor: la clave que quieras. Luego *Deploys → Trigger deploy*.
4. Abre el sitio, toca **Iniciar sesión** (arriba a la derecha) y escribe la clave.

Quien no inicia sesión ve Reporte de Fallas Envase, Reportes Dynamix y Biblioteca de Equipos en modo consulta, y **no ve Programa de Mantenimiento**: esa pestaña no viene en la página pública; el servidor la entrega solo con la clave (`netlify/privado/programa.mjs`, que genera `construir.py`), y sus datos (`/api/datos?k=programa`) tampoco se entregan sin clave. Con sesión iniciada aparece Programa de Mantenimiento, se carga Ventolink y Dynamix, se ordena y aprueba el programa y se capturan avisos; al guardar, lo ven todos.

Para revisar en tu computadora sin internet de por medio, abre **`vista_previa.html`** (lo genera `construir.py`, trae las cuatro pestañas y no se sube a GitHub ni a Netlify). `sitio/index.html` abierto con doble clic muestra solo lo público, porque Programa de Mantenimiento lo entrega el servidor.

Liga para otras páginas (por ejemplo el tablero de mantenimiento predictivo): `https://mantenimientocemex.netlify.app/#fallas`.

## Cómo se modifica
1. Cambia lo que necesites en `base/` o en `programas/`.
2. Ejecuta `python construir.py` → genera `sitio/index.html`.
3. Sube los cambios a GitHub; Netlify publica solo. Los datos cargados no se pierden al publicar una versión nueva.

## Estructura
```
sitio/index.html             página completa (se genera)
sitio/despiece/              imágenes de los despieces (se copian al construir)
construir.py                 junta todo en sitio/index.html
netlify.toml, package.json   configuración de Netlify
netlify/functions/datos.mjs  guarda y entrega los datos (/api/datos)
netlify/privado/programa.mjs pestaña Programa de Mantenimiento, solo con clave (se genera)
base/
  encabezado.html            logo, "Planta Guadalajara", menú e inicio de sesión
  estilos.css                estilos de esa barra
  arranque.js                carga el programa elegido y lee/guarda los datos del sitio
  logo-cemex.png
programas/
  programa/src/app.html      Programa de Mantenimiento
  programa/datos/seed.json   data = programa de la semana · cat = equipos SAP (IH08 Envase)
  fallas/src/*               Reporte de Fallas Envase y lectores de Ventolink
                             (lector-csv.js: EWU, VCK, ReportProduction.xlsx, .alr y .zip; también PDF y .prnx)
  fallas/datos/datos.json    historial de alarmas, producción y peso por boquilla
  dynamix/dynamix.html       Reportes Dynamix
  dynamix/datos/semanas.json semanas cargadas del bot
  despiece/app.html          Biblioteca de Equipos
  despiece/datos/despiece.json  máquinas, grupos, dibujos, refacciones y ubicación de cada número de posición
  despiece/img/              imágenes de los despieces (.webp)
herramientas/biblioteca/     scripts con que se generaron los datos de la biblioteca
```
Los archivos de `datos/` son el punto de partida. Una vez que se guarda algo en el sitio, manda lo guardado en Netlify.

## Dónde cambiar cosas comunes
- **Colores y tipografía:** bloque `:root{...}` al inicio del `app.html` de cada programa.
- **Textos y pestañas:** busca el texto en el `app.html` del programa.
- **Menú:** `base/encabezado.html` (enlaces con `data-m`), la lista `KEYS` en `base/arranque.js` y `PROGRAMAS` en `netlify/functions/datos.mjs`.
- **Logo:** reemplaza `base/logo-cemex.png`.
- **Archivos de Ventomatic (carpeta EWU / VCK):** se cargan con *Cargar archivos* sueltos o en el .zip. Se pueden volver a subir sin que se cuente doble: los renglones repetidos (los archivos por hora vienen dentro del diario) se quitan y cada turno guarda qué horas ya se leyeron. Las alarmas 43, 44 y 59 de cada boquilla salen del EWU (varios ciclos seguidos con la misma alarma son una sola falla, sin duración); en las horas con EWU se ignoran esas mismas alarmas del PDF. El PDF Historical Log Report se puede seguir subiendo para las alarmas de línea, Ventocheck y su duración. Columnas de cada archivo: encabezado de `lector-csv.js`. Textos de alarma por código: `VM_TXT`.
- **Revisión de posiciones en los dibujos (herramientas/biblioteca):** `verificar.py` revisa cada recuadro de posición y quita los que no corresponden al número (Tesseract no lo lee ahí y no coincide con los glifos del fabricante); `faltantes.py` busca las posiciones que faltan usando como plantilla los números ya encontrados en el mismo dibujo y confirma con Tesseract (`--validar` mide el acierto con posiciones conocidas). Los resultados se revisaron a ojo antes de guardarlos en `despiece.json`.
- **Datos SAP de cada equipo:** el catálogo (`programas/programa/datos/seed.json`, campo `cat`) trae por equipo: número, campo clasificador, denominación, ubicación técnica, denominación de la ubicación, puesto de trabajo, equipo superior, centro de coste, centro planificador, centro de emplazamiento y Nº de identificación técnica. Los cuatro últimos se toman de la exportación original de SAP con `python herramientas/sap/datos_sap.py <exportación.xlsx>` (no cambia el número de equipo ni los nombres ya corregidos). Se ven en los Tickets SAP, en su Excel y en *Datos SAP del equipo* de la Biblioteca.
- **Envío automático (Reporte de Fallas Envase → Actualizaciones):** con sesión iniciada, en Chrome o Edge, se conecta la carpeta donde Ventomatic deja sus archivos (por ejemplo la carpeta compartida por red de la computadora de la máquina). La página revisa la carpeta cada 5 a 60 minutos, lee solo los archivos nuevos o modificados, junta con lo que ya está publicado y guarda. La carpeta, el intervalo y la bitácora se guardan en ese navegador (IndexedDB `eco-envio`); al volver a abrir la página sigue sola, o pide un clic en *Reanudar* si el navegador retiró el permiso. Todos los envíos de un día quedan en un solo renglón de Actualizaciones. No instala nada en la computadora.
- **Archivos .alr:** solo traen la última vez que se activó cada alarma y su contador acumulado. El código sale del nombre (`ulAlarmFlagsW.B` → 32·W + B + 1); 1.10 = 43 se comprobó contra el EWU, las demás siguen la misma regla. Vienen en hora UTC y se pasan a hora de Guadalajara (`VM_UTC`).
- **Clasificación de fallas por área y recomendaciones:** `AREAS`, `areaDef` y `RECS` en `programas/fallas/src/app.html`.
- **Prioridades y máximo de 10 actividades:** `prioSap` y `cap` en `programas/programa/src/app.html`.

## Biblioteca de Equipos
- Datos tomados de `SAP_Envase_GDL_actualizado.xlsx` (hoja Refacciones) y de los Excel del fabricante. Estados de código: `0` con código, `1` pendiente (*pend*), `2` sin código.
- **Actualizar con Excel de SAP** (con sesión iniciada): lee cualquier Excel que tenga en un mismo renglón el código de material (1000xxxxxx) y el código de proveedor; solo llena las refacciones pendientes o sin código y lo guarda en el sitio (`/api/datos?k=despiece`).
- En **Tickets SAP**, *Ver en el despiece* abre `#despiece?eq=<equipo>` en otra pestaña con el equipo marcado.
- `herramientas/biblioteca/` (Python + Tesseract) solo se usa si cambian los Excel del fabricante.
