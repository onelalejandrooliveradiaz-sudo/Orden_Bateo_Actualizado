# Informe: lineup de bateo con búsqueda informada y local (20 jugadores)

**Estudiante:** Onel Alejandro Olivera Díaz

**Problemática:** Lineup de bateo con búsqueda (20 jugadores)

**Asignatura:** Inteligencia Artificial

Los datos de los jugadores son ficticios.

## Resumen

El proyecto elige 9 bateadores de una lista de 20 y los ordena en el lineup de bateo. Compara tres algoritmos con el mismo presupuesto de evaluaciones: dos de búsqueda local (escalada y recocido simulado) y uno de búsqueda informada (mejor primero con heurística).

El objetivo es encontrar el lineup con mayor puntuación, medida como carreras estimadas. El óptimo de referencia se calcula de forma exacta, para medir qué tan cerca llega cada algoritmo.

## Problema y espacio de búsqueda

Un equipo tiene 20 bateadores disponibles y debe elegir 9 y ordenarlos. Cada decisión completa, es decir, qué 9 jugadores y en qué orden, se llama **estado**.

El **espacio de búsqueda** es el conjunto de todos los estados posibles. Su tamaño es el número de formas de elegir y ordenar 9 jugadores de 20:

> 20! / 11! = 5 079 110 400 lineups posibles

Para cada estado hay dos tipos de vecinos, que son los estados a los que se puede llegar con un cambio pequeño:

- Reemplazar un bateador del lineup por uno de la banca (9 × 11 = 99 vecinos).
- Intercambiar la posición de dos bateadores del lineup (36 vecinos).

La **función objetivo** asigna a cada estado su puntuación. La meta es el estado de puntuación máxima, llamado **óptimo global**. Revisar los 5 079 110 400 estados uno por uno tardaría varias horas en Python, por eso se usan algoritmos de búsqueda.

## Búsqueda informada frente a búsqueda local

Una **búsqueda informada** usa una heurística: una estimación de lo cerca que está un estado de la meta. La heurística decide qué estado explorar primero.

Una **búsqueda local** parte de un estado y lo mejora paso a paso con vecinos. No usa heurística: solo la función objetivo para decidir si un cambio es bueno.

El proyecto tiene una de cada tipo. La escalada y el recocido son locales. La búsqueda de mejor primero es informada, porque construye el lineup posición por posición y elige qué bateador colocar según una estimación de lo que aún falta.

Probé primero una heurística que fuera una cota superior garantizada, con la que el óptimo quedaba asegurado. Era tan holgada que, con 50 000 evaluaciones, la búsqueda no terminaba ningún lineup completo. Por eso usé una estimación más ajustada. A cambio, pierde la garantía: no asegura el óptimo.

## De dónde sale cada valor

Cada número del modelo tiene un origen distinto. La tabla indica el tipo de origen.

