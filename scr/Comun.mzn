% =====================================================================
% Proyecto - Programación por Restricciones
% Planificación de los ensayos en una telenovela (problema de optimización, COP)
% Comun.mzn: parte común de Parte1.mzn y Parte2.mzn. No se ejecuta solo: los dos
%            modelos lo incluyen, así que comparten parámetros, variables y restricciones.
% Autores: Brandon Calderón Prieto (2125974), Orlando Alexis Rengifo Mejia (2223878),
%          Santiago Nuñez Ramirez (2225625)
%
% Implementaciones (impl; por defecto 7). Cada una agrega un elemento a la anterior:
%   1 = modelo básico: R1-R4 (orden de las escenas, tiempos, llegada y salida de cada actor)
%   2 = impl 1 + RR1 (la estancia de cada actor es lo que dura lo suyo más lo que espera)
%   3 = impl 2 + RR2 (entre la primera y la última escena de un actor caben todas las suyas)
%   4 = impl 3 + RS1 (ruptura de la simetría de inversión del orden)
%   5 = impl 4 + RS2 (ruptura de la simetría entre escenas idénticas)
%   6 = impl 5 + RD1 (dominancia: las escenas sin actores van al principio)
%   7 = impl 6 + RD2 (dominancia: no se deja un par de escenas vecinas que convenga
%       intercambiar; cada parte la define con su propio criterio)
% Estrategias (strategy; por defecto 4):
%   1 = búsqueda por defecto del solver (sin anotación)
%   2 = cronológica: llena las posiciones de la primera a la última (input_order, indomain_min)
%   3 = first_fail / indomain_min sobre el orden
%   4 = desde los extremos: posiciones 1, n, 2, n-1, ... (input_order, indomain_min)
%   5 = primero las escenas con mayor suma de tarifas de actores que pueden esperar
%   6 = dom_w_deg sobre pos (Gecode); en Chuffed, pasar usar_dom_w_deg=false
%   7 = first_fail / indomain_min sobre el orden, con reinicios de Luby
% Los dos parámetros son opcionales: se cambian con -D, p. ej. -D "impl=1;strategy=3".
% =====================================================================

include "globals.mzn";

% ---------------------------------------------------------------------
% 1. PARÁMETROS (vienen del .dzn, con el formato del enunciado)
% ---------------------------------------------------------------------
enum ACTORES;                              % nombres de los actores, en el orden del .dzn
array[ACTORES, int] of int: Escenas;       % Escenas[a, s] = 1 si el actor a ensaya la escena s;
                                           % la última columna es lo que cobra a por unidad de tiempo
array[int] of int: Duracion;               % Duracion[s] = unidades de tiempo que dura la escena s

% --- Parámetros derivados (se calculan de los datos; NO son variables) ---
int: n = length(Duracion);                 % número de escenas (el .dzn no lo trae)
set of int: ESCENAS    = 1..n;
set of int: POSICIONES = 1..n;
int: T = sum(Duracion);                    % duración total de los ensayos

array[ACTORES] of int: costo = [ a: Escenas[a, n + 1] | a in ACTORES ];
array[ACTORES] of set of ESCENAS: escenasDe = [ a: { s | s in ESCENAS where Escenas[a, s] = 1 } | a in ACTORES ];
array[ACTORES] of int: nEsc   = [ a: card(escenasDe[a]) | a in ACTORES ];
array[ACTORES] of int: propio = [ a: sum(s in escenasDe[a])(Duracion[s]) | a in ACTORES ]; % tiempo en sus escenas
set of ACTORES: ACTIVOS = { a | a in ACTORES where nEsc[a] > 0 };   % actores con al menos una escena

% Instante en que empieza la posición k: suma de las duraciones de las k-1 escenas anteriores.
% Sus cotas son la suma de las k-1 duraciones más cortas y la de las k-1 más largas.
array[1..n] of int: durAsc = sort(Duracion);
array[1..n + 1] of int: tMin = [ sum(j in 1..k - 1)(durAsc[j]) | k in 1..n + 1 ];
array[1..n + 1] of int: tMax = [ sum(j in n - k + 2..n)(durAsc[j]) | k in 1..n + 1 ];

% Escenas idénticas (mismo reparto y misma duración): sig[s] es la siguiente escena idéntica a
% s, en orden de número (0 si no hay).
array[ESCENAS] of int: sig = [ let { set of int: m = { s2 | s2 in s + 1..n where identicas(s, s2) } }
                               in if card(m) = 0 then 0 else min(m) endif | s in ESCENAS ];
