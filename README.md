# Lineup de bateo: búsqueda local vs búsqueda informada

Proyecto de inteligencia artificial basado en búsqueda. Elige 9 bateadores entre 20 y los ordena en el lineup. Compara tres algoritmos con el mismo presupuesto de evaluaciones: dos de búsqueda local (escalada y recocido simulado) y uno de búsqueda informada (mejor primero con heurística).

## Requisitos

- Python 3.10 o superior (se probó con Python 3.13).
- tkinter, incluido en Python para Windows. Al instalar, debe estar marcado **tcl/tk and IDLE**.
- No se necesitan librerías externas.

## Archivos

| Archivo | Contenido |
| --- | --- |
| `modelo.py` | La IA: función de puntuación, óptimo exacto por programación dinámica, escalada, recocido simulado, búsqueda informada y pruebas repetidas. |
| `orden_bateo.py` | Interfaz gráfica (tkinter). Importa `modelo.py`. |
| `README.md` | Este archivo. |
| `informe.md` | Informe del proyecto, con el origen de cada valor. |

Los archivos `.py` deben estar en la misma carpeta.

## Cómo ejecutar

Desde la terminal, dentro de la carpeta del proyecto:

```
python orden_bateo.py
```

O abre `orden_bateo.py` en VS Code o Visual Studio y ejecútalo con F5.

Al abrir, la ventana calcula el óptimo exacto. Tarda unos 12 segundos, y el texto de arriba dice "Calculando..." mientras tanto.

## Uso de la interfaz

- **Presupuesto (evaluaciones):** número de lineups que puede evaluar cada algoritmo. Mínimo 300.
- **Temperatura inicial (recocido):** temperatura de partida del recocido simulado.
- **Semilla:** fija el azar de la escalada y del recocido. La búsqueda informada no usa azar.
- **Comparar:** ejecuta los tres algoritmos y muestra resultados y gráfica.
- **Animar búsqueda:** recorre la gráfica paso a paso.
- **Pruebas repetidas (30):** 30 corridas de cada algoritmo y cuántas llegaron al óptimo.

## Modelo

- Hay 20 bateadores ficticios. Se eligen 9 y se ordenan.
- Valor de cada bateador: `1.3 × OBP + SLG`. El factor 1.3 viene de una comparación de la fuente SABR citada en `informe.md`.
- La puntuación suma el valor de cada bateador por sus turnos al bate por partido según su lugar (datos de FanGraphs, 2016), más un término de sinergia (OBP del bateador anterior × SLG del siguiente, con peso 3.0). El peso 3.0 es un supuesto del proyecto.

## Óptimo exacto

Hay 20!/11! = 5 079 110 400 lineups posibles, así que la fuerza bruta no es viable. El óptimo se calcula con programación dinámica sobre subconjuntos y el último bateador. Se validó contra fuerza bruta en un caso pequeño, con resultado idéntico.

## Algoritmos

- **Escalada (búsqueda local):** prueba los vecinos del lineup (reemplazar un bateador por uno de la banca, o intercambiar dos posiciones) y conserva el primero que mejora. Reinicia cuando ya no mejora.
- **Recocido simulado (búsqueda local):** prueba un vecino al azar y acepta cambios que empeoran con una probabilidad que baja con la temperatura.
- **Mejor primero (búsqueda informada):** construye el lineup posición por posición y expande el lineup parcial con mayor `f = g + h`, donde `g` es la puntuación ya acumulada y `h` una estimación de lo que falta. No es una cota garantizada, así que no asegura el óptimo.

## Resultados de referencia (30 corridas, óptimo 40.7572)

| Presupuesto | Escalada: llegadas | Recocido: llegadas | Mejor primero: llegadas | Mejor primero: porcentaje del óptimo |
| --- | --- | --- | --- | --- |
| 300 | 9 de 30 | 1 de 30 | 0 de 30 | 99.82% |
| 1000 | 27 de 30 | 12 de 30 | 0 de 30 | 99.82% |
| 3000 | 30 de 30 | 22 de 30 | 0 de 30 | 99.83% |

"Llegadas" significa llegar al óptimo exacto. La búsqueda informada es determinista, así que da el mismo resultado en todas las corridas.

## Limitaciones

- Los datos de los jugadores son ficticios.
- El peso 3.0 de la sinergia es un supuesto sin fuente.
- La heurística es una estimación, no una cota garantizada.
- La interfaz no se ejecutó en el entorno de desarrollo; sí se verificó que compila.
