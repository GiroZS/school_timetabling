"""
Algoritmo de Guénoche para a partição de um grafo valorado em p classes de
diâmetro mínimo (Guénoche, 1993), conforme o Capítulo 3 do material do projeto.

Problema
    Dada uma matriz de pesos d[i][j] >= 0 (0 = sem conflito) e um número p de
    classes (slots), encontrar TODAS as partições dos vértices em no máximo p
    classes cujo diâmetro seja mínimo. O diâmetro de uma partição é o maior
    d[i][j] entre dois vértices da mesma classe (0 se nenhuma classe contém um
    conflito).

Etapas (seções do material)
    1. (3.1) Teto s. O grafo-teto G_s mantém só as arestas com d >= s. Se G_s é
       p-colorível, toda p-coloração dele é uma partição de diâmetro < s. O
       valor de s é buscado por bisseção, testando a p-colorabilidade de G_s
       com o Dsatur (com a modificação de Guénoche).
    2. (3.2) Enumeração de todas as p-colorações de G_s por uma arborescência em
       largura, a partir da clique que o Dsatur coloriu com cores distintas.
       Vetores V (nó do grafo), C (cor) e P (predecessor), como no livro.
    3. (3.3) Eliminação das partições de diâmetro não mínimo: enquanto existir
       partição que separe todas as arestas do valor imediatamente inferior ao
       teto, só essas são mantidas e o teto desce a esse valor. Quando nenhuma
       separa todas, as partições restantes têm diâmetro exatamente igual a
       esse valor.

Uso
    from guenoche import guenoche, conflict_weights

    d = conflict_weights(6, [({0, 1, 2}, 2), ({2, 3}, 3), ({3, 4}, 3), ({4, 5, 0}, 5)])
    r = guenoche(d, p=3)
    r.diameter       # 0 (existe coloração que separa todos os conflitos)
    r.partitions     # todas as partições ótimas, em rótulos canônicos
    r.classes(0)     # [[0, 3], [1, 4], [2, 5]]

    # Com p=2 o diâmetro mínimo é 5 e todas as 32 partições empatam; o critério
    # do Guénoche olha só o diâmetro. O desempate é a eficiência (abaixo).

Capacidade por classe (opcional, ex.: R salas por horário)
    As funções aceitam capacity=R, que limita cada classe a no máximo R
    vértices. É uma restrição que a coloração pura não expressa (só o caso
    R = 1 equivale a arestas). A capacidade entra na etapa 1 (oráculo do teto)
    e na etapa 2 (poda da enumeração), e a etapa 3 segue igual. Se nem o grafo
    com só os conflitos de maior peso admitir partição viável, é levantada
    InfeasibleInstance em vez de cair no teto infinito (que ignoraria os
    conflitos). Pares que nunca podem ficar na mesma classe (autores, tópicos,
    keynotes) podem ser passados em hard=[(i, j), ...]; eles entram em todo
    grafo-teto, inclusive no teto infinito.

Eficiência (desempate entre as partições de diâmetro mínimo)
    Cada visitante pede um conjunto de palestras. Ele é atendido em tantos
    pedidos quantos horários distintos aparecem entre as suas palestras (duas palestras no mesmo horário não podem ser usados juntos). Com na_i = número de
    visitantes atendidos em i pedidos e x_i = i / npedidos:

        eficiência = soma_i (x_i * na_i) / nvisitantes

    que equivale à fração média de pedidos atendidos por visitante. npedidos é
    o número de serviços que um visitante pode pedir (por padrão, o maior
    conjunto de serviços entre os visitantes). Basta passar requests, um
    conjunto de serviços por visitante, a guenoche():

    r = guenoche(d, p, requests=pedidos)
    r.partitions[0]       # a partição mais eficiente (r.partitions vem ordenada)
    r.efficiencies[0]     # sua eficiência
    r.most_efficient      # todas as empatadas na maior eficiência

Requer Python >= 3.9. Vértices são numerados de 0 a n-1.
"""
from __future__ import annotations

import math
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import Iterable, Optional, Sequence

