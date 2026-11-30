# Adaptador de <proyecto> para la estilista

Lo lee la skill `estilista` antes de tocar el estilo de este frontend. Copiarlo a la raíz del proyecto, a
`.opencode/` (o `.claude/`) o a `docs/`, junto con `adaptador.py` (el mismo que usa revisor-ux, ampliado), y rellenar cada apartado.
Lo que no aplique, se borra.

## Dónde está el estilo

- Fichas de estilo: <carpeta>. Una por estilo o material.
- Variables y temas: <hojas de variables, convención de claro/oscuro (light-dark, clases, atributo)>.
- Hojas de los materiales: <rutas>.
- Plantillas base: <dónde va el interruptor por pantalla: un bloque de la plantilla base que pone un atributo en
  <html> (o en el contenedor del módulo); no en <body>, que muchas pruebas buscan literal (oficio O35)>.
- Normas del sistema de diseño: <documento, si lo hay>.

## Cómo pintar y capturar

- Pintar: <comando del arnés o del servidor de desarrollo>.
- Python con Playwright y Pillow: <ruta o «el del sistema»>.
- Adaptador: `<ruta>/adaptador.py`. Para una copia, <cómo se le señala la copia: variable de entorno, argumento>.
- Capturar: `python <skill>/herramientas/capturar.py <resultados>/antes --adaptador <ruta>/adaptador.py --sin-animaciones`
- Datos: <de prueba / reales>. Si son reales y confidenciales, no se capturan para un modelo externo.
- Pantallas con animación por JavaScript (ruido conocido): <lista>.

## La copia

- Cómo se hace: <git worktree add … -b estilo/<tema>; si hay cambios sin commit que forman parte del estado actual,
  cómo se copian encima>.
- Carpeta de resultados: <fuera del control de versiones>.

## Pruebas

- Pruebas de estilo: <comando, en local; nunca en contenedores ni servidores en uso>.
- Revisión de UX: adaptador de revisor-ux en <ruta>.

## Lo que no se toca

<Paletas de datos validadas, lienzos que se exportan, plantillas con su propio estilo, piezas de otra persona.>

## Despliegue

<Quién decide y cómo se pasa a producción. La estilista no despliega.>
