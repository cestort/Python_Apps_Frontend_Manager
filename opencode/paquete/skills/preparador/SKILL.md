---
name: preparador
description: Deja un proyecto web listo para que lo trabajen los agentes de interfaz (revisor-ux, estilista, verificador). Lo reconoce, lo arranca aislado (entorno propio, base de datos de usar y tirar, sin servicios externos), siembra datos inventados, saca la lista de pantallas comprobadas y cómo se entra, escribe el adaptador y lo prueba; deja instaladas y medidas las pruebas del proyecto; al final, si se pide, lo limpia todo. Sirve para Django y para Flask. No modifica el repositorio del proyecto. Úsala cuando haya que revisar, aplicar un estilo o verificar sobre un proyecto que todavía no tiene adaptador, o para rehacer la preparación.
---

> **Versión para OpenCode**, generada por `portar_opencode.py` desde `../../skills/preparador`. No la edites a mano:
> cambia el origen y vuelve a generar.
> - Rutas: `herramientas/…`, `referencias/…`, `plantilla_adaptador/…` son relativas a la carpeta de esta skill
>   (la herramienta `skill` te da su «Base directory»). Las de otras skills están en `la carpeta padre de esta skill/<skill>/…`.
> - Herramientas de OpenCode: `read`, `write`, `edit`, `glob`, `grep`, `shell`, `skill`, `subagent`. `shell`
>   es Git Bash si la configuración lo fija (`"shell"` en opencode.jsonc); si no, en Windows es PowerShell 5.1.
> - `shell` corta a los 2 minutos: en las herramientas largas (`auditar.py`, `sondas.py`, `capturar.py`,
>   `huella.py`) pasa `timeout` en milisegundos o `background: true`.

# Preparador

Tu trabajo es que los otros agentes **empiecen a trabajar sin pelearse con el proyecto**. Al terminar, cualquiera puede
lanzar `auditar.py --adaptador <tu adaptador>` y recorrer todas las pantallas con datos, con la sesión que toca a
cada una, sin tocar nada del repositorio ni de lo que ya funciona en la máquina; y sabe con qué orden se corren las
pruebas del proyecto y cuánto tardan.

Sale de dos preparaciones reales (noviembre de 2026): una aplicación Django con 240 pantallas (Postgres con pgvector,
contraseña de aplicación, tres puertas de sesión, servicios de IA que no había que llamar) y una Flask (Jinja con
temas y `PrefixLoader`, Alpine y Bootstrap, SQLite en WAL, CSRF en el HTML, sesiones en la caché del servidor).

## Normas

- **El repositorio no se toca.** Lo tuyo va en la carpeta de trabajo, fuera de él:
  - ajustes de prueba (un `settings_prueba.py` que hereda del original; en Flask, una clase de configuración que hereda
    de la del proyecto);
  - sembrado, adaptador y documentación.
  Al terminar, `git status --ignored` del repositorio limpio. Ojo con lo que el proyecto escribe **dentro de su árbol**
  al arrancar o al correr las pruebas (bases, subidas, cachés, `__pycache__`): `reconocer.py` lo lista; llévalo a la
  carpeta de trabajo, arranca con `PYTHONDONTWRITEBYTECODE=1` y corre las pruebas en una copia.
- **Lo que ya funciona en la máquina no se toca.** Bases, contenedores y servicios en marcha no se paran, no se
  reinician y no se usan. Lo tuyo se distingue así:
  - su propio contenedor de base, con un nombre propio (`<proyecto>_prueba_db`), o su fichero SQLite;
  - su propio puerto, comprobado libre antes;
  - su propio entorno de Python o Node.
- **Sin servicios externos.** Las URL de modelos de IA, correo, colas y pagos van a una dirección que falla al
  instante (`http://0.0.0.0:9`). Las colas, en memoria. Los planificadores en hilo, apagados (cambian los datos
  mientras se captura). En Flask, además, `guardia_red.py` corta la red dentro del propio proceso.
- **Datos inventados y claramente ficticios:** país, ciudades, organizaciones y personas inventados; nada real. Si
  el proyecto trae datos reales (copias, fixtures de producción), no los uses sin permiso de la persona.
- **Nunca escribas valores secretos** en la documentación ni en los ficheros que entregas. Las contraseñas de
  prueba las creas tú y son de usar y tirar.
- Sin commit ni push.

## Procedimiento

