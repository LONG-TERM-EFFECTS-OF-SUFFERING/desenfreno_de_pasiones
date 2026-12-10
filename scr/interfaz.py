"""Interfaz gráfica para la planificación de ensayos en una telenovela.

Uso (desde scr/ o desde cualquier directorio):
    python3 interfaz.py
"""
import os
import re
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

AQUI = os.path.dirname(os.path.abspath(__file__))


def quitar_comentarios(texto):
    return "\n".join(re.sub(r"%.*", "", linea) for linea in texto.splitlines())


def extraer_bloque(texto, nombre):
    patron = rf"\b{nombre}\s*=\s*(.*?)\s*;"
    m = re.search(patron, texto, re.S)
    return m.group(1).strip() if m else None


def leer_dzn(ruta):
    with open(ruta, "r", encoding="utf-8", errors="replace") as f:
        limpio = quitar_comentarios(f.read())

    b_act = extraer_bloque(limpio, "ACTORES")
    b_esc = extraer_bloque(limpio, "Escenas")
    b_dur = extraer_bloque(limpio, "Duracion")
    if b_act is None or b_esc is None or b_dur is None:
        raise ValueError("El archivo .dzn debe contener ACTORES, Escenas y Duracion.")

    actores = [a.strip() for a in b_act.strip("{}").split(",") if a.strip()]
    dur = [int(x) for x in re.findall(r"-?\d+", b_dur)]
    n = len(dur)
    m = len(actores)

    interior_esc = b_esc.strip()
    if interior_esc.startswith("[|") and interior_esc.endswith("|]"):
        interior_esc = interior_esc[2:-2]
    filas_esc = [fila.strip() for fila in interior_esc.split("|") if fila.strip()]
    if len(filas_esc) != m:
        raise ValueError(f"Escenas tiene {len(filas_esc)} filas y ACTORES tiene {m}.")

    E, costos = [], []
    for fila in filas_esc:
        nums = [int(x) for x in re.findall(r"-?\d+", fila)]
        if len(nums) != n + 1:
            raise ValueError(f"Cada fila de Escenas debe tener {n + 1} enteros.")
        E.append(nums[:n])
        costos.append(nums[n])

    b_disp = extraer_bloque(limpio, "Disponibilidad")
    b_evitar = extraer_bloque(limpio, "Evitar")
    es_parte2 = b_disp is not None or b_evitar is not None

    limites = [0] * m
    if b_disp is not None:
        idx_actor = {a: i for i, a in enumerate(actores)}
        interior_d = b_disp.strip()
        if interior_d.startswith("[|") and interior_d.endswith("|]"):
            interior_d = interior_d[2:-2]
        for fila in interior_d.split("|"):
            fila = fila.strip()
            if not fila:
                continue
            partes = [p.strip() for p in fila.split(",")]
            if len(partes) == 2 and partes[0] in idx_actor:
                limites[idx_actor[partes[0]]] = int(partes[1])

    evitar = []
    if b_evitar is not None:
        idx_actor = {a: i for i, a in enumerate(actores)}
        interior_v = b_evitar.strip()
        if interior_v not in ("[||]", "[| |]"):
            if interior_v.startswith("[|") and interior_v.endswith("|]"):
                interior_v = interior_v[2:-2]
            for fila in interior_v.split("|"):
                fila = fila.strip()
                if not fila:
                    continue
                partes = [p.strip() for p in fila.split(",")]
                if len(partes) == 2 and partes[0] in idx_actor and partes[1] in idx_actor:
                    evitar.append((idx_actor[partes[0]], idx_actor[partes[1]]))

    return {
        "actores": actores,
        "E": E,
        "costos": costos,
        "dur": dur,
        "parte": 2 if es_parte2 else 1,
        "limites": limites,
        "evitar": evitar,
    }


def extraer_stat(salida, nombre):
    m = re.search(rf"^%%%mzn-stat:\s*{nombre}=(\S+)", salida, re.M)
    return m.group(1) if m else "-"