test identicas(int: s, int: s2) =
  Duracion[s] = Duracion[s2] /\ forall(a in ACTORES)(Escenas[a, s] = Escenas[a, s2]);

% Escenas sin actores (RD1): van al principio, en orden de número.
set of ESCENAS: VACIAS = { s | s in ESCENAS where forall(a in ACTORES)(Escenas[a, s] = 0) };
int: nVacias = card(VACIAS);
array[1..nVacias] of ESCENAS: vacias = set2array(VACIAS);
% clave[s] define el orden con que se desempata entre soluciones de igual valor (RS1, RD2):
% primero las escenas sin actores y después las demás, cada grupo por número de escena.
array[ESCENAS] of int: clave = [ if s in VACIAS then s else n + s endif | s in ESCENAS ];

% --- Validación de los datos ---
constraint assert(n >= 1 /\ index_set(Duracion) = 1..n,
  "Duracion debe ser un arreglo [d1, ..., dn] con al menos una escena");
constraint assert(index_set_2of2(Escenas) = 1..n + 1,
  "Cada fila de Escenas debe tener n columnas de 0 y 1 más el costo (n = número de duraciones)");
constraint assert(forall(a in ACTORES, s in ESCENAS)(Escenas[a, s] in 0..1),
  "Escenas solo puede tener 0 y 1 en las columnas de las escenas");
constraint assert(forall(a in ACTORES)(costo[a] >= 0), "El costo de cada actor debe ser >= 0");
constraint assert(forall(s in ESCENAS)(Duracion[s] >= 1), "La duración de cada escena debe ser >= 1");

% ---------------------------------------------------------------------
% 2. SELECCIÓN DE LA IMPLEMENTACIÓN (opcional; se pasa con -D "impl=..")
% ---------------------------------------------------------------------
opt int: impl;
int: implF = if occurs(impl) then deopt(impl) else 7 endif;
constraint assert(implF in 1..7, "impl debe estar en 1..7");

% ---------------------------------------------------------------------
% 3. VARIABLES (cada una con el dominio más ajustado que permiten los datos)
% ---------------------------------------------------------------------
array[POSICIONES] of var ESCENAS: orden;   % orden[k] = escena que se ensaya en la posición k
array[ESCENAS] of var POSICIONES: pos;     % pos[s]   = posición en que se ensaya la escena s
% t[k] = instante en que empieza la posición k; t[n+1] = T es el final de los ensayos.
array[1..n + 1] of var int: t = [ let { var tMin[k]..tMax[k]: x } in x | k in 1..n + 1 ];
% primero[a] y ultimo[a] = posiciones de la primera y la última escena del actor a.
% Un actor sin escenas no va al estudio: se fijan primero = 1 y ultimo = 0, de modo que su
% estancia t[1] - t[1] es 0.
array[ACTORES] of var int: primero = [ a: if nEsc[a] > 0 then let { var 1..n - nEsc[a] + 1: x } in x else 1 endif
                                     | a in ACTORES ];
array[ACTORES] of var int: ultimo  = [ a: if nEsc[a] > 0 then let { var nEsc[a]..n: x } in x else 0 endif
                                     | a in ACTORES ];
% estancia[a] = unidades de tiempo que el actor a pasa en el estudio (desde que empieza su
% primera escena hasta que termina la última). Nunca es menor que la duración de sus escenas.
array[ACTORES] of var int: estancia = [ a: if nEsc[a] > 0 then let { var propio[a]..T: x } in x else 0 endif
                                      | a in ACTORES ];
% Costo total que se paga a los actores (en las unidades del .dzn).
int: costoMin = sum(a in ACTORES)(costo[a] * propio[a]);
int: costoMax = sum(a in ACTIVOS)(costo[a] * T);
var costoMin..costoMax: costoTotal;

% ---------------------------------------------------------------------
% 4. RESTRICCIONES DEL PROBLEMA
% ---------------------------------------------------------------------
% R1. Cada escena se ensaya exactamente una vez: orden es una permutación y pos es su inversa.
constraint inverse(orden, pos);

% R2. Las escenas se ensayan una tras otra, sin pausas: cada posición empieza cuando termina
%     la anterior.
constraint t[1] = 0;
constraint forall(k in POSICIONES)(t[k + 1] = t[k] + Duracion[orden[k]]);