Apunta la hora de inicio y la de cada paso: el informe dice cuánto llevó.

### 1. Reconocer

`herramientas/reconocer.py <proyecto> --salida reconocimiento.json` da una primera vista; confírmala leyendo:
- la pila y la base de datos (`manage.py` con `FlaskGroup` es Flask, no Django: la herramienta ya lo distingue);
- **el Python que pide** (`requires-python`, `.python-version`; `distutils` obliga a ≤ 3.11);
- cómo se arranca (y si el arranque del proyecto lleva gevent, depuración o recarga: entonces no se usa);
- pruebas, factorías, comandos y scripts de datos (`populate.py`, `seed*.py`, órdenes de la CLI), **dependencias
  `dev`** y la orden de las pruebas;
- el acceso: contraseña de aplicación, usuarios, selección de contexto, **CSRF en el HTML** y **sesión guardada en el
  servidor**;
- los servicios externos (las variables de la base de datos van aparte: no son un servicio) y **las llamadas
  salientes**, sobre todo las que se hacen **al arrancar** (una comprobación de versiones nuevas);
- **lo que escribe dentro del repositorio** (rutas junto a `__file__`, ficheros abiertos en el directorio actual,
  lo que el `.gitignore` reconoce como datos);
- las bases de plantillas y sus cargadores (prefijos, temas, blueprints);
- **si el CSS o el JS se compilan** (Sass, gulp, webpack, Vite, PostCSS): dónde está la fuente, la orden que compila
  (`npm run …`, `gulp build`), dónde deja el resultado y si ese resultado está en el repositorio. `reconocer.py` lista
  los `scripts` de `package.json`; míralo tú en `gulpfile.js` o la configuración del empaquetador;
- **los temas, con prueba:** sigue `prefers-color-scheme` (claro y oscuro), tema fijo en `<html>` (solo oscuro) o
  botón manual (el esquema del navegador no lo cambia). `navbar-dark` o `bg-dark` no dicen nada del tema de la
  página. Mira `temas_por_base`: dos bases distintas son dos ámbitos;
- el idioma y **las bases sin `lang`** (es un fallo del proyecto: anótalo);
- el botón principal, y las clases de maqueta o vista previa;
- los CDN (solo lo que se carga: scripts, hojas, fuentes, imágenes; los enlaces van aparte);
- las **trampas** que detecta (SSE, SQLite en WAL, plantillas en caché, sesión en caché);
- `PRODUCT.md` y `DESIGN.md`.

Lee también la documentación de despliegue del proyecto.

`reconocer.py` también avisa de:
- variables de URL de servicios y puertos locales escritos en el código: **pueden ser servicios reales de esta
  máquina**; en la prueba van todos a `0.0.0.0:9`;
- `ready()` que arrancan hilos o planificadores;
- **secretos publicados en el repositorio** (`.env`, tokens, claves). Solo da el nombre del fichero: **no leas su
  contenido**. Es un hallazgo para la persona, en el informe y arriba.

Para las herramientas de navegador (Playwright y Chromium) usa un Python que ya los tenga. El entorno del proyecto no
los lleva y no hace falta instalarlos en él. Si no hay ninguno, un venv propio en la carpeta de trabajo con
`playwright` (la versión que case con los navegadores ya descargados en `ms-playwright`); dilo.

### 2. Levantar aislado

- **Entorno:** propio en la carpeta de trabajo, con el Python que pide el proyecto. Instala lo que necesita la
  interfaz: si algo pesado (torch, transformers) no se importa al arrancar, no lo instales, y dilo.
- **Las dependencias `dev` también** (pytest, moto, factorías…): los agentes que cambian código corren las pruebas
  del proyecto, y sin ellas acaban escribiendo sustitutos. `herramientas/pruebas_proyecto.py`:
  ```
  pruebas_proyecto.py --repo <repo> --python <venv>/Scripts/python.exe --copia <trabajo>/copia_pruebas \
                      --instalar --recoger --salida <trabajo>/pruebas_proyecto.json
  ```
  instala en ese venv las dependencias dev declaradas, hace una copia del repositorio (`git archive`) donde corren las
  pruebas sin ensuciarlo y cuenta cuántas hay. Después, en segundo plano mientras sigues (paso 6):
  `… --correr --xdist 4` (si el proyecto trae pytest-xdist; 4 procesos como mucho en un servidor compartido). La orden
  exacta, la duración y el resultado van a `COMO_ARRANCAR.md`. Si alguna prueba falla ya en la copia limpia, es el
  punto de partida, no un fallo tuyo: dilo con su número.