Matrix = Sequence[Sequence[float]]

__all__ = [
    "EnumerationLimitExceeded",
    "InfeasibleInstance",
    "DsaturResult",
    "GuenocheResult",
    "conflict_weights",
    "attendance_profile",
    "efficiency",
    "symmetrize_lower",
    "validate_instance",
    "diameter",
    "canonical_labels",
    "ceiling_graph",
    "dsatur",
    "find_ceiling",
    "enumerate_colorings",
    "minimize_diameter",
    "guenoche",
]


class EnumerationLimitExceeded(RuntimeError):
    """A arborescência da etapa 2 passou do limite de nós definido pelo usuário."""


class InfeasibleInstance(ValueError):
    """Não existe partição viável (nem o grafo de conflitos mais esparso é colorível)."""


# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------

def conflict_weights(n: int, resources: Iterable[tuple[Iterable[int], float]]) -> list[list[float]]:
    """Monta a matriz d a partir de recursos.

    Cada recurso é um par (membros, peso w_r). d[i][j] é a soma dos pesos dos
    recursos que contêm i e j (d_ij da Seção 2.2 da modelagem).
    """
    d: list[list[float]] = [[0] * n for _ in range(n)]
    for members, w in resources:
        for a, b in combinations(sorted(set(members)), 2):
            d[a][b] += w
            d[b][a] += w
    return d


def symmetrize_lower(D: Matrix, n: Optional[int] = None) -> list[list[float]]:
    """Converte uma matriz triangular inferior em uma matriz simétrica com diagonal 0.

    É o formato de uma matriz triangular inferior (valores só abaixo da
    diagonal, NaN no resto) e o que guenoche() espera. Só o triângulo
    estritamente inferior é lido; a diagonal e o triângulo superior são
    ignorados. Aceita lista de listas ou array do numpy.

    n, se dado, completa a matriz com vértices sem nenhum conflito (linhas e
    colunas de zeros) até n vértices, útil quando os últimos itens não
    aparecem na planilha.
    """
    m = len(D)
    n = m if n is None else n
    if n < m:
        raise ValueError(f"n={n} é menor que o tamanho da matriz ({m})")
    d: list[list[float]] = [[0] * n for _ in range(n)]
    for i in range(m):
        for j in range(i):
            v = float(D[i][j])
            if v != v:                      # NaN abaixo da diagonal: dado faltando
                raise ValueError(f"valor ausente (NaN) abaixo da diagonal em ({i}, {j})")
            v = int(v) if v.is_integer() else v
            d[i][j] = d[j][i] = v
    return d


def validate_instance(d: Matrix, p: int) -> None:
    if int(p) != p or p < 1:
        raise ValueError("p deve ser um inteiro >= 1")
    n = len(d)
    for i in range(n):
        if len(d[i]) != n:
            raise ValueError("a matriz de pesos deve ser quadrada")
    for i in range(n):
        if d[i][i] != 0:
            raise ValueError("a diagonal da matriz deve ser 0")
        for j in range(i + 1, n):
            if d[i][j] != d[j][i]:
                raise ValueError("a matriz de pesos deve ser simétrica")
            if d[i][j] < 0:
                raise ValueError("os pesos devem ser >= 0")


def diameter(d: Matrix, labels: Sequence[int]) -> float:
    """Maior d[i][j] entre dois vértices da mesma classe (0 se não há)."""
    n = len(labels)
    return max(
        (d[i][j] for i in range(n) for j in range(i + 1, n) if labels[i] == labels[j]),
        default=0,
    )


def canonical_labels(labels: Sequence[int]) -> tuple[int, ...]:
    """Renomeia as classes pela ordem de primeira aparição (0, 1, 2, ...)."""
    relabel: dict[int, int] = {}
    out = []
    for c in labels:
        if c not in relabel:
            relabel[c] = len(relabel)
        out.append(relabel[c])
    return tuple(out)


