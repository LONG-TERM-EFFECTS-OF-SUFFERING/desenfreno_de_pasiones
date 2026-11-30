"""Óptimo exacto de una instancia .dzn con dp_exacto (programación dinámica escrita en C).

Uso: python3 optimo_exacto.py <parte: 1|2> <instancia.dzn> [<instancia.dzn> ...]
En la Parte 1 se ignoran Disponibilidad y Evitar. Requiere compilar antes:
     gcc -O2 -o dp_exacto dp_exacto.c
"""
import os
import subprocess
import sys

from leer_dzn import leer
from referencia import evaluar, factible

AQUI = os.path.dirname(os.path.abspath(__file__))


def optimo(d, parte):
    m, n = len(d["E"]), len(d["dur"])
    limite = d.get("limite", [0] * m) if parte == 2 else [0] * m
    evitar = d.get("evitar", []) if parte == 2 else []
    entrada = [f"{n} {m}", " ".join(map(str, d["dur"]))]
    entrada += [f"{d['costo'][a]} {limite[a]} " + " ".join(map(str, d["E"][a])) for a in range(m)]
    entrada += [str(len(evitar))] + [f"{a} {b}" for a, b in evitar]
    sal = subprocess.run([os.path.join(AQUI, "dp_exacto")], input="\n".join(entrada) + "\n",
                         capture_output=True, text=True, check=True).stdout.split()
    if sal == ["INSAT"]:
        return None
    costo, comp, orden = int(sal[0]), int(sal[1]), [int(x) for x in sal[2:]]
    c2, est, w2 = evaluar(orden, d["E"], d["costo"], d["dur"], evitar)
    assert c2 == costo and w2 == comp and factible(est, limite), "la reconstrucción no coincide"
    return costo, comp, orden


if __name__ == "__main__":
    parte = int(sys.argv[1])
    for ruta in sys.argv[2:]:
        r = optimo(leer(ruta), parte)
        print(f"{os.path.basename(ruta)} (Parte {parte}): " +
              ("sin solución" if r is None else f"costo {r[0]}" + (f", compartido {r[1]}" if parte == 2 else "") + f", orden {r[2]}"))