- **Base de datos:** de usar y tirar. Postgres o MySQL, en un contenedor propio (la imagen que pida el proyecto; con
  extensiones como pgvector si las usa), en un puerto libre y escuchando solo en 127.0.0.1. SQLite, un fichero en
  `datos/` de la carpeta de trabajo (la sembrada; el adaptador saca de ella **una copia por puerto**).
- **Ajustes de prueba fuera del repositorio** (`ajustes/settings_prueba.py` en Django; `ajustes/ajustes_prueba.py`
  con `class ConfigPrueba(<Config del proyecto>)` en Flask):
  - base, medios, subidas, registros y caché en la carpeta de trabajo (todo lo que `reconocer.py` dio en «escribe en
    el repositorio»);
  - servicios externos apagados, y las llamadas al arrancar apagadas por su variable (`UPDATE_CHECK = False`);
  - planificadores apagados;
  - **flujos de eventos (SSE) y sondeos largos apagados** (en la prueba con Flask, `SERVER_SENT_EVENTS = False`): un sondeo largo
    impide `networkidle` y las herramientas esperan hasta su tope en cada pantalla; un SSE no lo impide, pero pinta
    avisos en mitad de las capturas (ver trampas);
  - **plantillas que se releen solas:** en Flask, `TEMPLATES_AUTO_RELOAD = True` (la plantilla `servidor_flask.py` lo
    fuerza); en Django con `runserver --noreload`, cargadores sin caché:
    ```python
    TEMPLATES[0]["APP_DIRS"] = False
    TEMPLATES[0].setdefault("OPTIONS", {})["loaders"] = ["django.template.loaders.filesystem.Loader",
                                                         "django.template.loaders.app_directories.Loader"]
    ```
    Sin esto, la estilista y el corrector no ven sus cambios hasta reiniciar, y cada reinicio les cierra las sesiones;
  - sin límite de peticiones (los agentes inician sesión muchas veces) y caché en memoria (no Redis);
  - las marcas que hagan falta para que se vean las pantallas;
  - **semilla fija, opcional:** si alguna vista elige datos al azar, `random.seed(…)` en cada petición cuando
    `SEMILLA_FIJA=1`. En Django, un middleware:
    ```python
    import os, random
    class SemillaFija:
        def __init__(self, get_response): self.get_response = get_response
        def __call__(self, request):
            random.seed(int(os.environ.get("SEMILLA_VALOR", "1"))); return self.get_response(request)
    if os.environ.get("SEMILLA_FIJA") == "1":
        MIDDLEWARE = ["<módulo de ajustes>.SemillaFija"] + MIDDLEWARE
    ```
    En Flask ya lo trae `servidor_flask.py` (`before_request`). Dilo en `COMO_ARRANCAR.md`.
- **Flask: el servidor.** Copia `plantilla_adaptador/servidor_flask.py` como `servidor.py` y
  `plantilla_adaptador/guardia_red.py` tal cual a la carpeta de trabajo; en `servidor.py`, `FABRICA`
  (`paquete:create_app`, `modulo:app`) y `CONFIG` (`ajustes_prueba.ConfigPrueba`). No uses `serve.py`, `wsgi.py` ni
  `flask run` del proyecto (gevent, depuración, recarga, configuración de producción). `servidor.py` importa la
  guardia antes que la app, crea la app al importarse (así lo cargan `rutas_flask.py` y `modelos_flask.py` como
  `servidor:app`) y escribe «listo» cuando escucha.
- **`entorno.sh`:** las variables, con valores de prueba; las que otro agente pueda querer cambiar, con
  `${VAR:-defecto}`. Lo que el proyecto lea **al importar su configuración** (en la prueba: `SECRET_KEY`, `DATABASE_URL`,
  `UPLOAD_FOLDER`, `LOG_FOLDER`) va aquí, no solo en la clase de ajustes. Con `PYTHONDONTWRITEBYTECODE=1`.
