"""Lector mínimo del formato .dzn del enunciado (ACTORES, Escenas, Duracion, Disponibilidad, Evitar)."""
import re


def leer(ruta):
    txt = open(ruta, encoding="utf-8").read()
    txt = re.sub(r"%[^\n]*", "", txt)                       # quita comentarios
    campos = {}
    for nombre, valor in re.findall(r"(\w+)\s*=\s*(.*?);", txt, re.S):
        campos[nombre] = valor
    actores = [x.strip() for x in campos["ACTORES"].strip(" {}\n").split(",")]
    def matriz(v):
        filas = [f for f in v.strip().strip("[]").strip("|").split("|") if f.strip()]
        return [[x.strip() for x in f.split(",") if x.strip()] for f in filas]
    esc = [[int(x) for x in f] for f in matriz(campos["Escenas"])]
    dur = [int(x) for x in campos["Duracion"].strip(" []\n").split(",")]
    d = {"actores": actores, "E": [f[:-1] for f in esc], "costo": [f[-1] for f in esc], "dur": dur}
    if "Disponibilidad" in campos:
        disp = matriz(campos["Disponibilidad"])
        d["limite"] = [int(f[1]) for f in disp]
    if "Evitar" in campos:
        d["evitar"] = [(actores.index(f[0]), actores.index(f[1])) for f in matriz(campos["Evitar"])]
    return d
