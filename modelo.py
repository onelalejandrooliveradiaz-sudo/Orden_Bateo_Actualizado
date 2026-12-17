"""
Modelo y algoritmos para el orden de bateo con 20 jugadores y 9 posiciones.

Problema: elegir 9 de 20 jugadores y ordenarlos en el lineup.
Hay 20!/11! = 5 079 110 400 órdenes posibles, así que la fuerza bruta no sirve.
El óptimo de referencia se calcula con programación dinámica exacta (sobre
subconjuntos y el último bateador), que sí es factible.
"""
import heapq
import math
import random
import time

# ---------------------------------------------------------------------------
# Datos (jugadores ficticios con estadísticas de ejemplo)
# ---------------------------------------------------------------------------
NOMBRES = [f"Bateador {letra}" for letra in "ABCDEFGHIJKLMNOPQRST"]
OBP = [0.380, 0.345, 0.310, 0.360, 0.295, 0.330, 0.365, 0.300, 0.340, 0.350,
       0.320, 0.375, 0.290, 0.335, 0.355, 0.305, 0.370, 0.325, 0.345, 0.310]
SLG = [0.470, 0.520, 0.440, 0.560, 0.410, 0.390, 0.430, 0.380, 0.460, 0.450,
       0.480, 0.500, 0.360, 0.420, 0.470, 0.400, 0.540, 0.430, 0.410, 0.370]

N_JUG = len(NOMBRES)          # 20 jugadores disponibles
N_POS = 9                     # posiciones en el lineup

# Turnos al bate POR PARTIDO según el lugar en el orden (1.º ... 9.º).
# Fuente: FanGraphs, temporada 2016, sin sustituciones
# (https://fantasy.fangraphs.com/buying-generic-plate-appearances-by-lineup-spot).
# Valores exactos: 4.65, 4.55, 4.43, 4.33, 4.24, 4.13, 4.01, 3.90, 3.77.
APARICIONES = [4.65, 4.55, 4.43, 4.33, 4.24, 4.13, 4.01, 3.90, 3.77]

# Factor del OBP en el valor individual. Fuente: SABR, 'Why OPS Works' (https://sabr.org/journal/article/why-ops-works/):
# la comparación de esa fuente da una razón cercana a 1.3 entre OBP y SLG. OPS usa 1.0.
FACTOR_OBP = 1.3
VALOR = [FACTOR_OBP * OBP[i] + SLG[i] for i in range(N_JUG)]

# Peso de la sinergia: SUPUESTO del proyecto, sin fuente. Hace que el problema no se
# resuelva solo ordenando por valor. El OBP de quien bateó antes ayuda al siguiente.
SINERGIA = 3.0
EPS = 1e-9


# ---------------------------------------------------------------------------
# Función objetivo: carreras estimadas de un lineup
# ---------------------------------------------------------------------------
def puntuacion(lineup):
    """lineup[k] = índice del jugador (0..19) que bate en la posición k. 9 distintos."""
    base = sum(APARICIONES[k] * VALOR[lineup[k]] for k in range(N_POS))
    sinergia = sum(OBP[lineup[k - 1]] * SLG[lineup[k]] for k in range(1, N_POS))
    return base + SINERGIA * sinergia


# ---------------------------------------------------------------------------
# Óptimo exacto por programación dinámica sobre (subconjunto, último bateador)
# ---------------------------------------------------------------------------
_OPTIMO_CACHE = None


def optimo_exacto():
    """
    Devuelve (puntuación óptima, lineup óptimo). Es exacto.
    f[(mask, last)] = mejor puntuación parcial de un lineup que usa los
    jugadores de 'mask' y termina en 'last'. La posición de 'last' es
    popcount(mask) - 1, así que la contribución de cada paso es conocida.
    """
    global _OPTIMO_CACHE
    if _OPTIMO_CACHE is not None:
        return _OPTIMO_CACHE

    capas = []
    f = {}
    for j in range(N_JUG):
        f[(1 << j, j)] = (APARICIONES[0] * VALOR[j], None)
    capas.append(f)
    for k in range(1, N_POS):
        g = {}
        for (mask, last), (s, _) in f.items():
            for j in range(N_JUG):
                bit = 1 << j
                if mask & bit:
                    continue
                nuevo = s + APARICIONES[k] * VALOR[j] + SINERGIA * OBP[last] * SLG[j]
                key = (mask | bit, j)
                prev = g.get(key)
                if prev is None or nuevo > prev[0]:
                    g[key] = (nuevo, (mask, last))
        capas.append(g)
        f = g

    final_key = max(f, key=lambda key: f[key][0])
    mejor = f[final_key][0]

    # Reconstruir el lineup siguiendo los punteros hacia atrás
    lineup = []
    key = final_key
    for k in range(N_POS - 1, -1, -1):
        lineup.append(key[1])
        if k > 0:
            key = capas[k][key][1]
    lineup.reverse()

    _OPTIMO_CACHE = (mejor, lineup)
    return _OPTIMO_CACHE


