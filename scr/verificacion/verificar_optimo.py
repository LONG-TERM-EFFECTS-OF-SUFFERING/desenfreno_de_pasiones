"""Compara Parte1.mzn y Parte2.mzn con los solucionadores de referencia (referencia.py).

Genera instancias pequeñas aleatorias, con escenas sin actores, escenas idénticas, actores sin
escenas, límites de disponibilidad (algunos imposibles de cumplir) y pares de Evitar. Corre
cada instancia con todas las implementaciones (impl 1-7) y estrategias (1-4) y comprueba que:
  - el solver demuestra el óptimo (o que no hay solución, si la referencia no encuentra ninguna);
  - el costo (y en la Parte 2 el tiempo compartido) coincide con el de la referencia;
  - el orden impreso es una permutación y, evaluado por separado, da el costo impreso
    (y en la Parte 2 respeta los límites y da el tiempo compartido impreso).
Uso: python3 verificar_optimo.py <parte: 1|2> <número de instancias> <semilla> [salida.csv]
"""
import csv
import os
import random
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from referencia import evaluar, factible, optimo_parte1, optimo_parte2

SCR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
IMPLS, ESTRATEGIAS = range(1, 8), range(1, 5)


def escribir_dzn(ruta, E, costo, dur, limite=None, evitar=None):
    m = len(E)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("ACTORES = {" + ", ".join(f"Actor{a + 1}" for a in range(m)) + "};\n")
        filas = "\n         | ".join(", ".join(map(str, E[a])) + f", {costo[a]}" for a in range(m))
        f.write(f"Escenas = [| {filas} |];\n")
        f.write(f"Duracion = [{', '.join(map(str, dur))}];\n")
        if limite is not None:
            f.write("Disponibilidad = [| " + "\n                 | ".join(
                f"Actor{a + 1}, {limite[a]}" for a in range(m)) + " |];\n")
            pares = "\n         | ".join(f"Actor{a + 1}, Actor{b + 1}" for a, b in evitar)
            f.write(f"Evitar = [| {pares} |];\n" if evitar else "Evitar = [||];\n")


def instancia(rnd, parte):
    n = rnd.randint(3, 8 if parte == 1 else 7)
    m = rnd.randint(2, 5)
    dens = rnd.uniform(0.2, 0.6)
    E = [[int(rnd.random() < dens) for _ in range(n)] for _ in range(m)]
    dur = [rnd.randint(1, 3) for _ in range(n)]
    if rnd.random() < 0.3:                                   # una escena sin actores
        s = rnd.randrange(n)
        for a in range(m):
            E[a][s] = 0
    if rnd.random() < 0.4 and n >= 2:                        # dos escenas idénticas
        s, s2 = rnd.sample(range(n), 2)
        for a in range(m):
            E[a][s2] = E[a][s]
        dur[s2] = dur[s]
    if rnd.random() < 0.15:                                  # un actor sin escenas
        E[rnd.randrange(m)] = [0] * n
    costo = [rnd.randint(1, 20) for _ in range(m)]
    if parte == 1:
        return E, costo, dur, None, None
    T = sum(dur)
    limite = []
    for a in range(m):
        propio = sum(d for d, x in zip(dur, E[a]) if x)
        if rnd.random() < 0.5:
            limite.append(0)
        elif rnd.random() < 0.08 and propio > 1:
            limite.append(propio - 1)                        # imposible de cumplir
        else:
            limite.append(min(T, propio + rnd.randint(0, max(0, T - propio))) or 1)
    pares = [(a, b) for a in range(m) for b in range(m) if a != b]
    evitar = rnd.sample(pares, rnd.randint(0, min(3, len(pares))))
    return E, costo, dur, limite, evitar


def correr(modelo, dzn, impl, strategy):
    r = subprocess.run(["minizinc", "--solver", "gecode", "--time-limit", "30000", modelo, dzn,
                        "-D", f"impl={impl};strategy={strategy}"], capture_output=True, text=True)
    sal = r.stdout
    ordenes = re.findall(r"^Orden de las Escenas: \[(.*)\]", sal, re.M)
    costos = re.findall(r"^Costo: (-?\d+)", sal, re.M)
    comps = re.findall(r"^Tiempo Compartido: (-?\d+)", sal, re.M)
    if "=====UNSATISFIABLE=====" in sal:
        estado = "insat"
    elif "==========" in sal:
        estado = "optimo"
    elif costos:
        estado = "sat"
    else:
        estado = "error" if r.returncode else "timeout"
    orden = [int(x) for x in ordenes[-1].split(",")] if ordenes else None
    return estado, orden, int(costos[-1]) if costos else None, int(comps[-1]) if comps else None


def main():
    parte, num, semilla = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    salida = sys.argv[4] if len(sys.argv) > 4 else None
    modelo = os.path.join(SCR, f"Parte{parte}.mzn")
    rnd = random.Random(semilla)
    carpeta = tempfile.mkdtemp(prefix=f"verif_p{parte}_")
    trabajos, refs = [], {}
    for i in range(num):
        E, costo, dur, limite, evitar = instancia(rnd, parte)
        dzn = os.path.join(carpeta, f"v{i:03d}.dzn")
        escribir_dzn(dzn, E, costo, dur, limite, evitar)
        if parte == 1:
            refs[dzn] = (optimo_parte1(E, costo, dur)[0], None)
        else:
            r = optimo_parte2(E, costo, dur, limite, evitar)
            refs[dzn] = None if r is None else (r[0], r[1])
        refs[dzn + "#datos"] = (E, costo, dur, limite or [0] * len(E), evitar or [])
        trabajos += [(dzn, i_, s_) for i_ in IMPLS for s_ in ESTRATEGIAS]

    def revisar(t):
        dzn, impl, strategy = t
        estado, orden, costo_, comp = correr(modelo, dzn, impl, strategy)
        ref = refs[dzn]
        E, costo, dur, limite, evitar = refs[dzn + "#datos"]
        if ref is None:
            ok = estado == "insat"
        else:
            ok = estado == "optimo" and costo_ == ref[0] and (parte == 1 or comp == ref[1])
            if ok:
                ok = sorted(orden) == list(range(1, len(dur) + 1))
                c2, est, w2 = evaluar(orden, E, costo, dur, evitar)
                ok = ok and c2 == costo_ and (parte == 1 or (w2 == comp and factible(est, limite)))
        return [os.path.basename(dzn), impl, strategy, estado, costo_, comp,
                "" if ref is None else ref[0], "" if ref is None or parte == 1 else ref[1], int(ok)]

    with ThreadPoolExecutor(max_workers=2) as pool:
        filas = list(pool.map(revisar, trabajos))
    malas = [f for f in filas if not f[-1]]
    insat = sum(1 for k, v in refs.items() if not k.endswith("#datos") and v is None)
    print(f"Parte {parte}: {num} instancias ({insat} sin solución), {len(filas)} corridas, "
          f"{len(malas)} diferencias")
    for f in malas[:20]:
        print("  DIFERENCIA:", f)
    if salida:
        with open(salida, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["instancia", "impl", "estrategia", "estado", "costo", "compartido",
                        "costo_ref", "compartido_ref", "coincide"])
            w.writerows(filas)


if __name__ == "__main__":
    main()
