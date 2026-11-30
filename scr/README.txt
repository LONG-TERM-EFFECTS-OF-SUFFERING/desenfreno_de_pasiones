PROYECTO - PROGRAMACIÓN POR RESTRICCIONES
Planificación de los ensayos en una telenovela (problema de optimización)

INTEGRANTES
  Brandon Calderón Prieto (2125974)
  Orlando Alexis Rengifo Mejia (2223878)
  Santiago Nuñez Ramirez (2225625)

REQUISITOS
  MiniZinc 2.9 o superior (paquete completo, que incluye Gecode y Chuffed).
  Probado con MiniZinc 2.9.3 y Gecode 6.3.0.
  La carpeta verificacion/ usa además Python 3 con numpy, y gcc para dp_exacto.c.

ARCHIVOS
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
  tests/                     [Persona B] Instancias de prueba.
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

CÓMO EJECUTAR LOS MODELOS
  Los comandos se ejecutan desde esta carpeta. Los modelos tienen dos parámetros de
  experimentación, opcionales, que se pasan con -D:
    impl      = qué implementación de las restricciones usar (por defecto 7)
    strategy  = qué estrategia de búsqueda usar (por defecto 4)

  minizinc --solver gecode Parte1.mzn datos/Trivial1.dzn
  minizinc --solver gecode Parte2.mzn datos/Trivial2.dzn
  minizinc --solver gecode -s -i --time-limit 60000 Parte1.mzn datos/Desenfreno2.dzn -D "impl=7;strategy=4"

  -s imprime las estadísticas (nodes, failures, peakDepth, solveTime, flatTime).
  -i imprime cada solución que mejora a la anterior; sin -i solo se imprime la mejor.
  "----------" termina cada solución; solo "==========" al final indica que el solver
  terminó y demostró que la última es óptima.
  --time-limit 60000 detiene la búsqueda a los 60 s; Gecode no demuestra el óptimo de
  Desenfreno en 60 s (con impl 7 lo demuestra en unos 90 s).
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

  Formato de datos (el del enunciado):
    ACTORES        enumeración con los nombres de los actores;
    Escenas        una fila por actor: un 0 o un 1 por escena y, al final, lo que cobra el
                   actor por unidad de tiempo;
    Duracion       la duración de cada escena;
    Disponibilidad (Parte 2) una fila por actor, en el orden de ACTORES: el actor y su máximo
                   de unidades de tiempo en el estudio (0 = sin límite);
    Evitar         (Parte 2) una fila por par de actores que conviene que coincidan lo menos
                   posible; puede estar vacío: Evitar = [||];

CÓMO REPETIR LA VERIFICACIÓN Y LOS EXPERIMENTOS (desde verificacion/)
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

  Las dos corridas de 600 s se hicieron a la vez, una en cada núcleo. correr_experimentos.py
  usa por defecto 60 s por corrida y dos corridas a la vez; registra el estado (optimo, sat,
  insat o timeout), el costo y el tiempo compartido de la última solución, los tiempos de
  compilación y de búsqueda, y los nodos, fallos y profundidad. Los tiempos, y los nodos y
  el costo de las corridas que llegan al límite, dependen del equipo.
