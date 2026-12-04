"""Do Excel ao Guénoche — versão palestras.

Lê a planilha de palestras (ID, tópico, autor, keynote) e a planilha de
visitantes (quem quer ver quais palestras), monta a matriz de conflitos e roda
o algoritmo de Guénoche (guenoche.py) para distribuir as palestras em p
horários com R salas simultâneas por horário.

Restrições duras (mesmo autor, mesmo tópico e keynote viram arestas hard, que
o Guénoche mantém em todo grafo-teto; o limite de salas vira capacidade por
classe):
    - toda palestra é alocada exatamente uma vez;
    - no máximo R palestras por horário (capacidade de salas);
    - um autor não apresenta duas palestras no mesmo horário;
    - um tópico não aparece duas vezes no mesmo horário;
    - uma palestra keynote fica sozinha no seu horário.

Conflito soft (peso = soma das prioridades dos visitantes que pedem as duas
palestras): é o que o diâmetro de Guénoche minimiza. Entre as partições de
diâmetro mínimo, a mais eficiente (visitantes que conseguem ver o maior número
de palestras pedidas) vem primeiro.

Uso:
    python executar_guenoche.py palestras.xlsx visitantes.xlsx 5 4

Colunas da planilha de palestras (linha 1 = cabeçalho):
    1: ID_palestra    2: Tópico    3: Autor    4: Keynote (1 = sim, 0 = não)
Colunas da planilha de visitantes (linha 1 = cabeçalho):
    1: identificador do visitante (vazio = linha ignorada)
    2: prioridade
    3: palestras pedidas, separadas por vírgula (ex.: "1,5,9,12")
"""
import sys

from openpyxl import load_workbook

try:                                   # importado como pacote (raiz do repositório)
    from .guenoche import InfeasibleInstance, guenoche
except ImportError:                    # executado como script (pasta guenoche/)
    from guenoche import InfeasibleInstance, guenoche


# ---------------------------------------------------------------------------
# Leitura das planilhas
# ---------------------------------------------------------------------------

def ler_palestras(caminho):
    """Lista de palestras: dicts com id, topico, autor e keynote."""
    wb = load_workbook(caminho, read_only=True)
    ws = wb.active
    palestras = []
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0] is None:
            continue
        palestras.append({
            "id": int(linha[0]),
            "topico": int(linha[1]),
            "autor": int(linha[2]),
            "keynote": bool(linha[3]),
        })
    wb.close()
    if not palestras:
        raise ValueError(f"{caminho}: nenhuma palestra encontrada")
    ids = [p["id"] for p in palestras]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{caminho}: há IDs de palestra repetidos")
    return palestras


def ler_visitantes(caminho):
    """Lista de visitantes: (prioridade, conjunto de IDs de palestras pedidas)."""
    wb = load_workbook(caminho, read_only=True)
    ws = wb.active
    visitantes = []
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0] is None:
            continue
        texto = linha[2]
        pedidos = ({int(s) for s in str(texto).split(",") if s.strip()}
                   if texto is not None else set())
        if not pedidos:
            raise ValueError(f"{caminho}: visitante {linha[0]} não pediu nenhuma palestra")
        visitantes.append((int(linha[1]), pedidos))
    wb.close()
    if not visitantes:
        raise ValueError(f"{caminho}: nenhum visitante encontrado")
    return visitantes


# ---------------------------------------------------------------------------
# Matriz de conflitos
# ---------------------------------------------------------------------------

def matriz_palestras(palestras, visitantes):
    """Matriz de conflitos d e a lista de pares hard entre palestras.

    d[i][j] = M (hard) se i e j têm o mesmo autor, o mesmo tópico, ou se uma
    delas é keynote; caso contrário, a soma das prioridades dos visitantes que
    pedem as duas palestras. Os mesmos pares hard vão para o Guénoche, que os
    mantém em todo grafo-teto.

    M = 1 + soma de todas as prioridades, para ser maior que qualquer peso soft.
    """
    n = len(palestras)
    indice = {p["id"]: i for i, p in enumerate(palestras)}
    for prioridade, pedidos in visitantes:
        for pid in pedidos:
            if pid not in indice:
                raise ValueError(f"visitante pede a palestra {pid}, que não existe")
    M = 1 + sum(prioridade for prioridade, _ in visitantes)

    d = [[0] * n for _ in range(n)]

    # Soft: prioridades dos visitantes que pedem as duas palestras.
    for prioridade, pedidos in visitantes:
        idxs = sorted({indice[pid] for pid in pedidos})
        for a in range(len(idxs)):
            for b in range(a + 1, len(idxs)):
                i, j = idxs[a], idxs[b]
                d[i][j] += prioridade
                d[j][i] += prioridade

    # Hard: mesmo autor, mesmo tópico, keynote com qualquer outra.
    hard = []
    for i in range(n):
        for j in range(i + 1, n):
            if (palestras[i]["autor"] == palestras[j]["autor"]
                    or palestras[i]["topico"] == palestras[j]["topico"]
                    or palestras[i]["keynote"] or palestras[j]["keynote"]):
                d[i][j] = d[j][i] = M
                hard.append((i, j))

    return d, hard


