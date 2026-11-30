"""Corre Parte1.mzn o Parte2.mzn con cada combinación instancia x impl x strategy y guarda un CSV.

Protocolo de los talleres: 60 s por corrida (incluida la compilación), dos corridas a la vez.
Opciones: --solver=<id> (por defecto gecode), --limite=<s> (por defecto 60), --hilos=<k> (por defecto 2).
estado: optimo (óptimo demostrado), sat (solución sin demostrar que es óptima),
        insat (no hay solución), timeout (sin ninguna solución en el tiempo límite).
costo y compartido son los de la última (mejor) solución impresa.
Uso: python3 correr_experimentos.py [opciones] <parte: 1|2> <salida.csv> <impls> <estrategias> <dzn> [...]
     p. ej. python3 correr_experimentos.py 1 resultados/ablacion_parte1.csv 1,2,3,4,5,6,7 4 experimentos/exp1_*.dzn
"""
import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

SCR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SOLVER = "gecode"
LIMITE = 60
HILOS = 2


def stat(salida, nombre):
    m = re.search(rf"^%%%mzn-stat: {nombre}=(\S+)", salida, re.M)
    return m.group(1) if m else ""


def correr(args):
    parte, dzn, impl, strategy = args
    modelo = os.path.join(SCR, f"Parte{parte}.mzn")
    salida = subprocess.run(["minizinc", "--solver", SOLVER, "-s", "--time-limit", str(LIMITE * 1000),
                             modelo, dzn, "-D", f"impl={impl};strategy={strategy}"],
                            capture_output=True, text=True).stdout
    costos = re.findall(r"^Costo: (-?\d+)", salida, re.M)
    comps = re.findall(r"^Tiempo Compartido: (-?\d+)", salida, re.M)
    if "=====UNSATISFIABLE=====" in salida:
        estado = "insat"
    elif "==========" in salida:
        estado = "optimo"
    elif costos:
        estado = "sat"
    else:
        estado = "timeout"
    return [os.path.basename(dzn).removesuffix(".dzn"), parte, impl, strategy, SOLVER, estado,
            costos[-1] if costos else "", comps[-1] if comps else "",
            stat(salida, "flatTime"), stat(salida, "solveTime"),
            stat(salida, "nodes"), stat(salida, "failures"), stat(salida, "peakDepth")]


def main():
    global SOLVER, LIMITE, HILOS
    args = sys.argv[1:]
    while args and args[0].startswith("--"):
        clave, valor = args.pop(0)[2:].split("=", 1)
        if clave == "solver":
            SOLVER = valor
        elif clave == "limite":
            LIMITE = int(valor)
        elif clave == "hilos":
            HILOS = int(valor)
    parte, salida = int(args[0]), args[1]
    impls, estrategias, dzns = args[2].split(","), args[3].split(","), args[4:]
    trabajos = [(parte, d, i, s) for d in dzns for i in impls for s in estrategias]
    with ThreadPoolExecutor(max_workers=HILOS) as pool:
        filas = list(pool.map(correr, trabajos))
    with open(salida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["instancia", "parte", "impl", "estrategia", "solver", "estado", "costo", "compartido",
                    "tiempo_compilacion_s", "tiempo_s", "nodos", "fallos", "profundidad"])
        w.writerows(filas)
    print(f"{len(filas)} corridas en {salida}")


if __name__ == "__main__":
    main()