| Valor | Valor usado | Origen | Tipo |
| --- | --- | --- | --- |
| Turnos al bate por partido, lugares 1 a 9 | 4.65, 4.55, 4.43, 4.33, 4.24, 4.13, 4.01, 3.90, 3.77 | FanGraphs, Ottoneu: "Plate Appearances by Lineup Spot", temporada 2016, sin sustituciones. [Fuente](https://fantasy.fangraphs.com/buying-generic-plate-appearances-by-lineup-spot) | Dato de fuente |
| Factor del OBP en el valor del bateador | 1.3, valor de `1.3 × OBP + SLG` | SABR, "Why OPS Works": la comparación de la fuente da una razón de 1.3 entre OBP y SLG. OPS usa 1.0 y Palmer rechazó 1.8 como alternativa. [Fuente](https://sabr.org/journal/article/why-ops-works/) | Derivado de fuente |
| Peso de la sinergia | 3.0 | Ninguna fuente. | Supuesto del proyecto |
| Datos de los 20 jugadores (OBP y SLG) | Valores ficticios entre 0.290 y 0.380 de OBP y entre 0.360 y 0.560 de SLG | Ninguna. Son ejemplos con rangos parecidos a la MLB. | Ficticio |

**Sobre los turnos al bate.** Los valores de la fuente son de 2016 y excluyen las sustituciones. Si se incluyeran, el noveno lugar bajaría mucho, porque los lanzadores batean en la Liga Nacional y se hacen muchos cambios. Por eso se usa la versión sin sustituciones.

**Sobre el factor del OBP.** Usar 1.3 es un cambio respecto a mi primera versión, que usaba 1.8. Ese 1.8 no tenía fuente, y el texto anterior que lo justificaba estaba mal. Con 1.3 el resultado sigue siendo consistente con lo que dice la fuente, pero la fuente no da el 1.3 como un valor exacto: es una comparación cercana.

**Sobre la sinergia.** El peso 3.0 es un supuesto para que el problema no se resuelva solo ordenando por valor. Se presenta así, como supuesto declarado. Se podría calibrar con datos de carreras anotadas por lineup, si se consiguen.

## Óptimo de referencia

El óptimo se calcula con programación dinámica exacta sobre subconjuntos y el último bateador. Es exacto y se validó contra fuerza bruta en un caso pequeño. El óptimo es **40.7572** puntos.

## Algoritmos

**Escalada (búsqueda local).** Genera los vecinos en orden aleatorio y se queda con el primero que mejora la puntuación. Cuando ningún vecino mejora, reinicia con un lineup nuevo al azar. Es rápida, pero puede quedarse en un máximo local.

**Recocido simulado (búsqueda local).** Prueba un vecino al azar. Si mejora, lo acepta. Si empeora, lo acepta con probabilidad e^(Δ / T), donde Δ es la pérdida y T la temperatura. La temperatura empieza en 0.5 y baja geométricamente hasta 0.001.

**Mejor primero (búsqueda informada).** Mantiene una cola de lineups parciales y expande siempre el de mayor f = g + h. Aquí g es la puntuación de las posiciones ya ocupadas, y h la estimación de lo que falta: los mejores valores restantes asignados a las posiciones con más turnos, más una sinergia promedio para las parejas que faltan. No usa azar, así que siempre da el mismo resultado.

Los tres reciben el mismo **presupuesto**: el número máximo de lineups evaluados.

## Resultados de 30 corridas

Óptimo exacto: 40.7572 puntos.

| Presupuesto | Escalada: llegadas al óptimo | Recocido: llegadas al óptimo | Mejor primero: llegadas al óptimo | Escalada: promedio | Recocido: promedio | Mejor primero: promedio |
| --- | --- | --- | --- | --- | --- | --- |
| 300 | 9 de 30 | 1 de 30 | 0 de 30 | 99.99% | 99.81% | 99.82% |
| 1000 | 27 de 30 | 12 de 30 | 0 de 30 | 100.00% | 100.00% | 99.82% |
| 3000 | 30 de 30 | 22 de 30 | 0 de 30 | 100.00% | 100.00% | 99.83% |

La búsqueda informada es determinista, así que sus 30 corridas son la misma. Con presupuesto 3000 en una corrida, la escalada llegó al óptimo en 363 evaluaciones; el recocido, en 2751; la búsqueda informada no lo alcanzó.

El promedio de 100.00% significa que redondea a 100. No quiere decir que todas las corridas sean exactas: para eso, usa el conteo de llegadas al óptimo.

## Conclusión

- **La escalada** llega al óptimo exacto con presupuesto suficiente: 30 de 30 con 3000 evaluaciones.
- **El recocido** necesita más evaluaciones: con 3000 llega en 22 de 30.
- **La búsqueda informada** da un lineup muy cercano al óptimo (99.82%) desde 300 evaluaciones, siempre el mismo, pero no llega al óptimo exacto. Su estimación no es exacta.

## Estructura del proyecto: qué hace cada archivo

El proyecto es una carpeta con cuatro archivos. Los dos archivos de Python deben estar juntos, porque `orden_bateo.py` importa `modelo.py`.

- **`modelo.py`: la IA.** Contiene los datos de los 20 bateadores, los turnos por lugar con su fuente, el factor del OBP, la función `puntuacion`, `optimo_exacto`, los vecindarios, los algoritmos `escalada`, `recocido` y `mejor_primero`, la heurística `heuristica_informada` y `pruebas_repetidas`. No tiene interfaz: se puede probar desde la terminal.
- **`orden_bateo.py`: la interfaz.** Abre la ventana de tkinter. Lee los parámetros, llama a los algoritmos de `modelo.py`, muestra los resultados en tres paneles, dibuja la gráfica de convergencia y anima la búsqueda. No calcula la puntuación por sí misma.
- **`README.md`: instrucciones.** Explica cómo instalar lo necesario, cómo ejecutar el programa y qué hace cada botón.
- **`informe.md`: este documento** en formato de texto.

La lógica está separada de la interfaz a propósito. Así se puede cambiar la ventana sin tocar la IA, y se pueden probar los algoritmos sin abrir la ventana.

## Limitaciones

- Los datos de los jugadores son ficticios.
- El peso 3.0 de la sinergia es un supuesto sin fuente.
- Los turnos por lugar son de 2016 y sin sustituciones. Otras temporadas darían valores distintos.
- El factor 1.3 viene de una comparación de la fuente, no de un valor calibrado con carreras anotadas.
- La heurística es una estimación, no una cota garantizada. Por eso la búsqueda informada no asegura el óptimo.
- Las búsquedas locales no garantizan el óptimo; solo lo encuentran con presupuesto suficiente.

Para llevar el modelo a datos reales, lo primero sería calibrar el peso de la sinergia y el factor del OBP con carreras anotadas de una temporada.