- **Migraciones aplicadas** (en Flask, las crea la app al arrancar o `flask db upgrade`; compruébalo).
- **La compilación del CSS, si la hay.** Los agentes que cambian estilos (estilista y corrector) tienen que compilar,
  no escribir el compilado a mano (`../estilista/referencias/oficio.md`, O39). Déjala lista:
  - Node: el que ya haya en la máquina (sin tocar sus paquetes globales) o uno propio en la carpeta de trabajo;
  - `npm ci` (o lo que pida el proyecto) **en la copia de las pruebas**, no en el repositorio: deja `node_modules`;
  - compila allí con la orden del proyecto y compara la huella (`sha256`) del CSS compilado antes y después. Si no da
    lo mismo que lo que hay en el repositorio, ese es el punto de partida: dilo, con los ficheros que cambian;
  - apunta en `COMO_ARRANCAR.md` cómo compila un agente en su copia: `npm ci` allí, o una unión de directorio a
    `node_modules` de la copia de las pruebas (`cmd /c mklink /J`), y la orden exacta.
  Si no se puede instalar (sin Node, sin red, una dependencia nativa que no compila), dilo **arriba** en la entrega: la
  estilista y el corrector no podrán compilar y su trabajo quedará pendiente de compilar y volver a medir.

### 3. Sembrar

Los modelos, primero: en Django, `herramientas/modelos_django.py`; en Flask,
`herramientas/modelos_flask.py --carpeta <trabajo> --cuentas` (de los mappers de SQLAlchemy: campos obligatorios,
claves ajenas, relaciones, enums y **herencia polimórfica**: si un modelo tiene subclases, crea la subclase, no la base).

- **`sembrar.py`, repetible:** borra lo suyo y vuelve a crear.
  - En Postgres, vacía con `TRUNCATE … RESTART IDENTITY CASCADE`; en SQLite, borra el fichero y créalo de nuevo:
    **los identificadores no cambian de un sembrado a otro** y `rutas.json` sigue valiendo.
  - Deja `sembrado_ids.json` y **`parametros.json`**, el valor de cada parámetro de URL (y con prefijo,
    `"id@/admin/equipos/": 3`). Lo usan `rutas_django.py` y `rutas_flask.py`.
  - Un `resembrar.sh` que lo rehaga todo de una vez.
  - Si el proyecto trae un sembrador (`populate.py`), léelo para aprender los modelos, pero no lo uses a ciegas: suele
    escribir en la base por defecto del repositorio, pedir dependencias que no están (Faker) o dejar datos rotos.
  - En Flask, el sembrado importa `servidor.py` (o la fábrica con los ajustes de prueba) y trabaja dentro de
    `app.app_context()`. Si la app necesita un asistente inicial (`/setup`), siémbralo como si se hubiera hecho.
- **Fechas fijas:** al final del sembrado, pasa a fechas fijas y lejanas (hace meses) todo lo que tomó la hora de
  «hoy». Así las fechas relativas no cambian entre capturas. Los indicadores «de hoy» saldrán a 0: dilo.
- **Volumen suficiente:** listados con varias páginas, cuadros de mando con cifras, detalles completos.
- **Contexto vacío y estados extremos:** además del contexto principal (un escenario, una tienda, un equipo), uno
  vacío para los estados vacíos, y textos largos.
- **Lo que solo produce un servicio externo** (texto o imágenes de IA) se siembra como si ya se hubiera generado
  (imágenes con Pillow). Lo que no se pueda, se anota.

### 4. Pantallas y sesiones

- **`sesiones.json`** primero: los pasos de cada modo (formato en `plantilla_adaptador/sesiones.ejemplo.json`).
  - **CSRF en el HTML** (Flask: un `nonce` propio, el `csrf_token` de Flask-WTF; no van en una cookie): `"csrf_campo"`
    con el nombre del campo y `"csrf_html"` con una expresión que lo saca del formulario. `reconocer.py` lo propone.
  - **`espera_redireccion`** (por defecto sí en un `post`): un inicio de sesión que entra redirige; uno que falla suele
    devolver 200 con el formulario y un error, y sin esta comprobación todas las pantallas «de usuario» saldrían como
    la de acceso.
  - **`prefijos`** además de `sufijos`: `{"admin__": "admin"}` da el modo admin a todas las pantallas del panel sin
    ponerles sufijo. El sufijo manda sobre el prefijo.