% R3. Un actor llega al empezar su primera escena y sale al terminar la última.
constraint forall(a in ACTIVOS)(
  primero[a] = min([ pos[s] | s in escenasDe[a] ]) /\
  ultimo[a]  = max([ pos[s] | s in escenasDe[a] ]));

% R4. La estancia de cada actor va del inicio de su primera escena al final de la última.
constraint forall(a in ACTIVOS)(estancia[a] = t[ultimo[a] + 1] - t[primero[a]]);

% Costo total (lo minimiza Parte1.mzn; Parte2.mzn lo usa como primer criterio).
constraint costoTotal = sum(a in ACTIVOS)(costo[a] * estancia[a]);

% ---------------------------------------------------------------------
% 5. RESTRICCIONES REDUNDANTES (impl >= 2 y >= 3)
% ---------------------------------------------------------------------
% RR1. La estancia de un actor es la duración de sus escenas más la de las escenas ajenas que
%      se ensayan entre su primera y su última escena (mientras espera).
%      bool2int(...) vale 1 si la escena ajena s queda entre la primera y la última de a.
constraint if implF >= 2 then
  forall(a in ACTIVOS)(
    estancia[a] = propio[a] + sum(s in ESCENAS diff escenasDe[a])(
                    Duracion[s] * bool2int(primero[a] < pos[s] /\ pos[s] < ultimo[a])))
  else true endif;

% RR2. Las escenas de un actor ocupan posiciones distintas, así que entre su primera y su
%      última posición hay al menos nEsc[a] posiciones.
constraint if implF >= 3 then
  forall(a in ACTIVOS)(ultimo[a] >= primero[a] + nEsc[a] - 1)
  else true endif;

% ---------------------------------------------------------------------
% 6. RUPTURA DE SIMETRÍAS Y DOMINANCIA (impl >= 4, >= 5 y >= 6)
% ---------------------------------------------------------------------
% Con RD1 (impl 6) las escenas sin actores ocupan las posiciones 1..nVacias, así que la
% inversión de RS1 se aplica solo al resto del orden (posiciones nVacias+1..n).
int: inicioRS1 = if implF >= 6 then nVacias + 1 else 1 endif;

% RS1. Invertir el orden no cambia la estancia de nadie. Se exige que la primera escena (con
%      RD1, la primera con actores) tenga menor clave que la última.
constraint if implF >= 4 /\ inicioRS1 < n then
  clave[orden[inicioRS1]] < clave[orden[n]]
  else true endif;

% RS2. Dos escenas idénticas (mismo reparto y misma duración) son intercambiables: se ensayan
%      en orden de número.
constraint if implF >= 5 then
  forall(s in ESCENAS where sig[s] > 0)(pos[s] < pos[sig[s]])
  else true endif;

% RD1. Una escena sin actores no le cuesta nada a nadie si va al principio: se ponen todas
%      en las primeras posiciones, en orden de número.
constraint if implF >= 6 then
  forall(i in 1..nVacias)(orden[i] = vacias[i])
  else true endif;

