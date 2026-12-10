"""Corre Parte1.mzn o Parte2.mzn con cada combinación instancia x impl x strategy y guarda un CSV.

Protocolo de los talleres: 60 s por corrida (incluida la compilación), hasta dos a la vez.
Opciones: --solver=<id> (por defecto gecode), --limite=<s> (por defecto 60), --hilos=<1|2> (por defecto 2).
estado: optimo (óptimo demostrado), sat (solución sin demostrar que es óptima),
        insat (no hay solución), timeout (límite sin solución) o error (falló la ejecución).
costo y compartido son los de la última (mejor) solución impresa.
Los patrones de archivos se expanden respecto del directorio desde el que se ejecuta el script.
Uso: python3 correr_experimentos.py [opciones] <parte: 1|2> <salida.csv> <impls> <estrategias> <dzn> [...]
     p. ej. python3 correr_experimentos.py 1 resultados/ablacion_parte1.csv 1,2,3,4,5,6,7 4 experimentos/exp1_*.dzn
"""
import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from glob import glob
from pathlib import Path
from time import monotonic

SCR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SOLVER = "gecode"
LIMITE = 60
HILOS = 2
HEURISTICAS = {
    1: "por defecto del solver",
    2: "orden: cronológico / indomain_min",
    3: "orden: first_fail / indomain_min",
    4: "orden: desde los extremos / indomain_min",
    5: "pos: prioridad por tarifas / indomain_min",
    6: "pos: dom_w_deg / indomain_min",
    7: "orden: first_fail / indomain_min / restart_luby(32)",
}


def stat(salida, nombre):
    m = re.search(rf"^%%%mzn-stat: {nombre}=(\S+)", salida, re.M)
    return m.group(1) if m else ""


def expandir_dzns(argumentos):
    if not argumentos:
        raise ValueError("Se requiere al menos un archivo de datos .dzn")
    archivos = []
    for argumento in argumentos:
        coincidencias = [argumento] if Path(argumento).is_file() else sorted(glob(argumento))
        rutas = [Path(nombre).resolve() for nombre in coincidencias if Path(nombre).is_file()]
        if not rutas:
            raise ValueError(f"No se encontró ningún archivo para: {argumento}")
        archivos.extend(rutas)
    return archivos


def clasificar(proceso, tiene_solucion, alcanzo_limite):
    stdout, stderr = proceso.stdout, proceso.stderr
    mensajes = stdout + "\n" + stderr
    estados = set(stdout.splitlines())
    if (proceso.returncode != 0 or "=====ERROR=====" in mensajes
            or re.search(r"^Error(?:\s|:)", stderr, re.M | re.I)):
        return "error", f"Código de salida {proceso.returncode}\n{stderr.strip() or stdout.strip()}"
    if "=====UNSATISFIABLE=====" in estados:
        return "insat", ""
    if "==========" in estados:
        if tiene_solucion:
            return "optimo", ""
        return "error", "Marcador de optimalidad sin una solución con costo"

    # Chuffed puede anunciar el límite; Gecode puede terminar sin marcador final.
    limite = alcanzo_limite or bool(re.search(r"time limit exceeded", mensajes, re.I))
    if tiene_solucion:
        return "sat", "Límite de tiempo alcanzado" if limite else ""
    if limite:
        return "timeout", "Límite de tiempo alcanzado"
    return "error", f"Sin solución ni estado concluyente (código {proceso.returncode})\n{mensajes.strip()}"


def correr(args):
    parte, dzn, impl, strategy = args
    modelo = os.path.join(SCR, f"Parte{parte}.mzn")
    datos = f"impl={impl};strategy={strategy}"
    heuristica = HEURISTICAS.get(strategy, "")
    if strategy == 6 and SOLVER.split("@", 1)[0] in {"chuffed", "org.chuffed.chuffed"}:
        datos += ";usar_dom_w_deg=false"
        heuristica = "pos: first_fail / indomain_min"
    inicio = monotonic()
    try:
        proceso = subprocess.run(["minizinc", "--solver", SOLVER, "-s", "--time-limit",
                                  str(LIMITE * 1000), modelo, str(dzn), "-D", datos],
                                 capture_output=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        return [dzn.stem, parte, impl, strategy, SOLVER, "error", "", "", "", "", "", "", "",
                "", "", str(exc)]
    alcanzo_limite = monotonic() - inicio >= LIMITE
    salida = proceso.stdout
    costos = re.findall(r"^Costo: (-?\d+)", salida, re.M)
    comps = re.findall(r"^Tiempo Compartido: (-?\d+)", salida, re.M)
    estado, diagnostico = clasificar(proceso, bool(costos), alcanzo_limite)
    estadisticas = salida + "\n" + proceso.stderr
    return [dzn.stem, parte, impl, strategy, SOLVER, estado,
            costos[-1] if costos else "", comps[-1] if comps else "",
            stat(estadisticas, "flatTime"), stat(estadisticas, "solveTime"),
            stat(estadisticas, "nodes"), stat(estadisticas, "failures"), stat(estadisticas, "peakDepth"),
            heuristica if estado != "error" else "", stat(estadisticas, "restarts"), diagnostico.strip()]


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
    if not 1 <= HILOS <= 2 or LIMITE <= 0:
        sys.exit("--hilos debe ser 1 o 2 y --limite debe ser positivo")
    impls = args[2].split(",")
    estrategias = [int(s) for s in args[3].split(",")]
    try:
        dzns = expandir_dzns(args[4:])
    except ValueError as exc:
        sys.exit(str(exc))
    trabajos = [(parte, d, i, s) for d in dzns for i in impls for s in estrategias]
    with ThreadPoolExecutor(max_workers=HILOS) as pool:
        filas = list(pool.map(correr, trabajos))
    with open(salida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["instancia", "parte", "impl", "estrategia", "solver", "estado", "costo", "compartido",
                    "tiempo_compilacion_s", "tiempo_s", "nodos", "fallos", "profundidad",
                    "heuristica", "reinicios", "diagnostico"])
        w.writerows(filas)
    print(f"{len(filas)} corridas en {salida}")
    if any(fila[5] == "error" for fila in filas):
        sys.exit(1)


if __name__ == "__main__":
    main()
