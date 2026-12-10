# Contributing

Course project (_Proyecto: Planificación de los ensayos en una telenovela_) of _Programación por Restricciones_, Universidad del Valle. [`statement.pdf`](statement.pdf) is the source of truth: §2 defines Part 1 (the problem, the model to write, input and output), §3 Part 2 (symmetry breaking, actor availability, actors to avoid), §4 what the report must contain, §5 the grading and §6 the delivery.

The project is **one** problem in two parts: `Parte1.mzn` and `Parte2.mzn` both include one shared core, `Comun.mzn`, so Part 2 extends Part 1 instead of repeating it. Like Taller 2, it can't be split by exercise without putting the 25 coherence points at risk, so the work is split by **role**, around a model everyone has to understand.

## The split

Same people in the same roles as Taller 2: it is the fastest option. The professor can ask anyone about any part, so **everyone must be able to explain the whole model**, not only their own part.

|                            | Person A: model                                                                                                                                                                                                                                 | Person B: data, tests and interface                                                                                                                         | Person C: search and analysis                                                                                                                                    |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Who**                    | Brandon                                                                                                                                                                                                                                         | Santiago                                                                                                                                                    | Alexis                                                                                                                                                           |
| **Owns**                   | `Comun.mzn` (except its search section), `Parte1.mzn`, `Parte2.mzn`; `scr/verificacion/`                                                                                                                                                         | `scr/tests/`, the checker once taken over, the interface                                                                                                    | Section 8 of `Comun.mzn` (`strategy`); the experiments on the tests and their CSVs; the delivery `readme.txt`; the zip                                           |
| **Main tasks**             | Scene order linked to each scene's position; each actor's arrival, departure and time on set; the cost. Part 2: time limits (0 = none), shared time, cost-first objective as one weighted sum, proved equivalent. `assert`s on the data | Test instances (list below) with their exact optimum. Interface: open a `.dzn`, run, write the `.txt`, draw the schedule                                    | At least 3 annotations besides the default, in both parts (fill left to right, `first_fail`, expensive actors' scenes first, `dom_w_deg` with restarts…). Compare Gecode and Chuffed |
| **Redundant and symmetry** | Write and prove them: reversing the order (always a symmetry), identical scenes, scenes with no actors; bounds on each actor's stay and on the cost. In Desenfreno only reversal applies                                                     | Instances where they matter                                                                                                                                 | Measure them: the statement asks to compare the model with and without symmetry breaking                                                                         |
| **Report sections**        | Introduction, Descripción del problema, Modelo, Detalles de implementación                                                                                                                                                                      | Pruebas, plus a short Interfaz section                                                                                                                      | La búsqueda, Análisis, Conclusiones; the protocol paragraph of the introduction                                                                                  |
| **Cross-review**           | Reviews C's analysis                                                                                                                                                                                                                            | Reviews A's model                                                                                                                                           | Reviews B's tests, and the whole report for coherence                                                                                                            |

**The checker already exists.** Person A wrote it to verify the model, before the split was settled: `scr/verificacion/referencia.py` has brute force over every order (both parts, up to about 8 scenes) and a dynamic program over sets of scenes (Part 1), both written from the statement without MiniZinc, and `dp_exacto.c` gives the exact optimum of both parts for instances up to about 22 scenes, Desenfreno included. Person B takes it over instead of writing another one: review it against the statement (B reviews A's model anyway) and use it for the expected value of every test.

Person B's test instances must include:

- Part 1: identical scenes (RS2), scenes with no actors (RD1), an actor with no scenes, a single scene;
- Part 2: a limit that changes the optimum, a limit of 0 (no limit), a limit below the actor's own scenes (no solution), an empty `Evitar = [||];`, a pair that is never on set together (shared time 0) and a repeated pair;
- sizes from tiny (checkable by hand) to Desenfreno's 20 scenes and beyond, to stress the search. The dynamic program handles up to about 22 scenes; past that, a test has no proved optimum unless a solver proves it.

The professor's files are already in `scr/datos/`; the tests are new instances in the same format.

**Why Chuffed matters for Person C.** The search tree revisits the same set of rehearsed scenes in many orders: that is why a dynamic program over sets solves Desenfreno in seconds while Gecode needs about 90 s (see Detalles de implementación). Chuffed learns nogoods from failures, so it may avoid part of that repeated work. That makes Gecode against Chuffed a real comparison, not a formality.

**Status.** Person A's part is done: the three models, the checkers, the experiments in `scr/verificacion/`, and the introduction and sections 01–03 of the report. Persons B and C have not started; their sections are stubs with a `TODO`.

## The shared contract

These come from Person A's model ([`content/02-model.tex`](content/02-model.tex)) and are already cited in the report. Changing any of them means changing the `.mzn` files, the report and every CSV that depends on it, so it goes through Person A.

- **Notation.** Sets $\mathcal{A}$ (actors), $\mathcal{S}$ (scenes), $\mathcal{P}$ (positions), $\mathcal{Q}$ (pairs of `Evitar`); variables $o_k$, $\pi_s$, $t_k$, $f_a$, $l_a$, $E_a$, $Z$, $w_p$, $W$. In the code they are `orden`, `pos`, `t`, `primero`, `ultimo`, `estancia`, `costoTotal`, `compartido`, `tiempoCompartido`; the derived parameters $S_a$, $n_a$, $D_a$, $T$, $\kappa$, $\ell_a$ are `escenasDe`, `nEsc`, `propio`, `T`, `clave`, `limite`.
- **Constraint labels.** R1–R4 (Part 1), R5–R6 (Part 2), RR1–RR2 (redundant), RS1–RS2 (symmetry), RD1–RD2 (dominance). The same labels go in the `.mzn` comments and in the report. Don't renumber them.
- **`.dzn` format.** The professor's, unchanged: `ACTORES`, `Escenas`, `Duracion`, and in Part 2 `Disponibilidad` and `Evitar`. Every instance uses exactly these. `Parte1.mzn` rejects files that have `Disponibilidad` or `Evitar`.
- **Output.** Exactly the format of `Trivial1.dzn` and `Trivial2.dzn`: `Orden de las Escenas: [...]`, `Costo: ...` and, in Part 2, `Tiempo Compartido: ...`. The interface parses these lines.
- **`impl` 1–7** (default 7). Each adds one element to the previous one (Table `tab:ensayos-impl`): 1 R1–R4 (and R5–R6), 2 + RR1, 3 + RR2, 4 + RS1, 5 + RS2, 6 + RD1, 7 + RD2.
- **`strategy` 1–7** (default 4): 1 the solver's default, 2 positions left to right, 3 `first_fail`, 4 from both ends, 5 scenes with the highest tariffs of actors who can wait first, 6 `dom_w_deg` on `pos` (Chuffed has no `dom_w_deg`: pass `usar_dom_w_deg=false` for `first_fail` on `pos`), 7 strategy 3 with Luby restarts. Person A's text cites strategy 4, used in every run in `scr/verificacion/resultados/`.
- **Interpretations.** The shared time is the sum, over the pairs of `Evitar`, of the time both actors are on set; an availability limit counts the actor's whole stay, waiting included. The professor's `Trivial2.dzn` answer (cost 450, shared time 6) matches both; under the other reading of the limit it would be 431. Still to be confirmed with the professor.

## Report files

The repository layout, the requirements and how to run everything are in the [README](README.md). Each report section has one owner:

| File                            | Report section             | Owner                                |
| ------------------------------- | -------------------------- | ------------------------------------ |
| `content/00-introduction.tex`   | Introduction (no heading)  | A; C adds the protocol paragraph     |
| `content/01-problem.tex`        | Descripción del problema   | A                                    |
| `content/02-model.tex`          | Modelo                     | A                                    |
| `content/03-implementation.tex` | Detalles de implementación | A                                    |
| `content/04-search.tex`         | La búsqueda                | C                                    |
| `content/05-tests.tex`          | Pruebas                    | B                                    |
| `content/06-interface.tex`      | Interfaz                   | B                                    |
| `content/07-analysis.tex`       | Análisis                   | C                                    |
| `content/08-conclusions.tex`    | Conclusiones               | C                                    |

## Models

- Every `.mzn` starts with a header comment like Taller 2's: project, authors and usage line; `Comun.mzn` also lists the meaning of each `impl` and `strategy` value. Comments in Spanish.
- `impl` and `strategy` are optional and set from the command line with `-D`.
- Domains are computed per element from the data, as tight as it allows. Validate the data with `assert`.
- Integers only: Gecode has no `float` variables, and the Part 2 objective must fit in 32 bits (the model asserts it).
- The rubric penalizes constraints conditioned on variable values. The only ones are RR1 (`bool2int`) and RD2 (a disjunction), and the report justifies both.

## Tests and results

- Instances are `scr/tests/Parte1_NN.dzn` and `scr/tests/Parte2_NN.dzn`, as in Taller 1 and 2 (`<model>_NN.dzn`). Person A's experiment instances (`exp1_*`, `exp2_*`) are separate and stay in `scr/verificacion/experimentos/`.
- Expected value of a test: `python3 verificacion/optimo_exacto.py <part> <instance.dzn>` from `scr/`, after compiling `dp_exacto` (see the README). Compare the cost and the shared time, never the order: `Trivial1.dzn` alone has 24 optimal orders.
- Don't write a new runner: `verificacion/correr_experimentos.py` writes one CSV row per run with the status `optimo` (`==========` in the output), `sat` (a solution, optimum not proved), `insat` or `timeout`, plus cost, shared time, times, nodes, failures and depth. From `scr/`: `mkdir -p results && python3 verificacion/correr_experimentos.py 1 results/Parte1_gecode.csv 1,2,3,4,5,6,7 1,2,3,4 tests/Parte1_*.dzn`; add `--solver=chuffed` for Chuffed.
- Protocol, as in the workshops: 60 s per run, two runs at a time, goal = find the optimum and prove it. Nodes are the main metric because they don't depend on the machine; also report failures, peak depth, solve time, compile time and the best cost found.
- Commit the CSVs. Every number in the report must come from a committed CSV or from a run whose command the report describes. The final tables come from one run on one machine.

## Report

- Written in Spanish, as an APA 7 student paper (`apa7` class in `stu` mode). `latexmk` must finish with no errors.
- `\section` is a part of §4 of the statement; `\subsection` a part of it. In the model, Parte 1 and Parte 2 are `\subsection` and their parts (Parámetros, Variables y dominios…) `\subsubsection`. Constraint labels are bold run-in text: `\textbf{R1 (cada escena se ensaya exactamente una vez).}`.
- APA headings are not numbered: refer to a section by its name ("ver Detalles de implementación"), never by a number.
- Tables: a `table` float with `\caption` and then `\label{tab:ensayos-<what>}`, booktabs rules, and `tabularx` with the `L` column for text that wraps. Mention every table in the text as `Tabla~\ref{...}`.
- Math goes inside `$...$` or `\[...\]`. Unicode symbols such as ∈, ≤, × or µ make pdflatex fail; quotes are `\enquote{...}`.
- Numbers in Spanish format: `60~s`, `1\,752\,331`, `1,6~\%`. Code names in `\texttt{}`, with `\_` for underscores.
- Images go in `assets/` (create it) and are included by file name.
- Citations: add the entry to `bibliography.bib` and cite with `\parencite{key}` or `\textcite{key}`.
- `apa7` already loads graphicx, booktabs, longtable, caption, float and hyperref. Don't load them again; hyperref options go in `\hypersetup`.

## Grading (statement §5)

| Criterion             | Points | What it asks for                                                                                                                                      |
| --------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Variables             | 10     | Precise meaning and domain for each variable. Parameters are never confused with variables, and domains exclude values known to be impossible.        |
| Constraints           | 15     | Every constraint of the problem, stated formally and independently of the implementation, justified when not obvious. Variable-conditioned constraints only when there is no alternative. |
| Symmetry breaking     | 10     | Which symmetries are broken and how to recover the lost solutions; if there are none, a paragraph explaining why.                                     |
| Redundant constraints | 10     | Why they are redundant and why they prune; if there are none, a paragraph explaining why.                                                             |
| Search strategies     | 15     | At least two annotations besides the default, compared with MiniZinc's statistics (nodes, failures, time).                                            |
| Tests                 | 5      | Enough instances to verify correctness and compare strategies, with results in tables or charts.                                                      |
| Coherence             | 25     | The models, the implementation and the analyses in the report match each other.                                                                      |
| Writing               | 10     | Complete, clear, precise and well presented, with the main analyses and conclusions.                                                                  |

## Working together

- Each person edits only their own files (tables above). Those never conflict.
- `main.tex`, `preamble.tex`, `front_page.tex` and the shared contract change by agreement. Adding entries to `bibliography.bib` is fine.
- Pull before you start (`git pull --rebase`). Before pushing, build the report and run the log check in the README.
- Commit messages in English with a type prefix, as in the workshops: `feat:`, `fix:`, `docs:`, `chore:`.
- Cross-review at the end: the reviewer checks the section against the `.mzn` files and the CSVs and lists every mismatch; the owner fixes them.

## Notes from Person A

For Person B:

- `Disponibilidad` makes MiniZinc print one deprecation warning per row on stderr. The interface must read only stdout.
- Without `-i`, MiniZinc prints only the best solution; with `-i`, every improving one. Either way, the interface takes the last `Orden de las Escenas` block, and only a final `==========` means it is optimal.
- `minizinc ... -o salida.txt` already writes the output to a text file, as the statement asks.

For Person C (quick tests from Person A's draft, not measured and not in any CSV; rerun before citing them):

- With `impl` 7 and strategy 4, Gecode proves Desenfreno's optimum in about 89 s (Part 1) and 76 s (Part 2), never within 60 s (`desenfreno_600s_parte*.csv`).
- Gecode with restarts and large neighborhoods (`restart_luby` with `relax_and_reconstruct`) found Part 1's optimum 871 in 60 s with `impl` 2, but only 919 with `impl` 7: RD2 seems to get in the way of that search.
- Chuffed, `impl` 6 and strategy 2, found Part 2's optimum (880, 37) in 120 s without proving it.
- OR-Tools CP-SAT ships with the bundle but does not load on Person A's machine (missing `libabsl` library).

## Delivery (statement §6)

One member (Person C) uploads a zip named `PPR-CodEstudiante1-CodEstudiante2` (Taller 1 and 2 used `2125974-2223878-2225625-TallerN-PPR-2026-II`) containing:

1. `readme.txt`: every file delivered and how to run the models (start from `scr/README.txt`).
2. The report: `build/main.pdf`, renamed.
3. Every `.mzn` and `.dzn` file.

Build it in `dist/`, which is gitignored. `statement.pdf` is the March 2025 edition: check its deadline, group size and zip name against the current course announcement.

## For AI assistants

Read this whole section before doing anything in this repository.

- **Read first.** `statement.pdf`, this file and `content/02-model.tex`, in that order. The model section is the contract every other part depends on.
- **Your user has to defend the work.** The professor can ask any member about any part. Explain the reasoning behind what you write (why a constraint is redundant, why a strategy should prune) so your user can repeat it without you. Don't hand over work they can't explain.
- **Stay in your user's files.** Find their role in the split and edit only those files. Before touching a shared file or another person's section, stop and say so.
- **Protect coherence (25 points).** Never rename a variable, a constraint label, an `impl` or `strategy` number, or a field of the `.dzn` format. A change to the model is made in the `.mzn` files, `content/02-model.tex` and `content/03-implementation.tex` together, with Person A.
- **Never invent numbers.** Every number in the report comes from a committed CSV or a run you executed; name the command. A run that hits the time limit is reported as a timeout, not as an optimum. Don't estimate, extrapolate or round differently from the CSV.
- **Optimal means proved.** In MiniZinc output, `----------` ends a solution and `==========` proves optimality. Don't call a value optimal without the second, or without `optimo_exacto.py` agreeing.
- **Respect the rubric.** Tight domains, no new constraints conditioned on variable values without a justification in the report, no floats.
- **Language.** Report, `readme.txt` and code comments in Spanish; `CONTRIBUTING.md`, README and commit messages in English.
- **LaTeX.** pdflatex: no Unicode math symbols, no packages `apa7` already loads, headings referenced by name.
- **Check your work.** `latexmk` plus the grep for the report; `minizinc` or `correr_experimentos.py` for the models. Report what you ran and what it printed.
- **Keep it small.** Reuse the scripts in `scr/verificacion/` and the workshops' conventions. Don't add dependencies, frameworks or files nobody asked for.
- **Don't commit** `build/`, `dist/`, `scr/verificacion/dp_exacto` or anything with personal data.