# ---------------------------------------------------------------------------
# Vecindario: cambiar un bateador del lineup por uno de la banca, o intercambiar
# dos posiciones del lineup
# ---------------------------------------------------------------------------
def _vecino(lineup, rng):
    nuevo = list(lineup)
    if rng.random() < 0.5:
        i, j = rng.sample(range(N_POS), 2)
        nuevo[i], nuevo[j] = nuevo[j], nuevo[i]
    else:
        banca = [p for p in range(N_JUG) if p not in lineup]
        i = rng.randrange(N_POS)
        nuevo[i] = rng.choice(banca)
    return nuevo


def _vecinos_completos(lineup):
    """Todos los vecinos: reemplazos desde la banca e intercambios de posiciones."""
    banca = [p for p in range(N_JUG) if p not in lineup]
    for i in range(N_POS):
        for p in banca:
            v = list(lineup)
            v[i] = p
            yield v
    for i in range(N_POS):
        for j in range(i + 1, N_POS):
            v = list(lineup)
            v[i], v[j] = v[j], v[i]
            yield v


def _lineup_aleatorio(rng):
    return rng.sample(range(N_JUG), N_POS)


# ---------------------------------------------------------------------------
# Algoritmo 1: escalada (hill climbing) con reinicios
# ---------------------------------------------------------------------------
def escalada(semilla, presupuesto):
    rng = random.Random(semilla)
    inicio = time.perf_counter()
    evals = 0
    mejor, mejor_lineup = -math.inf, None
    historia = []
    reinicios = 0

    def registrar(lineup, s):
        nonlocal mejor, mejor_lineup
        if s > mejor + EPS:
            mejor, mejor_lineup = s, list(lineup)
            historia.append((evals, mejor))

    while evals < presupuesto:
        reinicios += 1
        actual = _lineup_aleatorio(rng)
        s = puntuacion(actual)
        evals += 1
        registrar(actual, s)

        mejora = True
        while mejora and evals < presupuesto:
            mejora = False
            vecinos = list(_vecinos_completos(actual))
            rng.shuffle(vecinos)
            for v in vecinos:
                if evals >= presupuesto:
                    break
                s2 = puntuacion(v)
                evals += 1
                if s2 > s + EPS:
                    actual, s = v, s2
                    mejora = True
                    registrar(actual, s)
                    break            # primera mejora: se vuelve a generar el vecindario

    historia.append((presupuesto, mejor))
    return {
        "nombre": "Escalada",
        "mejor": mejor,
        "orden": mejor_lineup,
        "evals": evals,
        "reinicios": reinicios,
        "ms": (time.perf_counter() - inicio) * 1000,
        "historia": historia,
    }


# ---------------------------------------------------------------------------
# Algoritmo 2: recocido simulado (simulated annealing)
# ---------------------------------------------------------------------------
def recocido(semilla, presupuesto, T0=0.5, T_fin=0.001):
    rng = random.Random(semilla)
    inicio = time.perf_counter()
    actual = _lineup_aleatorio(rng)
    s = puntuacion(actual)
    evals = 1
    mejor, mejor_lineup = s, list(actual)
    historia = [(1, s)]

    alfa = (T_fin / T0) ** (1 / presupuesto)
    T = T0
    while evals < presupuesto:
        v = _vecino(actual, rng)
        s2 = puntuacion(v)
        evals += 1
        delta = s2 - s
        if delta >= 0 or rng.random() < math.exp(delta / T):
            actual, s = v, s2
            if s > mejor + EPS:
                mejor, mejor_lineup = s, list(actual)
                historia.append((evals, mejor))
        T *= alfa

    historia.append((presupuesto, mejor))
    return {
        "nombre": "Recocido simulado",
        "mejor": mejor,
        "orden": mejor_lineup,
        "evals": evals,
        "reinicios": None,
        "ms": (time.perf_counter() - inicio) * 1000,
        "historia": historia,
    }