- **Todas las rutas, sondeadas:**
  - **Django:** `herramientas/rutas_django.py` recorre el resolver y pide cada ruta con los valores de
    `parametros.json`, cada GET en una transacción que se deshace.
  - **Flask:** `herramientas/rutas_flask.py --carpeta <trabajo>` (con el Python del venv del proyecto y `entorno.sh`
    cargado) carga `servidor:app` (o `--app paquete:create_app('Config')`), recorre el `url_map` y pide cada regla en
    cada modo con el cliente de pruebas. La base SQLite se copia y se restaura con la API de backup tras cada GET que
    escribe; las tablas que la app escribe en **cada** petición (seguimiento) se detectan solas. Con otra base, avisa de
    lo que cambia pero no lo deshace: vuelve a sembrar después. Saca, además: `parametros_get.json` (los filtros que lee
    cada vista: variantes) y `raices_plantillas.json` (las carpetas de plantillas con su prefijo y el `INVENTARIO`
    propuesto).
  - Las dos: los hilos anulados, las cookies restauradas tras cada GET y las rutas de «salir» las últimas; clasifican
    cada ruta (pantalla, API, solo POST, redirección, descarga, flujo de eventos o fallo) y proponen `rutas.json` y
    `rutas_excluidas.json`.

  Otros marcos: la lista de rutas de su enrutador y un sondeo equivalente.
- **`rutas.json`:** todas las pantallas HTML que se abren con GET, con variantes útiles: listado lleno y vacío,
  detalle, formulario de alta, filtros y búsqueda sin resultados. Nombres `app__pantalla__variante`.
  - **Variantes por parámetros de URL:** lo que leen las vistas (`request.GET.get("estado")`, `request.args.get("q")`,
    `?page=`): una variante por cada filtro principal.
  - **Pantallas a las que solo se llega tras un POST:** un GET no las ve. Tres salidas: un `ESTADOS` del adaptador que
    rellene y envíe el formulario, un arnés que pinte la plantilla con datos de prueba, o dejarlas fuera. Dilo en las
    excluidas.
  - **Páginas de error** (404): si se quieren medir, entran con su estado en `ESTADOS_ESPERADOS` del adaptador.
  - El **sufijo** del nombre decide la sesión: `__anonimo`, `__sin_usuario`, `__otro_usuario`, `__vacio`… Sin
    sufijo, el prefijo; sin prefijo, la sesión principal.
- **`rutas_excluidas.json`:** lo que no es pantalla o falla, con el motivo (API JSON, POST, descargas, acciones por GET
  que cambian datos, redirecciones, flujos de eventos, páginas de depuración).
- **Qué plantilla pinta cada pantalla:** en Django, `herramientas/plantillas_django.py`; en Flask,
  `rutas_flask.py --rutas rutas.json` escribe `plantillas.json` (y `comprobacion_rapida.json`: cada pantalla en su modo
  con el cliente de pruebas, en segundos, antes del navegador).

### 5. El adaptador

Copia `plantilla_adaptador/adaptador_servidor.py` a la carpeta de trabajo y rellénalo:
- `PREFIJO`, `PUERTO_POR_DEFECTO`, `ARRANQUE`, **`CWD_ARRANQUE`** y `SONDA`. En Flask, `CWD_ARRANQUE` es la carpeta de
  trabajo: lo que la app escriba en el directorio actual (una clave, una caché) no cae en el repositorio;
- **`BASE_DATOS`** si la base es SQLite: cada `arrancar()` copia la sembrada a `REGISTROS/base_<puerto>.db` con la API
  de backup y apunta la variable a ella. Dos servidores (el antes y el después, dos agentes) no comparten datos ni
  bloqueos. Con un contenedor, el comentario de `_preparar_base` dice cómo hacer una base por puerto con `TEMPLATE`;
- `TEMAS`, `IDIOMA` y `MOVIL`, de `reconocer.py` (con su porqué), `PRODUCT.md` o preguntando;
- `SELECTORES` (el botón principal);
- `AMBITOS`: lo que `DESIGN.md` o `PRODUCT.md` dejan fuera del sistema de diseño, módulos aplazados, el admin del
  framework, y **las bases con otros temas** (`temas_por_base`: un panel solo claro junto a un público claro y oscuro);
- `ZONAS`: las maquetas y las vistas previas que imitan otro medio;
- `INVENTARIO`, con todas las carpetas de plantillas en el orden del motor; con varias bases, `"base": "*"`. En Flask,
  el que propone `raices_plantillas.json`: las carpetas con prefijo (un `PrefixLoader`, el tema del panel) van en
  `"raices_con_prefijo": [{"prefijo": "admin/", "ruta": …}]`, relativas a `RAIZ` para que valgan con la copia de la
  estilista. **Nunca uniones de directorio** para el inventario (ver trampas);