# ---------------------------------------------------------------------------
# Ligação com o Guénoche
# ---------------------------------------------------------------------------

def resolver(caminho_palestras, caminho_visitantes, p=5, salas=4,
             npedidos=None, **opcoes):
    """Planilhas -> partições de diâmetro mínimo, da mais para a menos eficiente.

    p é o número de horários e salas é o número de salas simultâneas (R, a
    capacidade de cada horário). npedidos é o número de palestras que um
    visitante pode pedir (padrão: o maior conjunto pedido). As demais opções
    (ceiling_search, modified_dsatur, tol, max_nodes) vão direto para guenoche().

    Devolve (resultado, lista de palestras); o índice i das partições
    corresponde a palestras[i].
    """
    palestras = ler_palestras(caminho_palestras)
    visitantes = ler_visitantes(caminho_visitantes)
    d, hard = matriz_palestras(palestras, visitantes)
    indice = {p["id"]: i for i, p in enumerate(palestras)}
    pedidos = [{indice[pid] for pid in peds} for _, peds in visitantes]
    r = guenoche(d, p, capacity=salas, hard=hard, requests=pedidos,
                 npedidos=npedidos, **opcoes)
    return r, palestras


# ---------------------------------------------------------------------------
# Validação e apresentação
# ---------------------------------------------------------------------------

def validar(r, palestras, salas):
    """Confere as restrições duras em todas as partições; devolve lista de erros."""
    erros = []
    n = len(palestras)
    for k, q in enumerate(r.partitions):
        classes = {}
        for v, c in enumerate(q):
            classes.setdefault(c, []).append(v)
        if len(q) != n:
            erros.append(f"partição {k + 1}: {len(q)} palestras alocadas (esperado {n})")
        for c, membros in classes.items():
            if len(membros) > salas:
                erros.append(f"partição {k + 1}, horário {c}: "
                             f"{len(membros)} palestras > {salas} salas")
            if any(palestras[v]["keynote"] for v in membros) and len(membros) > 1:
                erros.append(f"partição {k + 1}, horário {c}: keynote acompanhada")
            autores = [palestras[v]["autor"] for v in membros]
            if len(autores) != len(set(autores)):
                erros.append(f"partição {k + 1}, horário {c}: autor repetido")
            topicos = [palestras[v]["topico"] for v in membros]
            if len(topicos) != len(set(topicos)):
                erros.append(f"partição {k + 1}, horário {c}: tópico repetido")
    return erros


def _texto_slot(membros, palestras):
    itens = []
    for v in sorted(membros, key=lambda i: palestras[i]["id"]):
        marca = "*" if palestras[v]["keynote"] else ""
        itens.append(f"{palestras[v]['id']}{marca}")
    return "{" + ", ".join(itens) + "}"


def mostrar(r, palestras, p, salas, max_particoes=5):
    usados = max(r.partitions[0]) + 1 if r.partitions else 0
    print(f"Diâmetro mínimo: {r.diameter}")
    print(f"Horários usados: {usados} (p = {p}) | Salas por horário: {salas}")
    print(f"Partições de diâmetro mínimo: {len(r.partitions)}")
    if r.efficiencies is not None:
        print(f"Maior eficiência: {r.efficiencies[0]:.4f} "
              f"({len(r.most_efficient)} partição(ões) empatada(s))")
        perfil = " | ".join(f"{i} palestra(s): {na}"
                            for i, na in r.best_profile.items())
        print(f"Visitantes atendidos na melhor partição -> {perfil}")
    print("(* = palestra keynote, sozinha no horário)")

    mostradas = min(max_particoes, len(r.partitions))
    for k in range(mostradas):
        classes = r.classes(k)
        ef = f"  [eficiência {r.efficiencies[k]:.4f}]" if r.efficiencies else ""
        print(f"\nEscala {k + 1}{ef}:")
        for c, membros in enumerate(classes):
            print(f"  Horário {c + 1}: {_texto_slot(membros, palestras)} "
                  f"({len(membros)} sala(s))")

    print(f"\nTeto s = {r.ceiling} | NbQ = {r.nb_q} | "
          f"colorações geradas = {r.n_colorings}")
    print(f"Tempo: teto {r.t_ceiling:.3f}s, enumeração {r.t_enumeration:.3f}s, "
          f"filtro {r.t_filter:.3f}s, eficiência {r.t_efficiency:.3f}s")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) < 5:
        sys.exit(__doc__)

    arquivo_palestras = sys.argv[1]
    arquivo_visitantes = sys.argv[2]
    p = int(sys.argv[3])
    salas = int(sys.argv[4])

    try:
        resultado, palestras = resolver(arquivo_palestras, arquivo_visitantes, p, salas)
    except InfeasibleInstance as erro:
        sys.exit(f"Instância infactível: {erro}")

    erros = validar(resultado, palestras, salas)
    if erros:
        print("ATENÇÃO — restrições violadas:")
        for erro in erros:
            print(f"  - {erro}")
        print()

    mostrar(resultado, palestras, p, salas)
