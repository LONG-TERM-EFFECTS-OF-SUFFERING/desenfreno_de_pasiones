# Desenfreno de Pasiones

Course project (_Proyecto: Planificación de los ensayos en una telenovela_) of _Programación por Restricciones_, Universidad del Valle. The order in which a telenovela's scenes are rehearsed is modeled as a constraint optimization problem (COP) in two parts, implemented in MiniZinc, tested, and written up in one LaTeX report.

[`statement.pdf`](statement.pdf) is the assignment. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before contributing: it explains the split between the three members, the model everyone builds on, and the rules for AI assistants.

## Members

- Brandon Calderón Prieto (2125974).
- Orlando Alexis Rengifo Mejia (2223878).
- Santiago Nuñez Ramirez (2225625).

## Status

| Part                                                                                         | Owner               | Status  |
| -------------------------------------------------------------------------------------------- | ------------------- | ------- |
| Models `Comun.mzn`, `Parte1.mzn`, `Parte2.mzn`; checkers and experiments in `scr/verificacion/` | Person A (Brandon)  | Done    |
| Report: introduction, Descripción del problema, Modelo, Detalles de implementación          | Person A (Brandon)  | Done    |
| Test instances in `scr/tests/`, the interface; report: Pruebas, Interfaz                     | Person B (Santiago) | Done    |
| Search strategies, Gecode vs Chuffed, `readme.txt`; report: La búsqueda, Análisis, Conclusiones | Person C (Alexis)   | Done    |
| Integration and the delivery zip                                                             | Person A (Brandon)  | Done    |

## Repository layout

```text
.
├── statement.pdf                assignment
├── main.tex                     report entry point: front page + content/
├── preamble.tex                 packages and macros
├── front_page.tex               APA title page: title, authors, course, professor
├── bibliography.bib             references
├── content/                     one .tex file per report section
├── scr/
│   ├── Comun.mzn                shared core of both parts (not run on its own)
│   ├── Parte1.mzn               Part 1 model
│   ├── Parte2.mzn               Part 2 model: Part 1 + availability and shared time
│   ├── README.txt               files and how to run them (Spanish, the delivery's readme.txt)
│   ├── interfaz.py              graphical interface (tkinter): open a .dzn, run, save the .txt, draw the schedule
│   ├── datos/                   the professor's .dzn files, unchanged
│   ├── tests/                   the 17 test instances (Parte1_01..08, Parte2_01..09)
│   ├── results/                 CSVs of the tests and of the search experiments (Pruebas, Análisis)
│   └── verificacion/            exact checkers and the model's experiments: scripts, experimentos/, resultados/
├── build/                       LaTeX output (gitignored)
└── dist/                        delivery zip (gitignored)
```

## Requirements

- MiniZinc 2.9 or later, full bundle (includes Gecode and Chuffed). Tested with MiniZinc 2.9.3, Gecode 6.3.0 and Chuffed 0.13.2.
- Python 3 (with tkinter for `scr/interfaz.py`), plus numpy and gcc for the exact checkers in `scr/verificacion/`.
- A LaTeX distribution with `latexmk`, `biber`, `apa7` and `biblatex-apa`. A full TeX Live install has all of them.
- Optional: VS Code with LaTeX Workshop, which builds, formats and lints on save.

## Running

```sh
# The models (defaults: impl=7, strategy=4). -s prints statistics, -i every improving
# solution; a final "==========" means the optimum was proved.
cd scr
minizinc --solver gecode -s Parte1.mzn datos/Trivial1.dzn
minizinc --solver gecode -s Parte2.mzn datos/Trivial2.dzn -D "impl=7;strategy=4"
minizinc --solver gecode -s -i --time-limit 60000 Parte1.mzn datos/Desenfreno2.dzn

# Exact optimum of an instance up to ~22 scenes: the expected value of a test
gcc -O2 -o verificacion/dp_exacto verificacion/dp_exacto.c
python3 verificacion/optimo_exacto.py 1 datos/Desenfreno2.dzn   # costo 871
python3 verificacion/optimo_exacto.py 2 datos/Desenfreno4.dzn   # costo 880, compartido 37

# Every instance x impl x strategy into a CSV: part, CSV, impls, strategies, instances
# (the Part 1 tests: compare with the committed results/tests_parte1_gecode.csv; scr/README.txt has every batch)
python3 verificacion/correr_experimentos.py 1 results/tests_parte1_local.csv 7 4 'tests/Parte1_*.dzn'

# Strategy 6 with Chuffed needs usar_dom_w_deg=false (Chuffed has no dom_w_deg)
minizinc --solver chuffed -s Parte2.mzn datos/Trivial2.dzn -D "strategy=6;usar_dom_w_deg=false"

# The interface
python3 interfaz.py

cd ..

# The report, from the repository root
latexmk                                 # writes build/main.pdf
grep -E '^!|undefined' build/main.log   # must print nothing
latexmk -C                              # removes the build output
```

`scr/README.txt` lists what `impl` and `strategy` mean and how to repeat every run in the report.

The delivery zip, `dist/2125974-2223878-2225625-Proyecto-PPR-2026-II.zip`, follows Taller 2: `readme.txt` (from `scr/README.txt`), `InformeProyecto.pdf` (from `build/main.pdf`) and the tracked contents of `scr/`. Build it from a clean, committed tree after `latexmk`:

```sh
Z=2125974-2223878-2225625-Proyecto-PPR-2026-II
rm -rf dist && mkdir -p "dist/$Z"
git archive HEAD:scr | tar -x -C "dist/$Z"
mv "dist/$Z/README.txt" "dist/$Z/readme.txt"
cp build/main.pdf "dist/$Z/InformeProyecto.pdf"
(cd "dist/$Z" && zip -qr "../$Z.zip" .)
unzip -l "dist/$Z.zip"                  # readme.txt, InformeProyecto.pdf, the .mzn, datos/, tests/, ...
```

## Open items

- Confirm two readings with the professor: the shared time is the sum of the overlaps of the `Evitar` pairs, and an availability limit counts the actor's whole stay, waiting included. The professor's `Trivial2.dzn` answer (450, 6) supports both.
- Confirm that groups of three are allowed (the statement says at most two), the zip name and the deadline.