# ---------------------------------------------------------------------------
# Algoritmo 3 (INFORMADO): búsqueda de mejor primero con heurística
# ---------------------------------------------------------------------------
def heuristica_informada(lineup):
    """
    Estimación del aporte que aún puede sumar un lineup parcial.
    Usa conocimiento del problema:
      - asigna los mejores valores restantes a las posiciones restantes
        (las posiciones con más apariciones reciben el mayor valor);
      - estima la sinergia de las parejas que faltan con el OBP y el SLG
        promedio de los jugadores disponibles.
    No es una cota garantizada: es una estimación que guía la búsqueda.
    """
    k = len(lineup)
    usados = set(lineup)
    disponibles = [j for j in range(N_JUG) if j not in usados]
    restantes = sorted((VALOR[j] for j in disponibles), reverse=True)
    apar = APARICIONES[k:N_POS]
    base = sum(a * v for a, v in zip(apar, restantes))
    obp_prom = sum(OBP[j] for j in disponibles) / len(disponibles)
    slg_prom = sum(SLG[j] for j in disponibles) / len(disponibles)
    pares_faltantes = N_POS - max(k, 1)
    return base + SINERGIA * pares_faltantes * obp_prom * slg_prom


def _puntuacion_parcial(lineup):
    """Puntuación de un lineup parcial (solo lo ya colocado)."""
    base = sum(APARICIONES[i] * VALOR[lineup[i]] for i in range(len(lineup)))
    sinergia = sum(OBP[lineup[i - 1]] * SLG[lineup[i]] for i in range(1, len(lineup)))
    return base + SINERGIA * sinergia


def mejor_primero(presupuesto):
    """
    Búsqueda informada de mejor primero. Construye el lineup posición por posición.
    En cada paso expande el nodo con mayor f = g + h, donde g es lo ya acumulado
    y h la estimación de lo que falta. Es determinista: la misma entrada da el mismo resultado.
    """
    inicio = time.perf_counter()
    evals = 0
    cola = [(-heuristica_informada(()), 0, ())]
    contador = 0
    mejor, mejor_lineup = -math.inf, None
    historia = []
    while cola and evals < presupuesto:
        _, _, parcial = heapq.heappop(cola)
        if len(parcial) == N_POS:
            continue
        for j in range(N_JUG):
            if j in parcial:
                continue
            hijo = parcial + (j,)
            evals += 1
            g = _puntuacion_parcial(hijo)
            if len(hijo) == N_POS:
                if g > mejor + EPS:
                    mejor, mejor_lineup = g, list(hijo)
                    historia.append((evals, mejor))
            else:
                contador += 1
                heapq.heappush(cola, (-(g + heuristica_informada(hijo)), contador, hijo))
            if evals >= presupuesto:
                break
    historia.append((presupuesto, mejor))
    return {
        "nombre": "Mejor primero (informada)",
        "mejor": mejor,
        "orden": mejor_lineup,
        "evals": evals,
        "reinicios": None,
        "ms": (time.perf_counter() - inicio) * 1000,
        "historia": historia,
    }


# ---------------------------------------------------------------------------
# Pruebas repetidas
# ---------------------------------------------------------------------------
def pruebas_repetidas(n, presupuesto, optimo, T0=0.5):
    """
    Compara los tres algoritmos. Escalada y recocido usan semillas distintas en
    cada corrida. La búsqueda informada es determinista, así que su resultado
    es el mismo en las n corridas.
    """
    exito_h = exito_s = 0
    suma_h = suma_s = 0.0
    for semilla in range(1, n + 1):
        h = escalada(semilla, presupuesto)
        s = recocido(semilla + 1000, presupuesto, T0)
        exito_h += h["mejor"] >= optimo - EPS
        exito_s += s["mejor"] >= optimo - EPS
        suma_h += h["mejor"] / optimo
        suma_s += s["mejor"] / optimo
    inf = mejor_primero(presupuesto)
    return {
        "n": n,
        "escalada": (exito_h, suma_h / n),
        "recocido": (exito_s, suma_s / n),
        "informada": (n if inf["mejor"] >= optimo - EPS else 0, inf["mejor"] / optimo),
    }