def _prepare_requests(requests: Iterable[Iterable[int]], n: int, npedidos: Optional[int]):
    """Valida os pedidos (um conjunto de vértices por passageiro) e define npedidos."""
    reqs = [frozenset(r) for r in requests]
    if not reqs:
        raise ValueError("requests está vazio: é preciso ao menos um passageiro")
    for r in reqs:
        if not r:
            raise ValueError("há passageiro sem nenhum serviço")
        if min(r) < 0 or max(r) >= n:
            raise ValueError(f"serviço fora do intervalo 0..{n - 1}")
    maior = max(len(r) for r in reqs)
    if npedidos is None:
        npedidos = maior
    elif npedidos < maior:
        raise ValueError(f"npedidos={npedidos} é menor que o maior pedido ({maior} serviços)")
    return reqs, npedidos


def _attended_total(labels: Sequence[int], reqs: Sequence[frozenset]) -> int:
    """Soma, sobre os passageiros, do nº de pedidos atendidos (horários distintos)."""
    return sum(len({labels[v] for v in r}) for r in reqs)


def attendance_profile(labels: Sequence[int], requests: Iterable[Iterable[int]]) -> dict[int, int]:
    """na_i: quantos passageiros são atendidos em exatamente i pedidos.

    Um passageiro é atendido em tantos pedidos quantos horários (classes)
    distintos aparecem entre os seus serviços.
    """
    reqs, _ = _prepare_requests(requests, len(labels), None)
    return dict(sorted(Counter(len({labels[v] for v in r}) for r in reqs).items()))


def efficiency(labels: Sequence[int], requests: Iterable[Iterable[int]],
               npedidos: Optional[int] = None) -> float:
    """Eficiência de uma partição: soma_i (x_i * na_i) / npassageiros, com x_i = i / npedidos.

    Como soma_i i * na_i é o total de pedidos atendidos, vale
    total / (npedidos * npassageiros): a fração média de pedidos atendidos. É 1
    quando todo passageiro tem todos os seus serviços em horários distintos.
    """
    reqs, npedidos = _prepare_requests(requests, len(labels), npedidos)
    return _attended_total(labels, reqs) / (npedidos * len(reqs))


def ceiling_graph(d: Matrix, s: float,
                  hard_adj: Optional[Sequence[set[int]]] = None) -> list[list[int]]:
    """Listas de adjacência do grafo-teto G_s: arestas com 0 < d >= s.

    hard_adj (opcional) são arestas que entram em G_s qualquer que seja s
    (conflitos que nunca podem ser tolerados). Sem ele, s = inf gera o grafo
    sem arestas.
    """
    n = len(d)
    return [[j for j in range(n)
             if j != i and ((d[i][j] > 0 and d[i][j] >= s)
                            or (hard_adj is not None and j in hard_adj[i]))]
            for i in range(n)]


# ---------------------------------------------------------------------------
# Dsatur (Brélaz) e a modificação de Guénoche
# ---------------------------------------------------------------------------

@dataclass
class DsaturResult:
    order: list[int]    # ordem em que os nós foram coloridos
    color: list[int]    # cor de cada nó (0, 1, ...)
    n_colors: int
    nb_q: int           # NbQ: tamanho da clique inicial (prefixo da ordem com cores todas novas)