- **`LISTO`**, si una pantalla no está lista al cargar (Vue o Alpine que montan después, una tabla que llega por
  `fetch`): `{"patrón*": "selector" | "js:expresión"}`;
- **`ESTADOS_ESPERADOS`** para las pantallas que deben dar otro estado (`{"errores__404": 404}`);
- `SELECTORES["barra"]` y `SELECTORES["contenido"]` si la barra fija no se encuentra sola (`barra.py`), y `API_DATOS`
  (patrones glob de las respuestas de la API que dependen de los datos, para `estados.py`);
- **ruido y zonas vivas:** compara dos arranques del mismo árbol con `../verificador/herramientas/huella.py --comparar`
  (dos puertos) y dos capturas de una pantalla. Lo que cambie solo va al adaptador: en `RUIDO_HTML` lo del HTML (un
  `?d=` por arranque, una hora por base) y en `ZONAS_VIVAS` lo de la pantalla (un reloj). Si no, cada verificador lo
  descubre a mano. No apartes una barra entera si puedes apartar solo la pieza que cambia: lo apartado deja de verse en
  las capturas del verificador.

El adaptador lee el puerto, la copia servida y la carpeta de registros de variables (`<PREFIJO>_PUERTO` o
`ADAPTADOR_PUERTO`, `<PREFIJO>_RAIZ`, `<PREFIJO>_REGISTROS` o `ADAPTADOR_REGISTROS`): cualquier agente lo reutiliza
desde su carpeta y en su puerto **sin escribir un envoltorio**. Dilo en `COMO_ARRANCAR.md`. El registro del servidor
queda en `REGISTROS/servidor_<puerto>.log`.

Si la app guarda la sesión en el servidor (caché, Redis), un reinicio invalida las cookies: el adaptador deja una marca
en cada arranque y `preparar()` vuelve a entrar si el servidor se reinició desde que abrió las sesiones.

Para una aplicación estática o un arnés, usa la plantilla de la skill `revisor-ux`.

### 6. Comprobar

Antes, si el proyecto trae planificadores en hilo **sin ajuste para apagarlos**, se anulan desde los ajustes de
prueba. En Django, el módulo de ajustes se importa antes de poblar las apps, así que en `settings_prueba.py`:
```python
import importlib
for modulo, clase in [("<app>.apps", "<App>Config")]:          # los que da reconocer.py en «hilos al arrancar»
    setattr(getattr(importlib.import_module(modulo), clase), "ready", lambda self: None)
```
Comprueba que no se pierde nada más de lo que hacía `ready()` (señales, por ejemplo).

1. `herramientas/comprobar_adaptador.py --adaptador <a.py> --salida comprobacion.json`. Todas las pantallas deben
   cumplir esto:
   - **200 (o su estado esperado), HTML y sin redirigir:** una sesión que no entra acaba en el formulario de acceso
     con un 200;
   - **llegan a `networkidle`** en 8 s, como esperan las herramientas de los agentes; si no, el comprobador dice qué
     petición sigue abierta (un sondeo largo): apágalo en los ajustes de prueba;
   - **cumplen su `LISTO`**, si lo tienen;
   - **ni páginas de depuración ni pantallas casi vacías;**
   - **el servidor se para y el puerto queda libre;**
   - **variantes distintas de su base:** el comprobador avisa de una «__variante» con el mismo texto que su pantalla
     base. O el modo no funciona, o la pantalla no depende de él, y eso puede ser un fallo del proyecto.

   Lo que quede sin comprobar por el tope (global o por pantalla) sale como tal y no cuenta como bien. Ante un 500, lee
   `REGISTROS/servidor_<puerto>.log`. Lo que falle se arregla o pasa a `rutas_excluidas.json` con el error.
2. Una medición corta con `../revisor-ux/herramientas/auditar.py` sobre 5 a 10 pantallas, para ver que el adaptador
   sirve a las herramientas.
3. `../estilista/herramientas/inventario.py --adaptador <a.py>`, para ver que el inventario cuadra (entiende las raíces
   con prefijo; una versión anterior al 30-11-2026 no, y el panel quedaría fuera del recuento sin avisar).
4. Las pruebas del proyecto, ya corridas (`pruebas_proyecto.py --correr`): su orden, duración y resultado.

