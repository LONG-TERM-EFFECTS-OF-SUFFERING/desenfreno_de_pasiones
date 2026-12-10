PROYECTO - PROGRAMACIÓN POR RESTRICCIONES
Planificación de los ensayos en una telenovela (problema de optimización)

INTEGRANTES
  Brandon Calderón Prieto (2125974)
  Orlando Alexis Rengifo Mejia (2223878)
  Santiago Nuñez Ramirez (2225625)

REQUISITOS
  MiniZinc 2.9 o superior (paquete completo, que incluye Gecode y Chuffed).
  Los experimentos de búsqueda de results/ se ejecutaron en Windows con MiniZinc 2.9.7,
  Gecode 6.3.0 y Chuffed 0.13.2; los de verificacion/resultados/, en Linux con
  MiniZinc 2.9.3 y Gecode 6.3.0.
  correr_experimentos.py e interfaz.py usan Python 3 y la biblioteca estándar (la
  interfaz, tkinter). Los verificadores independientes de verificacion/ usan además
  NumPy y gcc para dp_exacto.c.

ARCHIVOS
  readme.txt                 Este archivo.
  InformeProyecto.pdf        Informe del proyecto.
  Comun.mzn                  Parte común de los dos modelos: parámetros, variables, R1-R4,
                             redundantes, ruptura de simetrías, RD1, piezas de RD2 y
                             estrategias de búsqueda. No se ejecuta solo.
  Parte1.mzn                 Modelo de la Parte 1 (incluye Comun.mzn).
  Parte2.mzn                 Modelo de la Parte 2: el de la Parte 1 más disponibilidad (R5)
                             y tiempo compartido (R6).
  datos/                     Archivos del profesor, sin cambios:
                               Trivial1.dzn, Desenfreno2.dzn y Desenfreno3.dzn (Parte 1);
                               Trivial2.dzn y Desenfreno4.dzn (Parte 2).
                             Desenfreno2.dzn y Desenfreno3.dzn son idénticos.
  tests/Parte1_01.dzn a Parte1_08.dzn, tests/Parte2_01.dzn a Parte2_09.dzn
                             Las 17 instancias de prueba (sección Pruebas del informe).
  interfaz.py                Interfaz gráfica: abre un .dzn, corre el modelo, guarda la
                             salida en un .txt y dibuja el cronograma de los ensayos.
  verificacion/leer_dzn.py   Lee el formato .dzn del enunciado.
  verificacion/referencia.py Solucionadores independientes de MiniZinc, escritos desde el
                             enunciado: evaluar() da el costo, las estancias y el tiempo
                             compartido de un orden; optimo_parte1() es una programación
                             dinámica sobre conjuntos de escenas; optimo_parte2() es fuerza
                             bruta sobre todos los órdenes (hasta unas 8 escenas).
  verificacion/dp_exacto.c   Programación dinámica en C: óptimo exacto de las dos partes en
                             instancias de hasta unas 22 escenas, como Desenfreno.
  verificacion/optimo_exacto.py
                             Llama a dp_exacto y comprueba el orden que devuelve.
  verificacion/verificar_optimo.py
                             Compara Parte1.mzn y Parte2.mzn (impl 1-7 x strategy 1-4) con
                             referencia.py en instancias pequeñas aleatorias.
  verificacion/generar_experimentos.py
                             Genera las instancias de verificacion/experimentos/.
  verificacion/experimentos/exp1_01.dzn a exp1_08.dzn (Parte 1), exp2_01.dzn a exp2_06.dzn (Parte 2)
                             Instancias para medir el efecto de cada elemento del modelo.
  verificacion/optimos_experimentos.py
                             Óptimo exacto (dp_exacto) de cada instancia de experimentos/.
  verificacion/correr_experimentos.py
                             Corre un modelo con cada combinación instancia x impl x strategy
                             y guarda las estadísticas en un CSV.
  verificacion/resultados/verificacion_parte1.csv, verificacion_parte2.csv
                             Las 8 400 corridas de verificar_optimo.py.
  verificacion/resultados/optimos_experimentos.csv
                             Óptimo exacto de cada instancia de experimentos/.
  verificacion/resultados/ablacion_parte1.csv, ablacion_parte2.csv
                             experimentos/ con impl 1-7 y strategy 4, 60 s por corrida.
  verificacion/resultados/desenfreno_600s_parte1.csv, desenfreno_600s_parte2.csv
                             Desenfreno con impl 6 y 7 y strategy 4, 600 s por corrida.
  results/                   CSV de los experimentos de búsqueda en Windows, con un
                             archivo por parte y solver para cada uno de los tres lotes:
                               piloto_busqueda_*.csv (28 corridas)
                               comparacion_busqueda_*.csv (168 corridas)
                               ablacion_windows_*.csv (112 corridas)
  results/tests_parte1_gecode.csv, tests_parte2_gecode.csv
                             Las pruebas con Gecode, impl 7 y strategy 4, 60 s por corrida.
  results/optimos_tests.csv  Óptimo exacto (dp_exacto) de las pruebas de hasta 20 escenas.