def dsatur(adj: Sequence[Sequence[int]], *, modified: bool = True,
           max_colors: Optional[int] = None,
           capacity: Optional[int] = None) -> Optional[DsaturResult]:
    """Coloração sequencial Dsatur.

    Escolha do nó: maior saturação (nº de cores distintas entre os vizinhos);
    empate: maior grau no subgrafo dos nós não coloridos; novo empate: menor
    índice. O primeiro nó é, portanto, um nó de grau máximo.

    Escolha da cor:
      - clássico: a menor cor possível;
      - modificado (Guénoche): entre as cores já existentes e possíveis, a que
        satura o menor número de vizinhos não coloridos ainda insaturados por
        ela; empate: a menor cor. Uma cor nova só é criada se nenhuma existente
        for possível.

    capacity limita o tamanho de cada classe (cor): uma cor já cheia não recebe
    mais nós. Se max_colors for dado e nenhuma coloração viável for encontrada,
    devolve None.
    """
    n = len(adj)
    color = [-1] * n
    sat: list[set[int]] = [set() for _ in range(n)]
    udeg = [len(a) for a in adj]          # grau no subgrafo dos não coloridos
    uncolored = set(range(n))
    order: list[int] = []
    n_colors = 0
    size: list[int] = [0] * n             # tamanho de cada classe

    while uncolored:
        v = max(uncolored, key=lambda u: (len(sat[u]), udeg[u], -u))
        feasible = [c for c in range(n_colors)
                    if c not in sat[v] and (capacity is None or size[c] < capacity)]
        if not feasible:
            if max_colors is not None and n_colors >= max_colors:
                return None
            c = n_colors
            n_colors += 1
        elif modified and len(feasible) > 1:
            def impact(col: int, v: int = v) -> int:
                return sum(1 for w in adj[v] if color[w] < 0 and col not in sat[w])
            c = min(feasible, key=lambda col: (impact(col), col))
        else:
            c = feasible[0]
        color[v] = c
        size[c] += 1
        uncolored.discard(v)
        order.append(v)
        for w in adj[v]:
            if color[w] < 0:
                sat[w].add(c)
                udeg[w] -= 1

    nb_q = 0
    while nb_q < n and color[order[nb_q]] == nb_q:
        nb_q += 1
    return DsaturResult(order, color, n_colors, nb_q)


# ---------------------------------------------------------------------------
# Etapa 1: obtenção do teto s (seção 3.1)
# ---------------------------------------------------------------------------

def find_ceiling(d: Matrix, p: int, *, search: str = "values", modified: bool = True,
                 tol: float = 2, capacity: Optional[int] = None,
                 hard_adj: Optional[Sequence[set[int]]] = None):
    """Procura um teto s tal que G_s seja p-colorável (segundo o Dsatur).

    search="values": bisseção sobre os valores distintos de aresta, que acha o
        menor s p-colorável pelo Dsatur (supondo monotonicidade). É a mesma
        ideia do livro, sem supor pesos inteiros.
    search="book": bisseção literal do livro sobre [dMin, dMax], com
        s = (dMin + dMax) / 2, parando quando dMax - dMin <= tol (o livro usa 2,
        o que pressupõe pesos inteiros). Se G_dMax não for p-colorável, o teto
        passa a ser infinito (G_s sem arestas).

    capacity (opcional) exige que cada cor tenha no máximo capacity vértices.
    hard_adj (opcional) mantém arestas obrigatórias em todo G_s.

    s = inf significa "G_s sem arestas" (ou só com as arestas obrigatórias).
    Devolve (s, adj de G_s, resultado do Dsatur, nº de execuções do Dsatur); o
    resultado do Dsatur pode ser None se ele não achar coloração, caso em que a
    enumeração ainda pode ser feita a partir de outra ordem.
    """
    n = len(d)
    values = sorted({d[i][j] for i in range(n) for j in range(i + 1, n) if d[i][j] > 0})
    cache: dict[float, tuple] = {}

    def attempt(s: float):
        if s not in cache:
            adj = ceiling_graph(d, s, hard_adj)
            cache[s] = (adj, dsatur(adj, modified=modified, max_colors=p,
                                    capacity=capacity))
        return cache[s]

    if search == "values":
        lo, hi = 0, len(values)           # índice len(values) = sentinela s = inf
        while lo < hi:
            mid = (lo + hi) // 2
            if attempt(values[mid])[1] is not None:
                hi = mid
            else:
                lo = mid + 1
        s = values[lo] if lo < len(values) else math.inf
    elif search == "book":
        if not values:
            s = math.inf
        else:
            d_min, d_max = values[0], values[-1]
            for _ in range(64):           # guarda contra tol muito pequeno
                if d_max - d_min <= tol:
                    break
                mid = (d_min + d_max) / 2
                if attempt(mid)[1] is not None:
                    d_max = mid
                else:
                    d_min = mid
            s = d_max
            if attempt(s)[1] is None:
                s = math.inf
    else:
        raise ValueError("search deve ser 'values' ou 'book'")

    adj, res = attempt(s)
    return s, adj, res, len(cache)


