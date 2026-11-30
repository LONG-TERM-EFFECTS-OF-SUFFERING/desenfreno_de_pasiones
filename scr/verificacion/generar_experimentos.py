"""Instancias para medir el efecto de cada elemento del modelo (impl 1 a 7).

No reemplazan las instancias oficiales de pruebas (las hace la Persona B): sirven para
justificar en el informe las restricciones redundantes, la ruptura de simetrías y la
dominancia. Son reproducibles: cada una sale de una semilla fija. Las de la Parte 2 se
eligen para que los límites de disponibilidad cambien el óptimo (se comprueba con dp_exacto).

  exp1_01  Trivial1.dzn (copia): tiene una escena sin actores y un par de escenas idénticas
  exp1_02  Desenfreno2.dzn (copia): 20 escenas, 8 actores
  exp1_03  aleatoria: 11 escenas, 6 actores
  exp1_04  aleatoria: 12 escenas, 7 actores
  exp1_05  aleatoria: 13 escenas, 7 actores
  exp1_06  12 escenas, 7 actores, con tres pares de escenas idénticas (RS2)
  exp1_07  12 escenas, 7 actores, con dos escenas sin actores (RD1); por azar tiene además
           dos pares de escenas idénticas
  exp1_08  12 escenas, 7 actores, con dos pares de escenas idénticas y dos escenas sin actores
  exp2_01  Trivial2.dzn (copia): tiene un par de escenas idénticas
  exp2_02  Desenfreno4.dzn (copia)
  exp2_03  aleatoria: 11 escenas, 6 actores, límites que cambian el óptimo y 3 pares de Evitar;
           por azar tiene un par de escenas idénticas
  exp2_04  aleatoria: 12 escenas, 7 actores, límites que cambian el óptimo y 4 pares de Evitar
  exp2_05  como exp2_04, con un par de escenas idénticas y una escena sin actores
  exp2_06  sin solución: 8 escenas, 5 actores; el límite del primer actor es menor que lo que
           duran sus escenas

Uso: python3 generar_experimentos.py <carpeta de salida> <carpeta con los .dzn del profesor>
"""
import os
import random
import shutil
import sys

from optimo_exacto import optimo
from verificar_optimo import escribir_dzn


def aleatoria(rnd, n, m, dens=0.35, identicas=0, vacias=0):
    while True:
        E = [[int(rnd.random() < dens) for _ in range(n)] for _ in range(m)]
        dur = [rnd.randint(1, 3) for _ in range(n)]
        libres = list(range(n))
        rnd.shuffle(libres)
        for _ in range(identicas):                   # copia una escena en otra
            s, s2 = libres.pop(), libres.pop()
            for a in range(m):
                E[a][s2] = E[a][s]
            dur[s2] = dur[s]
        for _ in range(vacias):
            s = libres.pop()
            for a in range(m):
                E[a][s] = 0
        vacias_ok = sum(1 for s in range(n) if not any(E[a][s] for a in range(m))) == vacias
        if vacias_ok and all(sum(f) >= 2 for f in E):
            return E, [rnd.randint(1, 40) for _ in range(m)], dur


def con_limites(rnd, E, costo, dur, pares):
    """Agrega límites y pares de Evitar hasta que los límites cambien el óptimo."""
    m = len(E)
    T = sum(dur)
    base = optimo({"E": E, "costo": costo, "dur": dur}, 1)[0]
    for _ in range(200):
        limite = []
        for a in range(m):
            propio = sum(d for d, x in zip(dur, E[a]) if x)
            limite.append(propio + rnd.randint(0, 4) if rnd.random() < 0.5 else 0)
        todos = [(a, b) for a in range(m) for b in range(a + 1, m)]
        evitar = rnd.sample(todos, pares)
        d = {"E": E, "costo": costo, "dur": dur, "limite": limite, "evitar": evitar}
        r = optimo(d, 2)
        if r is not None and r[0] > base:
            return limite, evitar
    raise RuntimeError("no se encontraron límites que cambien el óptimo")


def main():
    out, prof = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for origen, destino in (("Trivial1", "exp1_01"), ("Desenfreno2", "exp1_02"),
                            ("Trivial2", "exp2_01"), ("Desenfreno4", "exp2_02")):
        shutil.copy(os.path.join(prof, origen + ".dzn"), os.path.join(out, destino + ".dzn"))
    rnd = random.Random(2026)
    for nombre, n, m, ident, vac in (("exp1_03", 11, 6, 0, 0), ("exp1_04", 12, 7, 0, 0),
                                     ("exp1_05", 13, 7, 0, 0), ("exp1_06", 12, 7, 3, 0),
                                     ("exp1_07", 12, 7, 0, 2), ("exp1_08", 12, 7, 2, 2)):
        escribir_dzn(os.path.join(out, nombre + ".dzn"), *aleatoria(rnd, n, m, identicas=ident, vacias=vac))
    rnd = random.Random(2027)
    for nombre, n, m, ident, vac, pares in (("exp2_03", 11, 6, 0, 0, 3), ("exp2_04", 12, 7, 0, 0, 4),
                                            ("exp2_05", 12, 7, 1, 1, 4)):
        E, costo, dur = aleatoria(rnd, n, m, identicas=ident, vacias=vac)
        limite, evitar = con_limites(rnd, E, costo, dur, pares)
        escribir_dzn(os.path.join(out, nombre + ".dzn"), E, costo, dur, limite, evitar)
    # exp2_06: 8 escenas y 5 actores; el límite del primer actor es menor que lo que duran sus escenas.
    E, costo, dur = aleatoria(random.Random(7), 8, 5)
    propio = [sum(d for d, x in zip(dur, E[a]) if x) for a in range(len(E))]
    limite = [0] * len(E)
    limite[0] = propio[0] - 1
    escribir_dzn(os.path.join(out, "exp2_06.dzn"), E, costo, dur, limite, [(0, 1)])


if __name__ == "__main__":
    main()