CÓMO EJECUTAR LOS MODELOS
  Los comandos se ejecutan desde esta carpeta. En PowerShell (Windows) y en
  Bash (Linux), comprobar que minizinc --version y minizinc --solvers funcionan y
  que aparecen gecode y chuffed. El ejecutor también necesita minizinc en PATH.
  En Windows se puede comprobar con Get-Command minizinc y python --version.
  En Linux se puede usar command -v minizinc y python3 --version.
  Los parámetros opcionales se pasan con -D:
    impl      = qué implementación de las restricciones usar (por defecto 7)
    strategy  = qué estrategia de búsqueda usar (por defecto 4)
    usar_dom_w_deg = selector de strategy 6 (por defecto true)

  minizinc --solver gecode -s --time-limit 60000 Parte1.mzn datos/Trivial1.dzn -D "impl=7;strategy=4"
  minizinc --solver gecode -s --time-limit 60000 Parte2.mzn datos/Trivial2.dzn -D "impl=7;strategy=4"
  minizinc --solver chuffed -s --time-limit 60000 Parte1.mzn datos/Trivial1.dzn -D "impl=7;strategy=4"
  minizinc --solver chuffed -s --time-limit 60000 Parte2.mzn datos/Trivial2.dzn -D "impl=7;strategy=4"

  -s imprime las estadísticas (nodes, failures, peakDepth, solveTime, flatTime).
  -i imprime cada solución que mejora a la anterior; sin -i solo se imprime la mejor.
  "----------" termina cada solución; solo "==========" al final indica que el solver
  terminó y demostró que la última es óptima.
  --time-limit 60000 da 60 s a MiniZinc, incluida la compilación.
  -o salida.txt escribe la salida en un archivo de texto.
  Parte2.mzn imprime en la salida de errores un aviso de MiniZinc por cada fila de
  Disponibilidad (conversión implícita de un actor en número); no afecta el resultado.
  Parte1.mzn no acepta archivos con Disponibilidad o Evitar.

  impl 1 = modelo básico: R1-R4 (y R5-R6 en la Parte 2)
  impl 2 = impl 1 + RR1 (la estancia es lo que se actúa más lo que se espera)
  impl 3 = impl 2 + RR2 (entre la primera y la última escena de un actor caben todas las suyas)
  impl 4 = impl 3 + RS1 (ruptura de la simetría de inversión del orden)
  impl 5 = impl 4 + RS2 (escenas idénticas en orden de número)
  impl 6 = impl 5 + RD1 (las escenas sin actores van al principio)
  impl 7 = impl 6 + RD2 (no se deja un par de escenas vecinas que convenga intercambiar)
  strategy 1 = búsqueda por defecto del solver
  strategy 2 = cronológica: posiciones de la primera a la última (input_order, indomain_min)
  strategy 3 = first_fail / indomain_min sobre el orden
  strategy 4 = desde los extremos: posiciones 1, n, 2, n-1, ... (input_order, indomain_min)
  strategy 5 = escenas con actores costosos primero. Ordena las escenas por la suma
               decreciente de las tarifas de sus actores que pueden esperar (tienen
               varias escenas propias y alguna ajena). Desempata por número de escena.
               Decide pos en ese orden, con la menor posición disponible primero.
               Fijar pronto esas posiciones puede revelar esperas caras y ayudar a
               subir la cota inferior del costo.
  strategy 6 = dom_w_deg / indomain_min sobre pos en Gecode. Prioriza dominios
               pequeños en relación con el peso de las restricciones ligadas a fallos.
               Chuffed 0.13.2 no admite dom_w_deg: pasar usar_dom_w_deg=false para
               usar first_fail sobre pos y concentrarse en las escenas con menos
               posiciones posibles. Al invocar MiniZinc directamente se pasa el
               parámetro con -D. correr_experimentos.py lo añade para Chuffed.
  strategy 7 = first_fail / indomain_min sobre el orden, con restart_luby(32) en los
               dos solvers. Conserva la ramificación de strategy 3 y reinicia tras
               presupuestos de 32, 32, 64, 32, ... fallos. Los reinicios permiten
               volver a la raíz con la cota del objetivo mejorada o con conflictos
               aprendidos en Chuffed. También pueden repetir trabajo.

  minizinc --solver gecode -s Parte1.mzn datos/Trivial1.dzn -D "strategy=6"
  minizinc --solver chuffed -s Parte2.mzn datos/Trivial2.dzn -D "strategy=6;usar_dom_w_deg=false"
  minizinc --solver chuffed -s Parte2.mzn datos/Trivial2.dzn -D "strategy=7"

  Formato de datos (el del enunciado):
    ACTORES        enumeración con los nombres de los actores;
    Escenas        una fila por actor: un 0 o un 1 por escena y, al final, lo que cobra el
                   actor por unidad de tiempo;
    Duracion       la duración de cada escena;
    Disponibilidad (Parte 2) una fila por actor, en el orden de ACTORES: el actor y su máximo
                   de unidades de tiempo en el estudio (0 = sin límite);
    Evitar         (Parte 2) una fila por par de actores que conviene que coincidan lo menos
                   posible; puede estar vacío: Evitar = [||];