# ---------------------------------------------------------------------------
# Etapa 2: enumeração das p-colorações de G_s (seção 3.2)
# ---------------------------------------------------------------------------

def enumerate_colorings(adj: Sequence[Sequence[int]], order: Sequence[int], nb_q: int, p: int,
                        max_nodes: Optional[int] = None, capacity: Optional[int] = None):
    """Enumera todas as colorações de G_s com cores 0..p-1 (arborescência em largura).

    A arborescência começa com a cadeia dos nb_q nós da clique, com cores
    0, 1, ..., nb_q-1. Cada passo toma uma folha, tenta colorir o nó seguinte na
    ordem do Dsatur (Suc) com cada cor não usada por vizinho já colorido (os
    vizinhos são achados subindo pela cadeia de predecessores P) e cria uma
    folha por cor possível. Ao colorir o último nó (Der), a coloração está
    completa.

    capacity (opcional) descarta as cores cuja classe já tem capacity vértices.

    Como no livro, não há quebra de simetria entre as cores que a clique não
    fixa; portanto a mesma partição pode ser produzida mais de uma vez. Devolve
    (partições únicas em rótulos canônicos, nº bruto de colorações geradas).
    """
    n = len(order)
    if n == 0:
        return [()], 1
    if nb_q == n:                          # a clique cobre todos os nós
        col = [0] * n
        for i, u in enumerate(order):
            col[u] = i
        return [canonical_labels(col)], 1

    neigh = [set(a) for a in adj]
    suc = {order[i]: order[i + 1] for i in range(n - 1)}
    der = order[-1]

    V = list(order[:nb_q])                 # nó do grafo
    C = list(range(nb_q))                  # cor desse nó
    P = [i - 1 for i in range(nb_q)]       # predecessor (-1 = raiz)
    seen: set[tuple[int, ...]] = set()
    raw = 0

    i1 = nb_q - 1                          # primeira folha ainda não expandida
    while i1 < len(V):
        v = suc[V[i1]]
        forbidden = [False] * p
        counts = [0] * p                   # tamanho de cada classe na cadeia
        k = i1
        while k != -1:
            counts[C[k]] += 1
            if V[k] in neigh[v]:
                forbidden[C[k]] = True
            k = P[k]
        for c in range(p):
            if forbidden[c]:
                continue
            if capacity is not None and counts[c] >= capacity:
                continue
            if v != der:
                V.append(v)
                C.append(c)
                P.append(i1)
            else:
                col = [0] * n
                col[v] = c
                k = i1
                while k != -1:
                    col[V[k]] = C[k]
                    k = P[k]
                raw += 1
                seen.add(canonical_labels(col))
            if max_nodes is not None and len(V) + len(seen) > max_nodes:
                raise EnumerationLimitExceeded(
                    f"limite de {max_nodes} nós da arborescência excedido")
        i1 += 1
    return sorted(seen), raw


# ---------------------------------------------------------------------------
# Etapa 3: eliminação das partições de diâmetro não mínimo (seção 3.3)
# ---------------------------------------------------------------------------

def minimize_diameter(d: Matrix, partitions: Sequence[tuple[int, ...]], s: float):
    """Reduz as partições (todas de diâmetro < s) às de diâmetro mínimo.

    Seja v o maior valor de aresta menor que s. Uma partição "compatível" separa
    as extremidades de todas as arestas de valor v e, portanto, tem diâmetro
    menor que v. Se existe alguma, só as compatíveis ficam e s passa a ser v.
    Se nenhuma existe, todas têm diâmetro >= v e < s, logo exatamente v, e o
    algoritmo para. Se não há valor de aresta menor que s, o diâmetro é 0.

    Devolve (diâmetro mínimo, partições ótimas, nº de rodadas do filtro).
    """
    n = len(d)
    by_value: dict[float, list[tuple[int, int]]] = defaultdict(list)
    for i in range(n):
        for j in range(i + 1, n):
            if d[i][j] > 0:
                by_value[d[i][j]].append((i, j))
    values = sorted(by_value)

    kept = list(partitions)
    rounds = 0
    while True:
        lower = [v for v in values if v < s]
        if not lower:
            return 0, kept, rounds
        v = lower[-1]
        edges = by_value[v]
        compatible = [q for q in kept if all(q[i] != q[j] for i, j in edges)]
        rounds += 1
        if compatible:
            kept, s = compatible, v
        else:
            return v, kept, rounds


