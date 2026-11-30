# Adaptador de <proyecto> para el revisor de UX

Lo lee la skill `revisor-ux` antes de revisar este frontend. Copiarlo a la raíz del proyecto, a `.opencode/` (o `.claude/`) o a
`docs/`, junto con `adaptador.py`, y rellenar cada apartado. Lo que no aplique, se borra.

## Cómo pintar las pantallas

- Arranque: <comando, o «la arranca la persona antes de revisar»>.
- Medir: `python <skill>/herramientas/auditar.py <resultados>/medicion.json --adaptador <ruta>/adaptador.py`
- Capturar: `python <skill>/herramientas/capturar.py <resultados>/capturas --adaptador <ruta>/adaptador.py inicio`
- Carpeta de resultados: <ruta; mejor fuera del control de versiones>.
- Datos: <de prueba / reales>. Si son reales y confidenciales, no se capturan para un modelo externo: usar una base
  con datos de prueba.

## Pantallas que más se usan

Por este orden: <inicio>, <listado>, <detalle>, <formulario>, <diálogo>.

## Para quién y dónde

- Uso: <escritorio / móvil / los dos>. Si es solo escritorio, el desborde a 390 px es recomendado y `B3@movil` no
  se informa.
- Idioma de la interfaz: <es / en / …>. Un texto en otro idioma es un hallazgo.

## Sistema de diseño

<Dónde están los colores, las letras y los espacios (variables CSS, tema, tokens). Un arreglo se propone sobre la
variable, no sobre la regla suelta. Pruebas de estilo, si las hay.>

## Excepciones

<Decisiones de diseño que chocan con alguna regla y se mantienen a propósito; cada una con su motivo. Ejemplos:
paletas de datos validadas que no se cambian por contraste; gráficos sobre blanco en los dos modos; un efecto
visual que es parte de la identidad. Las excepciones por elemento se repiten en `EXCEPCIONES` de adaptador.py.>

## Estado conocido

<Fecha y fichero de la última medición, y lo que se decidió no arreglar.>