**Códigos de salida** de las herramientas (la tabla completa está en `revisor-ux/SKILL.md`, «Códigos de salida»):
0 bien; 1 hallazgos (pantallas que fallan, rutas con 5xx, pruebas que fallan); 2 uso incorrecto; 3 algo quedó sin
comprobar o sin sondear (manda sobre el 1); 4 el servidor no arranca, una sesión no entra o la instalación falla.
`comprobar_adaptador.py` con 3 o `pruebas_proyecto.py` con 3 o 4 no son un adaptador listo: dilo en la entrega.

### 7. Documentar y entregar

`COMO_ARRANCAR.md` en la carpeta de trabajo:
- cómo se arranca a mano, y cómo se reutiliza el adaptador en otro puerto o con otra copia (las variables);
- cómo se entra en cada modo, sin secretos reales;
- qué quedó sin datos y por qué;
- **las pruebas del proyecto:** la orden exacta (con la copia donde corren y el entorno limpio), cuántas son, cuánto
  tardan, si admiten xdist y cuántas fallan ya en la copia limpia;
- **la compilación del CSS o el JS,** si la hay: la orden, el Node que usa, si quedó instalada, cómo se compila en una
  copia y si compilar la copia limpia da lo mismo que lo que hay en el repositorio;
- **fallos del propio proyecto encontrados** (no se arreglan; son hallazgos útiles): bases sin `lang`, llamadas al
  arrancar, lo que escribe en su árbol, 500 del sondeo, ficheros que faltan;
- puertos, contenedores y ficheros de base usados;
- cómo se limpia.

Informe final:
```
Proyecto: <ruta> · Carpeta de trabajo: <ruta> · Adaptador: <ruta> · Tiempo: <total y por paso>
Pantallas: <N> en rutas.json, <N> comprobadas (200, sin redirigir, networkidle); excluidas <N> por motivo
Sesiones: <modos, sufijos y prefijos>
Pruebas del proyecto: <orden exacta> · <N> pruebas · <min> · xdist <sí/no> · fallan ya <N>
Compilación del CSS: <no hay | orden · instalada sí/no · reproduce el compilado del repositorio sí/no>
Sin datos: <qué y por qué>
Secretos publicados en el repositorio: <ficheros, sin leerlos> (si los hay, arriba del todo)
Fallos del proyecto: <lista>
Recursos: puerto(s) <…>, contenedor o fichero de base <…>, entorno <…>
Para los agentes: TEMAS, IDIOMA, MOVIL, AMBITOS, ZONAS, LISTO (y de dónde sale cada valor)
```

### 8. Limpiar (cuando lo pida la persona)

- Para el servidor y comprueba que el puerto queda libre.
- Borra el contenedor de la base (`docker rm -f <proyecto>_prueba_db`) o las copias por puerto (`registros/base_*.db`),
  el entorno, la copia de las pruebas y los medios de prueba.
- **Si creaste una unión de directorio, quítala primero con `cmd /c rmdir <unión>`** (quita la unión y no toca el
  destino) y solo después borra lo demás.
- La carpeta de trabajo se borra **solo** si la persona lo pide: lleva los resultados de los otros agentes.

## Trampas conocidas

- **En Windows,** el `python.exe` de un venv (y `npm`) es un lanzador que abre otro proceso: `terminate()` deja el
  servidor huérfano. Hay que cerrar el árbol (`taskkill /T /F`); la plantilla ya lo hace.
- **`networkidle` y las conexiones que no terminan.** Medido con Playwright 1.62 (Chromium 151): un **sondeo largo**
  (un `fetch` que el servidor retiene, el «long polling») impide `networkidle`, y las herramientas que lo esperan
  (auditar, capturar, contraste: 20 s) agotan su tope en cada pantalla o fallan. Un **EventSource (SSE) no lo impide**
  (Playwright no lo cuenta), contra lo que se creía en la ronda 2; pero sigue entregando avisos que aparecen en mitad
  de una captura. Apaga los dos en los ajustes de prueba. `reconocer.py` detecta los SSE y `comprobar_adaptador.py`
  dice, por pantalla, qué petición deja la red abierta y qué pantallas abren un SSE.