# ---------------------------------------------------------------------------
# Algoritmo completo
# ---------------------------------------------------------------------------

def _retry_with_higher_ceiling(d: Matrix, p: int, s: float, runs: int,
                               modified: bool, max_nodes: Optional[int],
                               capacity: Optional[int],
                               hard_adj: Optional[Sequence[set[int]]] = None):
    """Sobe o teto quando a enumeração em G_s não achou partição viável.

    O Dsatur é heurístico: ele pode declarar p-colorível um G_s que, na
    verdade, não admite coloração com capacity. Nesse caso, relaxar o teto
    (menos arestas) só aumenta o conjunto de partições viáveis. Tenta os
    valores de aresta acima de s, em ordem crescente, e devolve
    (partições, colorações geradas, novo s, execuções do Dsatur).
    """
    n = len(d)
    values = sorted({d[i][j] for i in range(n) for j in range(i + 1, n) if d[i][j] > 0})
    for cand in (v for v in values if v > s):
        adj = ceiling_graph(d, cand, hard_adj)
        ds = dsatur(adj, modified=modified, max_colors=p, capacity=capacity)
        runs += 1
        order, nb_q = (ds.order, ds.nb_q) if ds is not None else (list(range(n)), 1)
        parts, raw = enumerate_colorings(adj, order, nb_q, p, max_nodes,
                                         capacity=capacity)
        if parts:
            return parts, raw, cand, runs
    raise InfeasibleInstance(
        f"nenhuma partição viável em {p} classes de capacidade {capacity} "
        "(o Dsatur não achou coloração em nenhum teto)")


@dataclass
class GuenocheResult:
    diameter: float
    partitions: list[tuple[int, ...]]   # rótulos canônicos; todas as partições ótimas
                                        # (com requests, da mais para a menos eficiente)
    ceiling: float                      # teto s obtido na etapa 1 (inf = grafo-teto sem arestas)
    nb_q: int                           # tamanho da clique inicial
    dsatur_colors: int                  # nº de cores do Dsatur em G_s
    dsatur_runs: int                    # execuções do Dsatur na bisseção
    n_colorings: int                    # colorações geradas na etapa 2 (com duplicatas por permutação de cores)
    n_partitions_enumerated: int        # partições distintas após a etapa 2
    filter_rounds: int                  # rodadas da etapa 3
    t_ceiling: float                    # segundos por etapa
    t_enumeration: float
    t_filter: float
    efficiencies: Optional[list[float]] = None      # alinhada a partitions (só com requests)
    best_profile: Optional[dict[int, int]] = None   # na_i da partição mais eficiente
    t_efficiency: float = 0.0

    @property
    def most_efficient(self) -> list[tuple[int, ...]]:
        """Partições ótimas empatadas na maior eficiência (todas, se não houve requests)."""
        if self.efficiencies is None:
            return list(self.partitions)
        top = self.efficiencies[0]
        return [q for q, e in zip(self.partitions, self.efficiencies) if e == top]

    def classes(self, index: int = 0, base: int = 0) -> list[list[int]]:
        """Classes (listas de vértices) da index-ésima partição ótima.

        base=1 numera os vértices a partir de 1, como nas planilhas (serviço 1..n).
        """
        labels = self.partitions[index]
        out: list[list[int]] = [[] for _ in range(max(labels, default=-1) + 1)]
        for v, c in enumerate(labels):
            out[c].append(v + base)
        return out