INTERFAZ
  python3 interfaz.py        (en Windows: python interfaz.py)
  Abrir un .dzn, elegir parte, solver, impl, strategy y límite, y pulsar "Ejecutar
  MiniZinc". "Guardar .txt..." escribe la salida en el formato del enunciado.

CÓMO REPRODUCIR LOS CSV DE RESULTS/ (desde esta carpeta)
  Los bloques ejecutan los lotes en secuencia para respetar el máximo global de
  dos corridas a la vez. Cada corrida tiene un presupuesto de 60 s. Usan una
  carpeta nueva, results/reproduccion, para proteger los CSV de referencia.
  Si ya existe, elegir un nombre nuevo antes de repetir. Los patrones de archivos
  van entre comillas para que el ejecutor los expanda en ambos sistemas.

  Windows (PowerShell):

    $salida = 'results/reproduccion'
    if (Test-Path -LiteralPath $salida) { throw "Ya existe $salida" }
    New-Item -ItemType Directory -Path $salida | Out-Null
    foreach ($solver in 'gecode','chuffed') {
      python verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 1 "$salida/piloto_busqueda_parte1_$solver.csv" 7 '1,2,3,4,5,6,7' datos/Trivial1.dzn
      if ($LASTEXITCODE -ne 0) { throw 'Falló el piloto de Parte 1' }
      python verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 2 "$salida/piloto_busqueda_parte2_$solver.csv" 7 '1,2,3,4,5,6,7' datos/Trivial2.dzn
      if ($LASTEXITCODE -ne 0) { throw 'Falló el piloto de Parte 2' }
      python verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 1 "$salida/comparacion_busqueda_parte1_$solver.csv" 7 '1,2,3,4,5,6,7' datos/Desenfreno2.dzn 'verificacion/experimentos/exp1_0[3-8].dzn'
      if ($LASTEXITCODE -ne 0) { throw 'Falló la comparación de Parte 1' }
      python verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 2 "$salida/comparacion_busqueda_parte2_$solver.csv" 7 '1,2,3,4,5,6,7' datos/Desenfreno4.dzn 'verificacion/experimentos/exp2_0[3-6].dzn'
      if ($LASTEXITCODE -ne 0) { throw 'Falló la comparación de Parte 2' }
      python verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 1 "$salida/ablacion_windows_parte1_$solver.csv" '1,2,3,4,5,6,7' 4 'verificacion/experimentos/exp1_0[2367].dzn'
      if ($LASTEXITCODE -ne 0) { throw 'Falló la ablación de Parte 1' }
      python verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 2 "$salida/ablacion_windows_parte2_$solver.csv" '1,2,3,4,5,6,7' 4 'verificacion/experimentos/exp2_0[2-5].dzn'
      if ($LASTEXITCODE -ne 0) { throw 'Falló la ablación de Parte 2' }
    }

  Linux (Bash):

    (
      set -e
      salida=results/reproduccion
      mkdir "$salida"
      for solver in gecode chuffed; do
        python3 verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 1 "$salida/piloto_busqueda_parte1_$solver.csv" 7 1,2,3,4,5,6,7 datos/Trivial1.dzn
        python3 verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 2 "$salida/piloto_busqueda_parte2_$solver.csv" 7 1,2,3,4,5,6,7 datos/Trivial2.dzn
        python3 verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 1 "$salida/comparacion_busqueda_parte1_$solver.csv" 7 1,2,3,4,5,6,7 datos/Desenfreno2.dzn 'verificacion/experimentos/exp1_0[3-8].dzn'
        python3 verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 2 "$salida/comparacion_busqueda_parte2_$solver.csv" 7 1,2,3,4,5,6,7 datos/Desenfreno4.dzn 'verificacion/experimentos/exp2_0[3-6].dzn'
        python3 verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 1 "$salida/ablacion_windows_parte1_$solver.csv" 1,2,3,4,5,6,7 4 'verificacion/experimentos/exp1_0[2367].dzn'
        python3 verificacion/correr_experimentos.py "--solver=$solver" --limite=60 --hilos=2 2 "$salida/ablacion_windows_parte2_$solver.csv" 1,2,3,4,5,6,7 4 'verificacion/experimentos/exp2_0[2-5].dzn'
      done
    )

  Pruebas y sus óptimos exactos (Linux; results/reproduccion la crea el bloque anterior).
  El ejecutor actual agrega a sus CSV las columnas heuristica, reinicios y diagnostico:

    python3 verificacion/correr_experimentos.py 1 results/reproduccion/tests_parte1_gecode.csv 7 4 'tests/Parte1_*.dzn'
    python3 verificacion/correr_experimentos.py 2 results/reproduccion/tests_parte2_gecode.csv 7 4 'tests/Parte2_*.dzn'
    python3 verificacion/optimos_experimentos.py results/reproduccion/optimos_tests.csv tests/Parte1_0[1-7].dzn tests/Parte2_0[1-8].dzn

  Estados del CSV: optimo (prueba de optimalidad), sat (solución factible sin
  prueba), insat (prueba de insatisfacibilidad), timeout (límite sin solución)
  y error (fallo de ejecución o salida no concluyente sin evidencia del límite).
  El CSV conserva los valores de la última solución impresa, la heurística,
  los nodos, fallos, profundidad, reinicios, tiempos y el diagnóstico disponible.
  Las estadísticas ausentes quedan vacías. Un error de corrida queda registrado y
  el ejecutor termina con código 1 al cerrar el lote. Los tiempos y los resultados
  al límite pueden variar entre equipos y versiones de los solvers. Los tiempos
  y nombres de los CSV de referencia corresponden a Windows.

  Los óptimos exactos están en verificacion/resultados/optimos_experimentos.csv.
  Trivial1, Trivial2, Desenfreno2 y Desenfreno4 corresponden a exp1_01, exp2_01,
  exp1_02 y exp2_02, respectivamente. En la Parte 2 se compara primero el costo y
  luego el tiempo compartido. Igualar la referencia en estado sat indica que se
  alcanzó el valor exacto, con la prueba de optimalidad todavía pendiente.

