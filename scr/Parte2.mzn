% =====================================================================
% Proyecto - Programación por Restricciones
% Parte 2: ensayos con disponibilidad de los actores y actores que se quieren evitar (COP)
% Autores: Brandon Calderón Prieto (2125974), Orlando Alexis Rengifo Mejia (2223878),
%          Santiago Nuñez Ramirez (2225625)
% Uso:     minizinc --solver gecode Parte2.mzn datos/Desenfreno4.dzn
%          minizinc --solver gecode -s Parte2.mzn datos/Trivial2.dzn -D "impl=1;strategy=3"
%          (-s imprime las estadísticas; impl y strategy son opcionales, ver Comun.mzn)
% Entrada: los datos de la Parte 1 más Disponibilidad y Evitar, con el formato del enunciado.
% Salida:  el orden de las escenas, el costo y el tiempo compartido, como en Trivial2.dzn.
% Nota:    Disponibilidad mezcla nombres de actores y números; MiniZinc 2.9 lo acepta, pero
%          avisa que convertir implícitamente un actor en número es una función obsoleta.
% =====================================================================

include "Comun.mzn";

% ---------------------------------------------------------------------
% 1. PARÁMETROS NUEVOS
% ---------------------------------------------------------------------
array[ACTORES, 1..2] of int: Disponibilidad;   % fila a: [a, máximo de unidades de tiempo en el estudio]
                                               % (0 = sin límite)
array[int, 1..2] of ACTORES: Evitar;           % cada fila: dos actores que no se llevan bien

set of int: PARES = index_set_1of2(Evitar);
array[ACTORES] of int: limite = [ a: Disponibilidad[a, 2] | a in ACTORES ];
% Cota de la estancia de cada actor: su límite si lo tiene; si no, la duración total.
array[ACTORES] of int: estanciaMax = [ a: if limite[a] > 0 then min(limite[a], T) else T endif | a in ACTORES ];

constraint assert(forall(a in ACTORES)(Disponibilidad[a, 1] = enum2int(a)),
  "Disponibilidad debe tener una fila por actor, en el orden de ACTORES");
constraint assert(forall(a in ACTORES)(limite[a] >= 0),
  "El límite de Disponibilidad debe ser >= 0 (0 = sin límite)");
constraint assert(forall(p in PARES)(Evitar[p, 1] != Evitar[p, 2]),
  "Cada fila de Evitar debe tener dos actores distintos");
% Si un límite es menor que lo que duran las escenas del actor, no hay solución: se avisa y
% el solver lo reporta como UNSATISFIABLE.
constraint forall(a in ACTORES where limite[a] > 0 /\ limite[a] < propio[a])(
  trace("Aviso: \(a) tiene límite \(limite[a]) pero sus escenas duran \(propio[a]); no hay solución\n", true));

% ---------------------------------------------------------------------
% 2. VARIABLES NUEVAS
% ---------------------------------------------------------------------
% compartido[p] = unidades de tiempo que los dos actores del par p están a la vez en el estudio.
% Nunca supera la estancia máxima de ninguno de los dos; si uno no tiene escenas, es 0.
array[PARES] of var int: compartido =
  [ p: let { ACTORES: x = Evitar[p, 1], ACTORES: y = Evitar[p, 2] } in
       if nEsc[x] > 0 /\ nEsc[y] > 0 then let { var 0..min(estanciaMax[x], estanciaMax[y]): v } in v else 0 endif
  | p in PARES ];
int: compartidoMax = sum(p in PARES)(min(estanciaMax[Evitar[p, 1]], estanciaMax[Evitar[p, 2]]));
var 0..compartidoMax: tiempoCompartido;

% ---------------------------------------------------------------------
% 3. RESTRICCIONES NUEVAS
% ---------------------------------------------------------------------
% R5. Disponibilidad: un actor con límite no pasa en el estudio más tiempo que su límite.
constraint forall(a in ACTIVOS where limite[a] > 0)(estancia[a] <= limite[a]);

% R6. Tiempo compartido de cada par: el traslape de sus estancias. Los dos están desde la mayor
%     de sus primeras posiciones hasta la menor de sus últimas; si eso es vacío, la resta es
%     <= 0 y el traslape es 0.
constraint forall(p in PARES)(
  let { ACTORES: x = Evitar[p, 1], ACTORES: y = Evitar[p, 2] } in
  if nEsc[x] > 0 /\ nEsc[y] > 0 then
    compartido[p] = max(0, t[min(ultimo[x], ultimo[y]) + 1] - t[max(primero[x], primero[y])])
  else true endif);
constraint tiempoCompartido = sum(compartido);

% ---------------------------------------------------------------------
% 4. FUNCIÓN OBJETIVO: primero el costo; el tiempo compartido solo desempata
% ---------------------------------------------------------------------
% Como 0 <= tiempoCompartido <= compartidoMax, bajar el costo en 1 siempre vale más que
% cualquier cambio del tiempo compartido: minimizar este número es minimizar el costo y,
% entre los órdenes de costo mínimo, el tiempo compartido (orden lexicográfico).
int: peso = compartidoMax + 1;
constraint assert(costoMax * peso + compartidoMax < 2147483647,
  "La función objetivo no cabe en un entero de 32 bits de Gecode");
var int: objetivo = costoTotal * peso + tiempoCompartido;

% RD2 (impl >= 7). Intercambiar dos escenas vecinas x, y solo cambia quién está en el estudio
% durante esas dos posiciones. Si el orden y, x respeta todos los límites y tiene un valor
% menor del objetivo (o igual, con la escena de menor clave primero), x, y no se deja.
array[LIMITADOS] of ACTORES: limitados = [ a | a in ACTIVOS where limite[a] > 0 ];
set of int: LIMITADOS = 1..card({ a | a in ACTIVOS where limite[a] > 0 });
constraint forall(k in VECINAS)(
  let { var int: oXY = cXY[k] * peso + sum(p in PARES where nEsc[Evitar[p, 1]] > 0 /\ nEsc[Evitar[p, 2]] > 0)(
                         dX[k] * bool2int(pX[k, Evitar[p, 1]] /\ pX[k, Evitar[p, 2]]) +
                         dY[k] * bool2int(pY[k, Evitar[p, 1]] /\ pY[k, Evitar[p, 2]])),
        var int: oYX = cYX[k] * peso + sum(p in PARES where nEsc[Evitar[p, 1]] > 0 /\ nEsc[Evitar[p, 2]] > 0)(
                         dY[k] * bool2int(qY[k, Evitar[p, 1]] /\ qY[k, Evitar[p, 2]]) +
                         dX[k] * bool2int(qX[k, Evitar[p, 1]] /\ qX[k, Evitar[p, 2]])),
        var bool: factibleYX = forall(i in LIMITADOS)(
                         estancia[limitados[i]] - tXY[k, limitados[i]] + tYX[k, limitados[i]] <= limite[limitados[i]]) }
  in not factibleYX \/ oXY < oYX \/ (oXY = oYX /\ clave[orden[k]] < clave[orden[k + 1]]));

solve :: busqueda minimize objetivo;

output [ "Orden de las Escenas: \(orden)\n",
         "Costo: \(costoTotal)\n",
         "Tiempo Compartido: \(tiempoCompartido)\n" ];
