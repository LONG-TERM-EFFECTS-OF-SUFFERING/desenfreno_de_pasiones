/* Óptimo exacto de la Parte 2 (y de la Parte 1) por programación dinámica con memoria.
 *
 * Estado: el conjunto Q de escenas ya ensayadas y, para cada actor con un límite que puede
 * cumplirse justo, el tiempo que lleva esperando (solo mientras está en el estudio). Si la
 * siguiente escena es s, están en el estudio los actores de s y los que ya llegaron y aún no
 * terminan; eso depende solo de Q y de s. El valor es costo * peso + tiempo compartido, con
 * peso mayor que cualquier tiempo compartido posible, así que se minimiza el costo y luego el
 * tiempo compartido (orden lexicográfico).
 *
 * Compilar: gcc -O2 -o dp_exacto dp_exacto.c
 * Entrada (la escribe optimo_exacto.py): n m; duraciones; por actor: costo, límite y n ceros o
 * unos; número de pares y los pares (actores numerados desde 0).
 * Salida: "costo compartido orden..." o "INSAT".
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define MAXN 30
#define MAXM 40
static int n, m, np, T, nl;
static int dur[MAXN], costo[MAXM], E[MAXM][MAXN], lim[MAXM], holgura[MAXM], idl[MAXM];
static int pa[MAXM * MAXM], pb[MAXM * MAXM];
static uint64_t A[MAXM], lleno;
static int64_t peso;
static const int64_t INF = INT64_MAX / 4;

typedef struct { uint64_t q, w; int64_t v; int32_t mejor, usado; } Celda;
static Celda *tabla;
static uint64_t cap, ocupadas;

static uint64_t hash(uint64_t q, uint64_t w) {
  uint64_t h = q * 0x9E3779B97F4A7C15ULL ^ (w + 0x632BE59BD9B4E019ULL) * 0xC2B2AE3D27D4EB4FULL;
  return h ^ (h >> 31);
}
static Celda *buscar(uint64_t q, uint64_t w) {
  uint64_t i = hash(q, w) & (cap - 1);
  while (tabla[i].usado && (tabla[i].q != q || tabla[i].w != w)) i = (i + 1) & (cap - 1);
  return &tabla[i];
}

/* Una transición: ensayar s después de Q con esperas w. Devuelve 0 si viola un límite. */
static int paso(uint64_t q, uint64_t w, int s, uint64_t *w2, int64_t *valor) {
  uint64_t q2 = q | (1ULL << s);
  int en[MAXM];
  int64_t c = 0, comp = 0;
  for (int a = 0; a < m; a++) {
    en[a] = E[a][s] || ((A[a] & q) && (A[a] & ~q2 & lleno));
    if (en[a]) c += costo[a];
  }
  *w2 = 0;
  for (int j = 0; j < nl; j++) {
    int a = idl[j];
    int wa = (int)((w >> (8 * j)) & 255);
    if (en[a] && !E[a][s]) wa += dur[s];
    if (wa > holgura[a]) return 0;
    if (!(A[a] & ~q2 & lleno)) wa = 0;          /* ya terminó: su espera no importa más */
    *w2 |= (uint64_t)wa << (8 * j);
  }
  for (int p = 0; p < np; p++) comp += en[pa[p]] && en[pb[p]];
  *valor = (int64_t)dur[s] * (c * peso + comp);
  return 1;
}

static int64_t f(uint64_t q, uint64_t w) {
  if (q == lleno) return 0;
  Celda *c = buscar(q, w);
  if (c->usado) return c->v;
  int64_t mejor = INF;
  int ms = -1;
  for (int s = 0; s < n; s++) {
    if ((q >> s) & 1) continue;
    uint64_t w2;
    int64_t v;
    if (!paso(q, w, s, &w2, &v)) continue;
    int64_t resto = f(q | (1ULL << s), w2);
    if (resto < INF && v + resto < mejor) { mejor = v + resto; ms = s; }
  }
  c = buscar(q, w);                              /* la recursión pudo ocupar la celda */
  c->usado = 1; c->q = q; c->w = w; c->v = mejor; c->mejor = ms;
  if (++ocupadas * 10 > cap * 7) { fprintf(stderr, "tabla llena\n"); exit(2); }
  return mejor;
}

int main(void) {
  if (scanf("%d %d", &n, &m) != 2 || n > MAXN || m > MAXM) return 1;
  for (int s = 0; s < n; s++) { scanf("%d", &dur[s]); T += dur[s]; }
  for (int a = 0; a < m; a++) {
    scanf("%d %d", &costo[a], &lim[a]);
    int propio = 0;
    for (int s = 0; s < n; s++) {
      scanf("%d", &E[a][s]);
      if (E[a][s]) { A[a] |= 1ULL << s; propio += dur[s]; }
    }
    if (A[a] && lim[a] > 0 && lim[a] < T) {      /* límite que puede llegar a cumplirse justo */
      holgura[a] = lim[a] - propio;
      if (holgura[a] < 0) { printf("INSAT\n"); return 0; }
      if (holgura[a] > 255) return 1;
      idl[nl++] = a;
    }
  }
  scanf("%d", &np);
  for (int p = 0; p < np; p++) scanf("%d %d", &pa[p], &pb[p]);
  lleno = (1ULL << n) - 1;
  peso = (int64_t)np * T + 1;
  cap = 1ULL << 25;
  tabla = calloc(cap, sizeof(Celda));
  int64_t v = f(0, 0);
  if (v >= INF) { printf("INSAT\n"); return 0; }
  printf("%lld %lld", (long long)(v / peso), (long long)(v % peso));
  uint64_t q = 0, w = 0;
  while (q != lleno) {
    Celda *c = buscar(q, w);
    int s = c->mejor;
    uint64_t w2;
    int64_t val;
    paso(q, w, s, &w2, &val);
    printf(" %d", s + 1);
    q |= 1ULL << s;
    w = w2;
  }
  printf("\n");
  return 0;
}
