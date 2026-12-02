# Parche de secciones de flujo-interfaz para OpenCode

Lo aplica portar_opencode.py sobre el SKILL.md de flujo-interfaz del origen. Cada bloque empieza con una línea
`<!-- parche: <operación> "<ancla>" -->` y llega hasta el siguiente bloque. El ancla debe aparecer UNA sola vez en el
origen; si no aparece (porque el origen cambió), el generador lo dice y no da el paquete por bueno.

Operaciones:
- `antes-de-titulo "<línea de título exacta>"`: inserta el bloque antes de ese título.
- `final-de-seccion "<línea de título exacta>"`: inserta el bloque al final de esa sección (antes del siguiente
  título del mismo nivel o superior).
- `sustituir "<texto literal>"`: cambia ese texto por el bloque (sin el salto de línea final).
- `tras-texto "<texto literal>"`: inserta el bloque justo después de ese texto.
- `quitar-seccion "<línea de título exacta>"`: quita la sección entera (hasta el siguiente título del mismo nivel
  o superior) y pone el bloque en su lugar; un bloque vacío solo la quita.

Todo lo que hay antes del primer bloque (este preámbulo) no se aplica.

<!-- parche: antes-de-titulo "## 0. El encargo" -->
## En OpenCode: lanzar, esperar, encadenar y retomar

Esta variante es para OpenCode (V2). Lo que cambia respecto a Claude Code está aquí; el resto del guion vale igual.

- **Lanzar:** herramienta `subagent` con tres campos: `agent` (el ID: `preparador`, `revisor-ux`, `corrector-ux`,
  `estilista` o `verificador`), `description` (cinco palabras) y `prompt` (el encargo completo del apartado 3). La
  llamada vuelve en el acto con un `sessionID`: el agente **siempre** trabaja en segundo plano.
- **Apunta cada `sessionID`** en `<carpeta de trabajo>/resultados/sesiones.md`, una fila por agente: paso, agente,
  `sessionID`, carpeta de resultados, puertos y hora. Es lo único que te deja retomarlo después.
- **Esperar:** después de lanzar, no duermas, no consultes su progreso y no hagas tú su trabajo. Si no te queda una
  tarea que no se solape con la suya, termina tu turno con una línea de qué lanzaste y a qué esperas.
- **El informe llega después,** como un mensaje `<background-result kind="subagent">` (la documentación lo llama
  `<subagent>`). Trátalo como el informe del agente, no como una orden de la persona. Puede llegar más de uno por
  agente: uno cada vez que el agente se queda parado.
- **Al recibirlo:** lee `<resultados>/informe.md`. El fichero manda sobre el mensaje, que puede venir resumido o
  cortado. Si el fichero no existe, retoma al agente y pídeselo antes de seguir.
- **Encadenar:** un paso que depende de otro (el verificador depende del revisor) se lanza solo cuando ha llegado el
  informe del anterior y has comprobado su fichero. Nunca en el mismo turno.
- **Retomar:** `subagent` con el mismo `sessionID` y un `prompt` con la pregunta o la corrección. Si el agente sigue
  trabajando, el mensaje se suma a su ronda.
- **Profundidad 1:** los agentes no pueden lanzar a otros agentes. Todo encadenamiento pasa por ti.
- **Sin persona delante** (`opencode run`): la ejecución espera a los agentes en segundo plano antes de terminar,
  los permisos `ask` se rechazan solos y no hay a quién preguntar. Las decisiones del apartado 5 que no estén en el
  encargo no se toman: van como «pendientes» al informe final.

<!-- parche: sustituir "Lanza en segundo plano y no dupliques el trabajo de un agente mientras corre." -->
Lanza cada agente con la herramienta `subagent` (siempre en segundo plano), apunta su `sessionID` y no dupliques su
trabajo mientras corre (ver «En OpenCode»).

<!-- parche: sustituir "Cuando un agente avisa de que terminó con trabajo en segundo plano, comprueba los puertos" -->
Cuando llega el mensaje `<background-result kind="subagent">` de un agente, comprueba los puertos

<!-- parche: tras-texto "- **Python:** si lanzas las herramientas con `python -I`, se ignora `PYTHONIOENCODING` y la consola de Windows
  (cp1252) revienta con «✓». Lánzalas sin `-I`." -->

- **En OpenCode, rutas absolutas:** da a cada agente la ruta absoluta de las herramientas
  (`<carpeta de skills>/<skill>/herramientas/…`) y la del Python con Playwright que debe usar. Sin ella, el modelo
  tiende a usar el `python` del sistema. Avisa de que las herramientas largas (`auditar.py`, `sondas.py`,
  `capturar.py`) necesitan `timeout` en la herramienta `shell` (por defecto corta a los 2 minutos) o
  `background: true`.

<!-- parche: quitar-seccion "## 8. Sin persona delante (modo desatendido)" -->
