# Catálogo de estilos

Los estilos que la estilista sabe aplicar. Cada uno tiene su carpeta con:
- `ficha.md`: qué es, valores, contraste medido, dónde sí y dónde no, cómo adoptarlo;
- un CSS de referencia;
- `muestra.html`: una pantalla de ejemplo con datos inventados. Se abre en el navegador para verlo;
- las capturas de la muestra: `muestra_claro.png` y `muestra_oscuro.png`, o solo la del tema que tenga, y
  `muestra_movil.png`;
- `fonts/`, si el estilo depende de unas fuentes concretas (con su licencia).

| Clave | Estilo | Para qué | Cuándo no | Estado |
|---|---|---|---|---|
| `cristal` | [Cristal](cristal/ficha.md): láminas de vidrio esmerilado sobre formas suaves, monocromo, en dos intensidades (armazón y lámina). Claro y oscuro | Paneles y aplicaciones de trabajo con barras; da profundidad sin color | Documentos para imprimir, lienzos que se exportan, pantallas que imitan otro medio, listados muy largos en equipos modestos | Probado (producción, noviembre de 2026) |
| `parte-de-ejercicio` | [Parte de ejercicio](parte-de-ejercicio/ficha.md): grafito por escalones, papel, una sola tinta ocre de marcado, filetes de 1 px; rótulos en Archivo estrechada y cifras en JetBrains Mono; banda de contexto fija. **Solo oscuro** | Herramientas de operador y paneles densos (tablas, cronologías, formularios) en sesiones largas y salas en penumbra, donde el contexto activo debe verse siempre | Quien necesite tema claro; documentos para imprimir o lienzos que se exportan; pantallas que imitan otro medio; productos de consumo o marketing; sin poder servir las fuentes en local | Probado (producción, noviembre de 2026; catalogado el 29-11-2026) |

## Cómo se elige

Si la persona pide «un estilo» sin decir cuál, enséñale esta tabla y las capturas de muestra, y que elija. Si
ninguno le vale, el trabajo es otro: extraer un estilo de una referencia (una web, un proyecto, una captura) y
añadirlo aquí.

## Cómo se añade un estilo

1. **De dónde sale:** extraído de un proyecto donde ya funciona (`referencias/ficha.md`, trabajo «extraer»), o de una
   referencia que la persona aporta.
2. **Generalízalo:**
   - nada propio del proyecto de origen: ni nombres de pantallas, ni datos, ni marcas. Tampoco una descripción del
     origen que lo delate («Probado» dice qué clase de aplicación era, no cuál);
   - los colores salen de variables de paleta (texto, apagado, página, panel, acento, significado), para que sigan a
     la paleta de quien lo adopte;
   - prefijo propio de variables y clases.
3. **Ficheros:**
   - `ficha.md`: los apartados de `referencias/ficha.md` del 1 al 7, más «Cómo adoptarlo» y «Probado»;
   - el CSS;
   - `muestra.html`, con datos inventados y sin dependencias. En claro y oscuro si el estilo tiene los dos; un estilo
     de un solo tema es válido si la ficha y la fila lo dicen;
   - las fuentes, si el estilo depende de ellas y su licencia lo permite (con la licencia al lado).
4. **Mídelo sobre la muestra:**
   - `contraste.py --entera --temas <los del estilo> --urls file:///…/muestra.html`: nada bajo el mínimo. Mide solo
     los temas que tiene, o las firmas salen dobladas;
   - `herramientas/comprobar_muestra.py <muestra.html>`: sin errores en la consola, sin desbordar a 390 px y con
     `prefers-reduced-motion` respetado.
   
   Haz las capturas (los temas que tenga y el móvil).
5. **Añade la fila** a la tabla de arriba, con «cuándo no».
6. Si el estilo enseñó una regla de oficio nueva, súmala a `referencias/oficio.md`.
7. **Rehaz el paquete exportable**, si lo hay.

Un estilo del catálogo describe **el estilo**. **Cómo se aplica en cada proyecto** va en la ficha de ese proyecto,
que se queda en su repositorio.