% ---------------------------------------------------------------------
% 7. INTERCAMBIO DE ESCENAS VECINAS (para RD2, impl >= 7)
% ---------------------------------------------------------------------
% Si se intercambian las escenas de las posiciones k y k+1, solo cambia quién está en el
% estudio durante esas dos posiciones. Para cada actor a y cada k se definen:
%   L = a tiene una escena antes de k,   R = a tiene una escena después de k+1,
%   iX / iY = a actúa en la escena de la posición k / k+1.
% pX, pY = a está en el estudio durante la posición k / k+1 con el orden actual (x, y);
% qY, qX = a está en el estudio durante la primera / segunda posición si se intercambian (y, x).
% Cada parte usa estos valores para definir su propia RD2.
int: nVec = if implF >= 7 then n - 1 else 0 endif;            % número de pares de posiciones vecinas
set of int: VECINAS = 1..nVec;
array[ACTORES, ESCENAS] of bool: en = array2d(ACTORES, ESCENAS, [ Escenas[a, s] = 1 | a in ACTORES, s in ESCENAS ]);
array[VECINAS, ACTORES] of var bool: vL = array2d(VECINAS, ACTORES, [ nEsc[a] > 0 /\ primero[a] < k | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var bool: vR = array2d(VECINAS, ACTORES, [ nEsc[a] > 0 /\ ultimo[a] > k + 1 | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var bool: iX = array2d(VECINAS, ACTORES, [ en[a, orden[k]] | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var bool: iY = array2d(VECINAS, ACTORES, [ en[a, orden[k + 1]] | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var bool: pX = array2d(VECINAS, ACTORES,
  [ iX[k, a] \/ (vL[k, a] /\ (iY[k, a] \/ vR[k, a])) | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var bool: pY = array2d(VECINAS, ACTORES,
  [ iY[k, a] \/ ((vL[k, a] \/ iX[k, a]) /\ vR[k, a]) | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var bool: qY = array2d(VECINAS, ACTORES,
  [ iY[k, a] \/ (vL[k, a] /\ (iX[k, a] \/ vR[k, a])) | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var bool: qX = array2d(VECINAS, ACTORES,
  [ iX[k, a] \/ ((vL[k, a] \/ iY[k, a]) /\ vR[k, a]) | k in VECINAS, a in ACTORES ]);
array[VECINAS] of var int: dX = [ Duracion[orden[k]] | k in VECINAS ];
array[VECINAS] of var int: dY = [ Duracion[orden[k + 1]] | k in VECINAS ];
% Tiempo que el actor a pasa en el estudio durante las posiciones k y k+1, sin y con intercambio.
array[VECINAS, ACTORES] of var int: tXY = array2d(VECINAS, ACTORES,
  [ dX[k] * bool2int(pX[k, a]) + dY[k] * bool2int(pY[k, a]) | k in VECINAS, a in ACTORES ]);
array[VECINAS, ACTORES] of var int: tYX = array2d(VECINAS, ACTORES,
  [ dY[k] * bool2int(qY[k, a]) + dX[k] * bool2int(qX[k, a]) | k in VECINAS, a in ACTORES ]);
% Costo de esas dos posiciones, sin y con intercambio.
array[VECINAS] of var int: cXY = [ sum(a in ACTIVOS)(costo[a] * tXY[k, a]) | k in VECINAS ];
array[VECINAS] of var int: cYX = [ sum(a in ACTIVOS)(costo[a] * tYX[k, a]) | k in VECINAS ];

% ---------------------------------------------------------------------
% 8. ESTRATEGIAS DE BÚSQUEDA (las usa el solve de cada parte)
% ---------------------------------------------------------------------
opt int: strategy;
int: strategyF = if occurs(strategy) then deopt(strategy) else 4 endif;
constraint assert(strategyF in 1..7, "strategy debe estar en 1..7");

% Chuffed 0.13.2 no admite dom_w_deg. Con false se usa first_fail sobre pos.
opt bool: usar_dom_w_deg;
ann: selectorConflictos = if usar_dom_w_deg default true then dom_w_deg else first_fail endif;

array[1..n] of int: extremos = [ if k mod 2 = 1 then (k + 1) div 2 else n + 1 - k div 2 endif | k in 1..n ];

% Solo pueden esperar los actores que tienen varias escenas propias y alguna ajena.
% sort_by es estable: a igual suma de tarifas, va primero la escena de menor número.
array[ESCENAS] of int: tarifaConEspera =
  [ sum(a in ACTIVOS where 1 < nEsc[a] /\ nEsc[a] < n /\ s in escenasDe[a])(costo[a])
  | s in ESCENAS ];
array[ESCENAS] of int: escenasPrioritarias =
  sort_by([ s | s in ESCENAS ], [ -tarifaConEspera[s] | s in ESCENAS ]);

ann: busqueda =
  if strategyF = 2 then int_search(orden, input_order, indomain_min)
  elseif strategyF = 3 then int_search(orden, first_fail, indomain_min)
  elseif strategyF = 4 then int_search([ orden[extremos[k]] | k in 1..n ], input_order, indomain_min)
  elseif strategyF = 5 then int_search([ pos[s] | s in escenasPrioritarias ], input_order, indomain_min)
  elseif strategyF = 6 then int_search(pos, selectorConflictos, indomain_min)
  % Los límites de fallos de Luby (32, 32, 64, 32, ...) crecen sin cota.
  elseif strategyF = 7 then seq_search([int_search(orden, first_fail, indomain_min), restart_luby(32)])
  else seq_search([]) endif;          % estrategia 1: búsqueda por defecto del solver