VERIFICACIÓN Y EXPERIMENTOS DE DETALLES DE IMPLEMENTACIÓN (desde verificacion/)
  Estos comandos escriben sobre experimentos/ y resultados/; para conservar los
  archivos de referencia, repetirlos en una copia de la carpeta.
  Se documentan con la sintaxis de Linux. En PowerShell se puede llamar a Python
  como python y poner entre comillas los patrones que recibe correr_experimentos.py.
  gcc -O2 -o dp_exacto dp_exacto.c
  python3 verificar_optimo.py 1 150 2026 resultados/verificacion_parte1.csv
  python3 verificar_optimo.py 2 150 2027 resultados/verificacion_parte2.csv
  python3 generar_experimentos.py experimentos ../datos
  python3 optimos_experimentos.py resultados/optimos_experimentos.csv experimentos/*.dzn
  python3 correr_experimentos.py 1 resultados/ablacion_parte1.csv 1,2,3,4,5,6,7 4 experimentos/exp1_*.dzn
  python3 correr_experimentos.py 2 resultados/ablacion_parte2.csv 1,2,3,4,5,6,7 4 experimentos/exp2_*.dzn
  python3 correr_experimentos.py --limite=600 --hilos=1 1 resultados/desenfreno_600s_parte1.csv 6,7 4 ../datos/Desenfreno2.dzn
  python3 correr_experimentos.py --limite=600 --hilos=1 2 resultados/desenfreno_600s_parte2.csv 6,7 4 ../datos/Desenfreno4.dzn
  python3 optimo_exacto.py 1 ../datos/Desenfreno2.dzn
  python3 optimo_exacto.py 2 ../datos/Desenfreno4.dzn

  Los dos lotes de 600 s se ejecutaron a la vez, uno en cada núcleo.