def parsear_salida_minizinc(stdout, parte):
    if "=====UNSATISFIABLE=====" in stdout:
        return {"estado": "insat"}

    bloques_ord = re.findall(r"Orden de las Escenas:\s*\[([^\]]+)\]", stdout)
    bloques_cos = re.findall(r"Costo:\s*(-?\d+)", stdout)
    bloques_comp = re.findall(r"Tiempo Compartido:\s*(-?\d+)", stdout)

    if not bloques_ord or not bloques_cos:
        return {"estado": "timeout"}

    orden = [int(x.strip()) for x in bloques_ord[-1].split(",") if x.strip()]
    costo = int(bloques_cos[-1])
    compartido = int(bloques_comp[-1]) if (parte == 2 and bloques_comp) else None
    es_optimo = "==========" in stdout

    return {
        "estado": "optimo" if es_optimo else "sat",
        "orden": orden,
        "costo": costo,
        "compartido": compartido,
        "stats": {
            "nodos": extraer_stat(stdout, "nodes"),
            "fallos": extraer_stat(stdout, "failures"),
            "profundidad": extraer_stat(stdout, "peakDepth"),
            "tiempo": extraer_stat(stdout, "solveTime"),
            "compilacion": extraer_stat(stdout, "flatTime"),
        },
    }


