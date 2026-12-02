# La ficha de estilo

La ficha es la fuente de verdad de un estilo: lo que el estilo es, con sus valores, dónde se aplica y por qué. Se
escribe una por estilo o material (por ejemplo «cristal», «papel», «topográfica»). Sin ficha no se aplica nada: o
existe, o se adopta del catálogo, o se extrae primero.

Hay dos clases:

- **La ficha del estilo**, en el catálogo de la skill (`estilos/<clave>/ficha.md`). Es portátil:
  - sin nada de ningún proyecto;
  - colores de variables de paleta;
  - contraste medido sobre su muestra;
  - apartados 1 a 7, más «Cómo adoptarlo» y «Probado».
- **La ficha del proyecto**, en el repositorio del proyecto. Lleva los once apartados de abajo. Si parte de un
  estilo del catálogo, lo dice en la primera línea («Adopta el estilo `cristal` del catálogo») y solo anota lo que
  cambia en ese proyecto.

## Cómo se extrae del código

1. Lee las hojas del estilo y las plantillas que lo usan. Cita cada valor con su fichero.
2. Anota los valores tal como están, en claro y en oscuro. No los redondees ni los «mejores» en la ficha: lo que
   habría que cambiar va en **Deuda**.
3. Mide lo que se pueda medir (contraste con `contraste.py`). Lo que sea estimación, márcalo como estimación.
4. Los criterios del dueño (lo que pidió, lo que rechazó) van con fecha y en sus palabras cuando las haya.
5. No inventes intención. Si no sabes por qué algo es así, ponlo como pregunta en Deuda.

## Apartados

```markdown
# Ficha de estilo: <nombre>

<Una línea: qué es y de cuándo. Estado: en prueba / vigente / retirado.>

## 1. Identidad
<Tres o cuatro frases: qué sensación busca, en qué se apoya (material, tipografía, paleta), qué evita.>

## 2. Materiales
<Una tabla por material o intensidad, con prefijo de variables, valor claro, valor oscuro y uso.
Piezas menores aparte: cuadros, pastillas, menús, globos, separadores.>

## 3. Fondo
<Qué hay detrás de las superficies: color, formas, trama. Sin fondo, un vidrio no se ve.>

## 4. Tinta
<Niveles de texto con su valor y uso, y el contraste MEDIDO de cada nivel (peor caso, claro y oscuro).
Tipografía propia del estilo: espaciados, versalitas, pesos.>

## 5. Color con significado
<Qué colores se conservan y cómo se muestran dentro del estilo (barrita, punto, cuadro sólido).
Paletas que no se tocan.>

## 6. Movimiento
<Curva, duraciones, qué se mueve, qué pasa con prefers-reduced-motion.>

## 7. Dónde sí y dónde no
<Pantallas y piezas con el estilo; las que no lo llevan y por qué.>

## 8. Mecánica en el proyecto
<Cómo se activa (global y por pantalla), dónde están las hojas, cómo se captura, cómo se vuelve atrás.>

## 9. Criterios del dueño
<Fechados. Lo que pidió y lo que rechazó.>

## 10. Deuda
<Lo que habría que cambiar, numerado, con fichero y motivo. Estado de cada punto: abierto / resuelto (fecha).>

## 11. Pendiente de extender
<Pantallas o piezas que faltan, en el orden fijado por el dueño.>
```

## Cómo se mantiene

- Cada cambio de estilo aplicado actualiza la ficha en la misma copia: valores, contraste medido, deuda resuelta.
- Un cambio de **intención** (más contraste, menos brillo, otro material) se pacta con el dueño antes y se anota
  en Criterios con fecha.
- La ficha se queda en el proyecto, donde diga el adaptador.
