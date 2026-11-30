"""Solucionadores de referencia, independientes de MiniZinc, escritos desde el enunciado.

- evaluar(): costo, estancias y tiempo compartido de un orden dado.
- optimo_parte1(): óptimo exacto de la Parte 1 por programación dinámica sobre conjuntos de escenas.
  Sirve hasta unas 22 escenas (usa 2^n estados).
- optimo_parte2(): óptimo exacto de la Parte 2 por fuerza bruta sobre todos los órdenes
  (solo para instancias pequeñas, hasta unas 8 escenas). Devuelve None si no hay solución.

Por qué la programación dinámica es exacta en la Parte 1: si ya se ensayó el conjunto Q de
escenas y la siguiente es s, durante s están en el estudio los actores de s y los que ya
llegaron (tienen una escena en Q) y todavía no terminan (tienen una escena fuera de Q y de s).
Eso depende solo de Q y de s, así que f(Q) = min_s [dur(s) * costo de los presentes + f(Q + s)].
"""
import itertools

import numpy as np


def evaluar(orden, E, costo, dur, evitar=()):
    """orden: escenas numeradas desde 1. Devuelve (costo, estancias, tiempo compartido)."""
    inicio, t = {}, 0
    for s in orden:
        inicio[s - 1] = t
        t += dur[s - 1]
    estancia, intervalo = [], []
    for fila in E:
        propias = [s for s in range(len(dur)) if fila[s]]
        if propias:
            llega = min(inicio[s] for s in propias)
            sale = max(inicio[s] + dur[s] for s in propias)
        else:
            llega = sale = 0
        intervalo.append((llega, sale))
        estancia.append(sale - llega)
    total = sum(c * e for c, e in zip(costo, estancia))
    compartido = sum(max(0, min(intervalo[a][1], intervalo[b][1]) - max(intervalo[a][0], intervalo[b][0]))
                     for a, b in evitar)
    return total, estancia, compartido


def factible(estancia, limite):
    return all(l == 0 or e <= l for e, l in zip(estancia, limite))


def optimo_parte1(E, costo, dur):
    """Devuelve (costo óptimo, un orden óptimo con escenas numeradas desde 1)."""
    n, m = len(dur), len(E)
    N = 1 << n
    mascaras = np.arange(N, dtype=np.int64)
    A = [sum(1 << s for s in range(n) if E[a][s]) for a in range(m)]
    # Actores que ya llegaron y aún no terminan cuando se ha ensayado el conjunto Q.
    presentes = np.zeros(N, dtype=np.int64)
    for a in range(m):
        llego = (mascaras & A[a]) != 0
        falta = (mascaras & A[a]) != A[a]
        presentes += np.where(llego & falta, costo[a], 0)
    cuenta = np.array([bin(q).count("1") for q in range(N)])
    INF = np.int64(1) << 60
    f = np.full(N, INF, dtype=np.int64)
    f[N - 1] = 0
    eleccion = np.full(N, -1, dtype=np.int64)
    for k in range(n - 1, -1, -1):
        Q = mascaras[cuenta == k]
        for s in range(n):
            libres = Q[(Q >> s) & 1 == 0]
            if libres.size == 0:
                continue
            # Actores de s que llegan con s (no tienen escenas en Q).
            nuevos = np.zeros(libres.size, dtype=np.int64)
            for a in range(m):
                if E[a][s]:
                    nuevos += np.where((libres & A[a]) == 0, costo[a], 0)
            candidato = dur[s] * (presentes[libres] + nuevos) + f[libres | (1 << s)]
            mejor = candidato < f[libres]
            f[libres[mejor]] = candidato[mejor]
            eleccion[libres[mejor]] = s
    orden, q = [], 0
    while q != N - 1:
        s = int(eleccion[q])
        orden.append(s + 1)
        q |= 1 << s
    return int(f[0]), orden


def optimo_parte2(E, costo, dur, limite, evitar):
    """Fuerza bruta: mínimo lexicográfico de (costo, tiempo compartido) entre los órdenes que
    respetan los límites. Devuelve (costo, compartido, orden) o None si no hay solución."""
    mejor = None
    for perm in itertools.permutations(range(1, len(dur) + 1)):
        total, estancia, compartido = evaluar(perm, E, costo, dur, evitar)
        if factible(estancia, limite) and (mejor is None or (total, compartido) < mejor[:2]):
            mejor = (total, compartido, list(perm))
    return mejor
