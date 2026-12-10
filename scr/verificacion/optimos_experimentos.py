"""Óptimo exacto (dp_exacto) de cada instancia (experimentos/ o tests/), para comparar con MiniZinc.
Uso: python3 optimos_experimentos.py <salida.csv> <dzn> [...]"""
import csv
import os
import sys

from leer_dzn import leer
from optimo_exacto import optimo

with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["instancia", "parte", "escenas", "actores", "costo_optimo", "compartido_optimo", "orden_optimo"])
    for ruta in sys.argv[2:]:
        nombre = os.path.basename(ruta).removesuffix(".dzn")
        d = leer(ruta)
        parte = 2 if "evitar" in d else 1  # los archivos de la Parte 2 traen Evitar
        r = optimo(d, parte)
        fila = [nombre, parte, len(d["dur"]), len(d["E"])]
        fila += ["insat", "", ""] if r is None else [r[0], r[1] if parte == 2 else "", " ".join(map(str, r[2]))]
        w.writerow(fila)
        print(fila)
