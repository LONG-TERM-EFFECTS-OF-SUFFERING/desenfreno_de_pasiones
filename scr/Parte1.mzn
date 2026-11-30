% =====================================================================
% Proyecto - Programación por Restricciones
% Parte 1: planificación de los ensayos en una telenovela (COP)
% Autores: Brandon Calderón Prieto (2125974), Orlando Alexis Rengifo Mejia (2223878),
%          Santiago Nuñez Ramirez (2225625)
% Uso:     minizinc --solver gecode Parte1.mzn datos/Desenfreno2.dzn
%          minizinc --solver gecode -s Parte1.mzn datos/Trivial1.dzn -D "impl=1;strategy=3"
%          (-s imprime las estadísticas; impl y strategy son opcionales, ver Comun.mzn)
% Entrada: ACTORES, Escenas y Duracion, con el formato del enunciado.
% Salida:  el orden de las escenas y el costo, como en Trivial1.dzn.
% =====================================================================

include "Comun.mzn";

% RD2 (impl >= 7). Si intercambiar dos escenas vecinas x, y abarata el ensayo, el orden x, y no
% es óptimo; si cuesta lo mismo, se deja primero la de menor clave (ver Comun.mzn).
constraint forall(k in VECINAS)(
  cXY[k] < cYX[k] \/ (cXY[k] = cYX[k] /\ clave[orden[k]] < clave[orden[k + 1]]));

% Función objetivo: minimizar lo que se paga a los actores.
solve :: busqueda minimize costoTotal;

output [ "Orden de las Escenas: \(orden)\n",
         "Costo: \(costoTotal)\n" ];