- **SQLite en modo WAL:** lo último escrito puede estar todavía en el `-wal`. Un `cp` o `shutil.copy` del `.db` da una
  copia incompleta o corrupta. Copia **siempre con la API de backup**, y sin tocar el origen: abrirlo con `mode=ro`
  escribe en su `-shm`, y abrirlo con `immutable=1` no lee el `-wal` (pierde las filas que no se volcaron: medido). Lo
  correcto, y lo que hacen la plantilla del adaptador y `flask_comun.copiar_sqlite()`: sin `-wal`, `immutable=1`; con
  `-wal`, copiar `.db` y `-wal` a una carpeta temporal y hacer el backup desde ahí. Y una base por puerto: dos
  servidores en la misma base se bloquean y se ensucian los datos el uno al otro.
- **`rm -rf` sobre una unión de directorio la atraviesa** y borra el destino (el repositorio). No crees uniones para
  el inventario: `raices_con_prefijo`. Si ya hay alguna, quítala con `cmd /c rmdir` antes de borrar nada, y no
  borres esa carpeta con el Explorador.
- **`sed -i` en Git Bash pasa los ficheros de CRLF a LF** sin avisar: el diff sale entero. Para editar ficheros del
  proyecto (o de una copia), usa la herramienta de edición, o comprueba después con `git diff --stat` y
  `git ls-files --eol`.
- **Plantillas en caché:** Flask sin depuración no relee las plantillas (`TEMPLATES_AUTO_RELOAD = True`); Django con
  `runserver --noreload` tampoco, con el cargador en caché (loaders sin caché en `settings_prueba`). Si no, cada cambio
  pide reiniciar y cada reinicio cierra las sesiones.
- **La sesión en caché del servidor:** en algunas apps (Flask-Session, cachés propias) la sesión vive en la caché o en Redis. Si
  el servidor se reinicia, las cookies dejan de valer y las pantallas «de usuario» salen como la de acceso. El
  adaptador vuelve a entrar en `arrancar()` y, si nota un reinicio, en `preparar()`. Y en el sondeo: no vacíes la caché
  entre peticiones (cerrarías todas las sesiones).
- **Python escribe `__pycache__` dentro del repositorio** al importar su código (el servidor, el sembrado, las
  herramientas Flask). `PYTHONDONTWRITEBYTECODE=1` en `entorno.sh` no basta si un script se lanza sin cargarlo: la
  plantilla del servidor, el sembrado y las herramientas ponen `sys.dont_write_bytecode = True` antes de importar
  nada del proyecto. Comprueba al final `git status --ignored`.
- **Un formulario de API JSON no admite GET:** `post_json` no hace GET previo; un `post` a una ruta que solo admite
  POST lleva `"get_antes": false`. Si un paso falla, el adaptador dice cuál.
- **Git Bash:** las rutas `/c/…` no las entiende el Python de Windows (`exec(open('/c/…'))` falla): usa `C:/…`. Y una
  ruta de URL que empieza por `/` en un argumento se convierte en ruta de Windows: `MSYS_NO_PATHCONV=1`.
- **El contexto del navegador se comparte entre páginas:** `preparar()` borra las cookies siempre antes de poner las
  del modo, o una página anónima hereda la sesión de la anterior.
- **El `.env` del repositorio** suele apuntar a la base real: las variables de `entorno.sh` mandan sobre él, pero
  compruébalo. En Flask, la configuración se evalúa **al importarse**: lo que lea de variables tiene que estar en el
  entorno antes de importar.
- **Recursos de CDN:** el navegador de los agentes necesita salida a Internet o esas pantallas se ven sin estilo.
  Dilo.
- **Los identificadores cambian en cada sembrado:** regenera `rutas.json` desde `sembrado_ids.json`.
- **`entorno.sh` fija `DJANGO_SETTINGS_MODULE` y `PYTHONPATH`:** si otro agente necesita unos ajustes variantes, que
  se puedan pasar sin editarlo: lee las variables con valor por defecto (`${DJANGO_SETTINGS_MODULE:-settings_prueba}`).
- **Dos agentes en el mismo servidor de base de datos:** las bases de pruebas de Django deben llevar nombre propio.
- **Fechas relativas** («hace 5 minutos»): cambian solas entre capturas; con datos sembrados con fechas fijas y
  lejanas apenas varían.
- **Las pruebas del proyecto heredan el entorno:** con `DATABASE_URL` o `UPLOAD_FOLDER` de `entorno.sh` puestas, las
  pruebas escribirían en la base o los medios de la preparación. `pruebas_proyecto.py` las corre con entorno limpio.