def guenoche(d: Matrix, p: int, *, ceiling_search: str = "values", modified_dsatur: bool = True,
             tol: float = 2, max_nodes: Optional[int] = None,
             capacity: Optional[int] = None,
             hard: Optional[Iterable[tuple[int, int]]] = None,
             requests: Optional[Iterable[Iterable[int]]] = None,
             npedidos: Optional[int] = None) -> GuenocheResult:
    """Executa as três etapas e devolve todas as partições de diâmetro mínimo.

    max_nodes limita o tamanho da arborescência da etapa 2 (nós + partições
    distintas); ao passar dele, levanta EnumerationLimitExceeded. Como uma
    partição de n vértices tem no máximo n classes, p é limitado a n.

    capacity (opcional) limita cada classe a no máximo capacity vértices (ex.:
    R salas por horário). Se não existir partição viável, levanta
    InfeasibleInstance.

    hard (opcional): pares (i, j) que nunca podem ficar na mesma classe. São
    mantidos em todo G_s, inclusive quando o teto é infinito, de modo que as
    partições devolvidas sempre os separam (ou InfeasibleInstance é levantada).

    requests (opcional): um conjunto de serviços por passageiro. Com ele, as
    partições ótimas são ordenadas da mais para a menos eficiente (ver
    efficiency); npedidos é o número de serviços que um passageiro pode pedir
    (padrão: o maior conjunto de serviços entre os passageiros).
    """
    validate_instance(d, p)
    n = len(d)
    if capacity is not None:
        if int(capacity) != capacity or capacity < 1:
            raise ValueError("capacity deve ser um inteiro >= 1")
        capacity = int(capacity)
    hard_adj = None
    if hard is not None:
        hard_adj = [set() for _ in range(n)]
        for i, j in hard:
            if i == j:
                raise ValueError("aresta hard de um vértice consigo mesmo")
            hard_adj[i].add(j)
            hard_adj[j].add(i)
    reqs = None
    if requests is not None:
        reqs, npedidos = _prepare_requests(requests, n, npedidos)
    if n == 0:
        return GuenocheResult(0, [()], math.inf, 0, 0, 0, 1, 1, 0, 0.0, 0.0, 0.0)
    p = min(int(p), n)
    if capacity is not None and p * capacity < n:
        raise InfeasibleInstance(
            f"{n} vértices não cabem em {p} classes de capacidade {capacity}")

    t0 = time.perf_counter()
    s, adj, ds, runs = find_ceiling(d, p, search=ceiling_search, modified=modified_dsatur,
                                    tol=tol, capacity=capacity, hard_adj=hard_adj)
    t1 = time.perf_counter()
    order, nb_q = (ds.order, ds.nb_q) if ds is not None else (list(range(n)), 1)
    partitions, raw = enumerate_colorings(adj, order, nb_q, p, max_nodes,
                                          capacity=capacity)
    if not partitions:
        partitions, raw, s, runs = _retry_with_higher_ceiling(
            d, p, s, runs, modified_dsatur, max_nodes, capacity, hard_adj)
    t2 = time.perf_counter()
    diam, best, rounds = minimize_diameter(d, partitions, s)
    t3 = time.perf_counter()

    efficiencies = best_profile = None
    if reqs is not None:
        denom = npedidos * len(reqs)
        scored = sorted((-_attended_total(q, reqs), q) for q in best)   # maior eficiência primeiro
        best = [q for _, q in scored]
        efficiencies = [-total / denom for total, _ in scored]
        best_profile = attendance_profile(best[0], reqs)
    t4 = time.perf_counter()

    return GuenocheResult(
        diameter=diam, partitions=best, ceiling=s, nb_q=ds.nb_q, dsatur_colors=ds.n_colors,
        dsatur_runs=runs, n_colorings=raw, n_partitions_enumerated=len(partitions),
        filter_rounds=rounds, t_ceiling=t1 - t0, t_enumeration=t2 - t1, t_filter=t3 - t2,
        efficiencies=efficiencies, best_profile=best_profile, t_efficiency=t4 - t3,
    )

