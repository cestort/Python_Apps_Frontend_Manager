# Preparador: manual de usuario

El preparador es un agente de Claude Code que **deja un proyecto web listo para que lo trabajen los demás agentes**:
el revisor de UX, la estilista y el verificador. Lo arranca aislado y con datos de prueba, saca la lista de
pantallas, resuelve cómo se entra y escribe el **adaptador**, el fichero que usan los otros tres para abrir cada
pantalla.

Es el primer paso del proceso completo (ver `MANUAL.md` del paquete). Sin él, los otros agentes tendrían que
averiguar cada vez cómo se arranca la aplicación, de dónde sacar datos y cómo se inicia sesión.

## Qué hace y qué no

**Hace:**
- reconoce el proyecto: con qué está hecho, cómo se arranca, qué base de datos usa, cómo se entra, si es solo oscuro;
- lo levanta aislado: su propio entorno, una base de datos de usar y tirar en un contenedor propio, servicios de IA y
  correo apagados;
- siembra datos inventados, con volumen suficiente para que los listados tengan páginas y los paneles cifras;
- saca todas las pantallas, con la sesión que necesita cada una, y comprueba que abren de verdad;
- escribe el adaptador y lo prueba;
- al final, si se lo pides, lo limpia todo.

**No hace:**
- tocar el repositorio del proyecto;
- tocar nada que ya funcione en la máquina (otras bases, otros servicios);
- usar datos reales sin tu permiso;
- escribir contraseñas reales: las de prueba las crea él.

## Cómo pedírselo

| Quieres… | Dile algo como… |
|---|---|
| Preparar un proyecto | «Prepara `C:\proyectos\tienda` para los agentes, en `C:\trabajo\tienda`» |
| Rehacer la preparación | «Vuelve a sembrar y comprueba el adaptador» |
| Limpiar al terminar | «Limpia la preparación de la tienda: para el servidor y borra la base de prueba» |

Normalmente no se lo pides tú directamente: lo lanza el orquestador como primer paso del proceso completo.

## Qué te entrega

En la carpeta de trabajo:

```
adaptador_<proyecto>.py   lo que usan los otros agentes
entorno.sh                variables del entorno de prueba
ajustes/                  ajustes de prueba (fuera del repositorio)
servidor.py, guardia_red.py   (Flask) el servidor de prueba y el corte de red
sembrar.py                el sembrado, repetible
pruebas_proyecto.json     las pruebas del proyecto: orden exacta, cuántas, cuánto tardan, si admiten xdist
rutas.json                las pantallas, comprobadas
rutas_excluidas.json      lo que no es pantalla o falla, con el motivo
sesiones.json             cómo se entra en cada modo
plantillas.json           qué plantilla pinta cada pantalla (si se puede saber)
comprobacion.json         el resultado de abrir cada pantalla
COMO_ARRANCAR.md          cómo arrancarlo a mano, cómo se entra, qué quedó sin datos, fallos del proyecto
```

Y un informe corto, que incluye **los fallos del propio proyecto** que encontró por el camino (una pantalla que da
error, un fichero que falta) y, si los hay, **secretos publicados en el repositorio**: ficheros `.env`, tokens o
claves. De esos solo da el nombre, no los lee. No arregla nada: te lo cuenta.

## Cosas que conviene saber

- **Tarda:** la primera preparación de un proyecto grande (unas 240 pantallas, 700 rutas) lleva unos 45-50 minutos,
  casi todo en entender los modelos de datos para sembrar. Rehacerla después (`resembrar.sh`), unos minutos.
- **Necesita Docker** para una base Postgres o MySQL de prueba (con SQLite, no), y salida a Internet si la aplicación
  carga estilos de CDN.
- **Deja las pruebas del proyecto instaladas y medidas** (pytest, moto…): los agentes que cambian código saben con qué
  orden se corren y cuánto tardan, sin instalar nada por su cuenta.
- **Si el proyecto no arranca** (le falta un servicio imprescindible), el plan B es un arnés que pinte las
  plantillas con datos de prueba. Es más trabajo y te lo dirá antes.
- **Lo que depende de modelos de IA** se ve con resultados sembrados como si ya se hubieran generado. Lo que no se pueda
  sembrar queda vacío y se anota.

## Django y Flask

Las dos se preparan igual. Lo propio de Flask, ya resuelto en la skill:
- las rutas salen del `url_map` y las plantillas de la señal `template_rendered` (o de un envoltorio de Jinja si no
  hay blinker), con sus carpetas y prefijos (`PrefixLoader`, temas, blueprints): `rutas_flask.py`;
- los modelos salen de los mappers de SQLAlchemy, con la herencia polimórfica: `modelos_flask.py`;
- el token CSRF suele ir en el HTML del formulario, no en una cookie: `csrf_html` en `sesiones.json`;
- la base suele ser SQLite en modo WAL: se copia con la API de backup y cada servidor tiene la suya;
- sin depuración, Flask no relee las plantillas: el servidor de prueba fuerza `TEMPLATES_AUTO_RELOAD`;
- `guardia_red.py` corta en el propio proceso cualquier conexión que salga de la máquina.

## Contenido de la carpeta

```
SKILL.md              lo que lee el agente: procedimiento paso a paso y trampas conocidas
LEEME.md              este manual
herramientas/
  reconocer.py          reconocimiento del proyecto (pila, Python que pide, arranque, datos, dependencias dev y orden
                        de las pruebas, acceso y CSRF, servicios y llamadas salientes, lo que escribe en su árbol,
                        hilos, secretos publicados, temas con prueba, lang, trampas) y propuesta para el adaptador
  rutas_django.py       todas las rutas de un proyecto Django, sondeadas sin ensuciar datos, y propuesta de rutas.json
  modelos_django.py     resumen de los modelos, para escribir el sembrado
  plantillas_django.py  qué plantilla pinta cada pantalla (proyectos Django)
  rutas_flask.py        todas las rutas de una app Flask (create_app, app.py, blueprints), sondeadas en cada modo sin
                        ensuciar la base; plantillas, carpetas con prefijo e INVENTARIO propuesto
  modelos_flask.py      resumen de los modelos SQLAlchemy de una app Flask, para escribir el sembrado
  flask_comun.py        piezas comunes de las dos anteriores (no se lanza sola)
  pruebas_proyecto.py   instala las dependencias dev, copia el repositorio y cuenta, corre y mide sus pruebas
  comprobar_adaptador.py  abre cada pantalla como los agentes y comprueba que todo cuadra (networkidle, LISTO,
                        estado esperado, variantes)
plantilla_adaptador/
  adaptador_servidor.py   adaptador para aplicaciones con servidor, base de prueba y varias sesiones (puerto, copia y
                          registros por variable; una base por puerto)
  servidor_flask.py       servidor de prueba de una app Flask (sin recarga ni gevent, con recarga de plantillas)
  guardia_red.py          corta la red dentro del proceso de la app
  sesiones.ejemplo.json   formato de los pasos de sesión
```