class AplicacionEnsayos(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Planificación de Ensayos - Telenovela (PPR)")
        self.geometry("1120x740")
        self.minsize(900, 600)

        self.ruta_dzn = None
        self.datos = None
        self.resultado = None
        self.ejecutando = False

        self._construir_ui()

    def _construir_ui(self):
        marco_sup = ttk.LabelFrame(self, text="Entrada y parámetros de ejecución", padding=8)
        marco_sup.pack(fill="x", padx=10, pady=(10, 5))

        fila1 = ttk.Frame(marco_sup)
        fila1.pack(fill="x", pady=2)
        ttk.Button(fila1, text="Abrir .dzn...", command=self.abrir_dzn).pack(side="left")
        self.lbl_archivo = ttk.Label(fila1, text="Ningún archivo cargado", width=70)
        self.lbl_archivo.pack(side="left", padx=10)

        fila2 = ttk.Frame(marco_sup)
        fila2.pack(fill="x", pady=(6, 2))

        ttk.Label(fila2, text="Parte:").pack(side="left")
        self.var_parte = tk.IntVar(value=1)
        ttk.Combobox(fila2, textvariable=self.var_parte, values=[1, 2], width=3, state="readonly").pack(
            side="left", padx=(4, 12)
        )

        ttk.Label(fila2, text="Solver:").pack(side="left")
        self.var_solver = tk.StringVar(value="gecode")
        ttk.Combobox(fila2, textvariable=self.var_solver, values=["gecode", "chuffed"], width=10).pack(
            side="left", padx=(4, 12)
        )

        ttk.Label(fila2, text="impl:").pack(side="left")
        self.var_impl = tk.IntVar(value=7)
        ttk.Combobox(fila2, textvariable=self.var_impl, values=list(range(1, 8)), width=3, state="readonly").pack(
            side="left", padx=(4, 12)
        )

        ttk.Label(fila2, text="strategy:").pack(side="left")
        self.var_strat = tk.IntVar(value=4)
        ttk.Combobox(fila2, textvariable=self.var_strat, values=list(range(1, 8)), width=3, state="readonly").pack(
            side="left", padx=(4, 12)
        )

        ttk.Label(fila2, text="Límite (s):").pack(side="left")
        self.var_limite = tk.IntVar(value=60)
        ttk.Entry(fila2, textvariable=self.var_limite, width=5).pack(side="left", padx=(4, 12))

        self.var_intermedias = tk.BooleanVar(value=True)
        ttk.Checkbutton(fila2, text="Intermedias (-i)", variable=self.var_intermedias).pack(side="left", padx=(0, 12))

        self.btn_run = ttk.Button(fila2, text="Ejecutar MiniZinc", command=self.ejecutar, state="disabled")
        self.btn_run.pack(side="left", padx=4)
        self.btn_save = ttk.Button(fila2, text="Guardar .txt...", command=self.guardar_txt, state="disabled")
        self.btn_save.pack(side="left", padx=4)

        marco_res = ttk.LabelFrame(self, text="Resultado y verificación", padding=8)
        marco_res.pack(fill="x", padx=10, pady=5)
        self.lbl_estado = ttk.Label(marco_res, text="Cargue un archivo .dzn para comenzar.", font=("TkDefaultFont", 10, "bold"))
        self.lbl_estado.pack(anchor="w")
        self.lbl_detalle = ttk.Label(marco_res, text="")
        self.lbl_detalle.pack(anchor="w", pady=(2, 0))

        marco_graf = ttk.LabelFrame(self, text="Cronograma gráfico de ensayos (actuación y esperas en set)", padding=6)
        marco_graf.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        self.canvas = tk.Canvas(marco_graf, bg="white", highlightthickness=1, highlightbackground="#cccccc")
        scroll_x = ttk.Scrollbar(marco_graf, orient="horizontal", command=self.canvas.xview)
        scroll_y = ttk.Scrollbar(marco_graf, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=scroll_x.set, yscrollcommand=scroll_y.set)

        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)

    def abrir_dzn(self):
        inicial = os.path.join(AQUI, "tests") if os.path.isdir(os.path.join(AQUI, "tests")) else AQUI
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo .dzn",
            initialdir=inicial,
            filetypes=[("Datos MiniZinc", "*.dzn"), ("Todos", "*.*")],
        )
        if not ruta:
            return
        try:
            datos = leer_dzn(ruta)
        except Exception as exc:
            messagebox.showerror("Error al leer .dzn", str(exc))
            return

        self.ruta_dzn = ruta
        self.datos = datos
        self.resultado = None
        self.var_parte.set(datos["parte"])
        self.btn_run.configure(state="normal")
        self.btn_save.configure(state="disabled")
        self.canvas.delete("all")

        nombre = os.path.basename(ruta)
        self.lbl_archivo.configure(
            text=f"{nombre}  |  Parte {datos['parte']}  |  {len(datos['actores'])} actores, "
                 f"{len(datos['dur'])} escenas (T={sum(datos['dur'])})"
        )
        self.lbl_estado.configure(text="Archivo cargado. Presione 'Ejecutar MiniZinc'.", foreground="black")
        self.lbl_detalle.configure(text="")

    def ejecutar(self):
        if self.ejecutando or not self.ruta_dzn:
            return
        parte = self.var_parte.get()
        modelo = os.path.join(AQUI, f"Parte{parte}.mzn")
        if not os.path.isfile(modelo):
            messagebox.showerror("Modelo no encontrado", f"No se encontró {modelo}")
            return

        try:
            limite_ms = max(1, int(self.var_limite.get())) * 1000
        except ValueError:
            messagebox.showerror("Parámetro inválido", "El límite de tiempo debe ser un entero positivo.")
            return

        solver = self.var_solver.get().strip() or "gecode"
        datos = f"impl={self.var_impl.get()};strategy={self.var_strat.get()}"
        if solver == "chuffed" and self.var_strat.get() == 6:
            datos += ";usar_dom_w_deg=false"  # Chuffed no admite dom_w_deg (ver Comun.mzn)
        cmd = [
            "minizinc",
            "--solver", solver,
            "-s",
            "--time-limit", str(limite_ms),
            modelo,
            self.ruta_dzn,
            "-D", datos,
        ]
        if self.var_intermedias.get():
            cmd.insert(3, "-i")

        self.ejecutando = True
        self.btn_run.configure(state="disabled")
        self.btn_save.configure(state="disabled")
        self.lbl_estado.configure(text="Ejecutando MiniZinc...", foreground="#1f4e78")
        self.lbl_detalle.configure(text=" ".join(cmd))

        threading.Thread(target=self._worker_minizinc, args=(cmd, parte), daemon=True).start()

    def _worker_minizinc(self, cmd, parte):
        try:
            # Se captura únicamente stdout; stderr puede contener avisos de deprecación de Disponibilidad.
            proc = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            res = parsear_salida_minizinc(proc.stdout, parte)
            if proc.returncode != 0 and res["estado"] == "timeout":
                # Sin solución y con código de error: es un fallo de MiniZinc, no un límite de tiempo.
                lineas = proc.stderr.strip().splitlines()
                error = next((l for l in lineas if l.startswith("Error")), lineas[-1] if lineas else "")
                res = {"estado": "error", "mensaje": error or f"minizinc terminó con código {proc.returncode}"}
            res["parte"] = parte
            res["returncode"] = proc.returncode
            res["stderr"] = proc.stderr
        except FileNotFoundError:
            res = {"estado": "error", "mensaje": "No se encontró el ejecutable 'minizinc' en el PATH."}
        except Exception as exc:
            res = {"estado": "error", "mensaje": str(exc)}

        self.after(0, lambda: self._al_terminar(res))

    def _al_terminar(self, res):
        self.ejecutando = False
        self.btn_run.configure(state="normal")
        self.resultado = res

        estado = res.get("estado")
        if estado == "error":
            self.lbl_estado.configure(text=f"Error: {res['mensaje']}", foreground="#b00020")
            self.lbl_detalle.configure(text="")
            return
        if estado == "insat":
            self.lbl_estado.configure(text="INSATISFACTIBLE (no existe solución que cumpla las restricciones)", foreground="#b00020")
            self.lbl_detalle.configure(text="")
            self.canvas.delete("all")
            return
        if estado == "timeout":
            self.lbl_estado.configure(text="Sin solución dentro del tiempo límite (timeout)", foreground="#b05a00")
            self.lbl_detalle.configure(text=res.get("stderr", "").splitlines()[0] if res.get("stderr") else "")
            self.canvas.delete("all")
            return

        self.btn_save.configure(state="normal")
        etiqueta_opt = "Óptimo demostrado (==========)" if estado == "optimo" else "Mejor solución encontrada (sin demostrar optimalidad)"
        color = "#0b6e29" if estado == "optimo" else "#b05a00"
        texto_res = f"{etiqueta_opt}  |  Orden: {res['orden']}  |  Costo: {res['costo']}"
        if res["parte"] == 2 and res["compartido"] is not None:
            texto_res += f"  |  Tiempo Compartido: {res['compartido']}"
        self.lbl_estado.configure(text=texto_res, foreground=color)

        st = res["stats"]
        self.lbl_detalle.configure(
            text=f"Nodos: {st['nodos']}  |  Fallos: {st['fallos']}  |  Profundidad: {st['profundidad']}  |  "
                 f"Tiempo solver: {st['tiempo']} s  |  Compilación: {st['compilacion']} s"
        )
        self._dibujar_cronograma()

    def _dibujar_cronograma(self):
        self.canvas.delete("all")
        if not self.datos or not self.resultado or "orden" not in self.resultado:
            return

        orden = self.resultado["orden"]
        dur = self.datos["dur"]
        actores = self.datos["actores"]
        E = self.datos["E"]
        costos = self.datos["costos"]
        limites = self.datos["limites"]
        evitar = self.datos["evitar"]
        parte = self.resultado["parte"]

        n = len(orden)
        T = sum(dur)
        t = [0] * (n + 1)
        for k, s in enumerate(orden):
            t[k + 1] = t[k] + dur[s - 1]

        margen_izq = 135
        margen_der = 260
        margen_sup = 65
        alto_fila = 28
        px_unidad = max(24, min(46, int(680 / max(1, T))))
        ancho_timeline = T * px_unidad

        # Leyenda superior
        self.canvas.create_rectangle(margen_izq, 10, margen_izq + 16, 24, fill="#2b7bba", outline="#1b4f78")
        self.canvas.create_text(margen_izq + 22, 17, text="Actúa en escena", anchor="w", font=("TkDefaultFont", 9))
        self.canvas.create_rectangle(margen_izq + 145, 10, margen_izq + 161, 24, fill="#f7c873", outline="#b87b14")
        self.canvas.create_text(margen_izq + 167, 17, text="Espera en set", anchor="w", font=("TkDefaultFont", 9))

        # Cabecera de escenas
        self.canvas.create_text(margen_izq - 10, 48, text="Escenas / Tiempo", anchor="e", font=("TkDefaultFont", 9, "bold"))
        for k, s in enumerate(orden):
            x0 = margen_izq + t[k] * px_unidad
            x1 = margen_izq + t[k + 1] * px_unidad
            sin_actores = all(E[a][s - 1] == 0 for a in range(len(actores)))
            fill_cab = "#e6e6e6" if sin_actores else "#eef5fb"
            self.canvas.create_rectangle(x0, 32, x1, margen_sup - 4, fill=fill_cab, outline="#666666")
            self.canvas.create_text((x0 + x1) / 2, 43, text=f"E{s}", font=("TkDefaultFont", 9, "bold"))
            self.canvas.create_text((x0 + x1) / 2, 55, text=f"d={dur[s - 1]}", font=("TkDefaultFont", 8), fill="#555555")
            self.canvas.create_text(x0, margen_sup + len(actores) * alto_fila + 12, text=str(t[k]), font=("TkDefaultFont", 8), fill="#666666")
        self.canvas.create_text(margen_izq + ancho_timeline, margen_sup + len(actores) * alto_fila + 12, text=str(T), font=("TkDefaultFont", 8), fill="#666666")

        # Filas de actores
        estancias_t = []
        costo_verif = 0
        for a, nombre in enumerate(actores):
            y0 = margen_sup + a * alto_fila
            y1 = y0 + alto_fila - 4
            self.canvas.create_text(margen_izq - 10, (y0 + y1) / 2, text=f"{nombre} (${costos[a]})", anchor="e", font=("TkDefaultFont", 9))

            posiciones_a = [k for k, s in enumerate(orden) if E[a][s - 1] == 1]
            if not posiciones_a:
                estancias_t.append(None)
                self.canvas.create_text(
                    margen_izq + ancho_timeline + 12, (y0 + y1) / 2,
                    text="Sin escenas (estancia 0)", anchor="w", font=("TkDefaultFont", 9), fill="#777777"
                )
                continue

            f_a, l_a = posiciones_a[0], posiciones_a[-1]
            estancia = t[l_a + 1] - t[f_a]
            propio = sum(dur[orden[k] - 1] for k in posiciones_a)
            espera = estancia - propio
            costo_a = costos[a] * estancia
            costo_verif += costo_a
            estancias_t.append((t[f_a], t[l_a + 1]))

            for k in range(f_a, l_a + 1):
                s = orden[k]
                x0 = margen_izq + t[k] * px_unidad
                x1 = margen_izq + t[k + 1] * px_unidad
                if E[a][s - 1] == 1:
                    self.canvas.create_rectangle(x0, y0, x1, y1, fill="#2b7bba", outline="#1b4f78")
                else:
                    self.canvas.create_rectangle(x0, y0, x1, y1, fill="#f7c873", outline="#b87b14")

            resumen = f"Est: {estancia} (esp: {espera})  |  ${costo_a}"
            color_txt = "#222222"
            if parte == 2 and limites[a] > 0:
                ok = estancia <= limites[a]
                resumen += f"  |  Lím {limites[a]} {'OK' if ok else 'EXCEDE'}"
                color_txt = "#0b6e29" if ok else "#b00020"
            self.canvas.create_text(margen_izq + ancho_timeline + 12, (y0 + y1) / 2, text=resumen, anchor="w", font=("TkDefaultFont", 9), fill=color_txt)

        y_actual = margen_sup + len(actores) * alto_fila + 32
        self.canvas.create_text(
            margen_izq, y_actual,
            text=f"Verificación de costo total: {costo_verif} (reportado por MiniZinc: {self.resultado['costo']})",
            anchor="w", font=("TkDefaultFont", 9, "bold"),
            fill="#0b6e29" if costo_verif == self.resultado["costo"] else "#b00020",
        )

        if parte == 2:
            y_actual += 22
            if not evitar:
                self.canvas.create_text(margen_izq, y_actual, text="Evitar: sin pares registrados (tiempo compartido = 0)", anchor="w", font=("TkDefaultFont", 9))
            else:
                comp_verif = 0
                detalles_pares = []
                for a1, a2 in evitar:
                    ia, ib = estancias_t[a1], estancias_t[a2]
                    tr = 0 if (ia is None or ib is None) else max(0, min(ia[1], ib[1]) - max(ia[0], ib[0]))
                    comp_verif += tr
                    detalles_pares.append(f"({actores[a1]}, {actores[a2]}): {tr}")
                self.canvas.create_text(
                    margen_izq, y_actual,
                    text=f"Pares Evitar -> {', '.join(detalles_pares)}  |  Total verificado: {comp_verif} "
                         f"(reportado: {self.resultado['compartido']})",
                    anchor="w", font=("TkDefaultFont", 9),
                )

        self.canvas.configure(scrollregion=(0, 0, margen_izq + ancho_timeline + margen_der, y_actual + 30))

    def guardar_txt(self):
        if not self.resultado or "orden" not in self.resultado:
            return
        nombre_base = os.path.splitext(os.path.basename(self.ruta_dzn))[0] if self.ruta_dzn else "salida"
        ruta = filedialog.asksaveasfilename(
            title="Guardar salida como .txt",
            defaultextension=".txt",
            initialfile=f"{nombre_base}_salida.txt",
            filetypes=[("Archivo de texto", "*.txt"), ("Todos", "*.*")],
        )
        if not ruta:
            return

        lineas = [
            f"Orden de las Escenas: {self.resultado['orden']}",
            f"Costo: {self.resultado['costo']}",
        ]
        if self.resultado["parte"] == 2 and self.resultado["compartido"] is not None:
            lineas.append(f"Tiempo Compartido: {self.resultado['compartido']}")
        lineas.append("----------")
        if self.resultado["estado"] == "optimo":
            lineas.append("==========")

        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")
        messagebox.showinfo("Archivo guardado", f"Salida guardada en:\n{ruta}")


if __name__ == "__main__":
    app = AplicacionEnsayos()
    app.mainloop()