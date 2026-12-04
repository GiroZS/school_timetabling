"""Gerador determinístico das instâncias de teste em ``guenoche/instancias/``.

Produz duas instâncias didáticas, cada uma com duas planilhas no mesmo formato
lido por ``executar_guenoche.py`` (palestras e visitantes):

``instancia2`` (apertada) — n = 14, p = 5, R = 4
    Duas keynotes (IDs 1 e 14) ocupam um horário inteiro cada. As outras 12
    palestras formam uma grade 3 horários x 4 tópicos, com um autor diferente
    por tópico em cada horário (layout diagonal). Assim cada horário da grade
    cabe exatamente nas 4 salas, com tópico e autor únicos — a instância é
    factível por construção e fica "apertada" no limite de salas.
    Os visitantes pedem 4 palestras distintas, com prioridade 1..10.

``instancia3`` (diâmetro 0) — n = 10, p = 5, R = 3
    Cinco grupos de 2 palestras. Dentro de cada grupo não há conflito; entre
    grupos, todo par de palestras é pedido por um visitante (40 visitantes,
    2 pedidos cada). O grafo de conflitos (hard + soft) é o completo 5-partido
    K_{2,2,2,2,2}, cujo número cromático é 5. Com p = 5 a única partição de
    diâmetro 0 é formada pelos próprios grupos, e todos os visitantes veem
    os dois pedidos (eficiência 1).

O gerador usa ``random.Random(seed)`` com semente fixa, de modo que rodar de
novo produz exatamente as mesmas planilhas.

Uso (a partir da raiz do repositório):

    python guenoche/gerar_instancias.py

    # outro diretório ou semente
    python guenoche/gerar_instancias.py --saida instancias --seed 2026
"""
import argparse
import random
from itertools import combinations
from pathlib import Path

from openpyxl import Workbook

CABECALHO_PALESTRAS = ("ID_palestra", "Topico", "Autor", "Keynote")
CABECALHO_VISITANTES = ("visitantes", "prioridade", "palestras")


# ---------------------------------------------------------------------------
# Instância A: apertada (n=14, p=5, R=4)
# ---------------------------------------------------------------------------

def gerar_apertada(seed=2026):
    """Devolve (palestras, visitantes) da instância apertada.

    palestras: lista de (id, topico, autor, keynote)
    visitantes: lista de (id, prioridade, "id1,id2,...")
    """
    palestras = [
        (1, 5, 5, 1),                  # keynote 1
    ]
    for s in range(3):                 # 3 horários da grade
        for t in range(4):             # 4 tópicos por horário
            pid = 2 + 4 * s + t
            topico = t + 1
            autor = (s + t) % 4 + 1    # diagonal: autores distintos em cada linha
            palestras.append((pid, topico, autor, 0))
    palestras.append((14, 6, 6, 1))    # keynote 14

    ids = [p[0] for p in palestras]
    rng = random.Random(seed)
    visitantes = []
    for k in range(1, 61):             # 60 visitantes
        pedidos = sorted(rng.sample(ids, 4))
        prioridade = rng.randint(1, 10)
        visitantes.append((k, prioridade, ",".join(map(str, pedidos))))
    return palestras, visitantes


# ---------------------------------------------------------------------------
# Instância B: diâmetro 0 (n=10, p=5, R=3)
# ---------------------------------------------------------------------------

def gerar_diametro0(seed=2026):
    """Devolve (palestras, visitantes) da instância de diâmetro 0.

    A semente é aceita por uniformidade da interface, mas a construção é
    determinística e não usa sorteio.
    """
    palestras = []
    for g in range(5):
        base = g + 1
        vizinho = (g + 1) % 5 + 1
        # grupo g: uma palestra de tópico/autor base, outra do vizinho
        palestras.append((2 * g + 1, base, base, 0))
        palestras.append((2 * g + 2, vizinho, vizinho, 0))

    visitantes = []
    k = 1
    for g, h in combinations(range(5), 2):
        grupo_g = (2 * g + 1, 2 * g + 2)
        grupo_h = (2 * h + 1, 2 * h + 2)
        for u in grupo_g:              # as 4 combinações entre os dois grupos
            for v in grupo_h:
                prioridade = (k - 1) % 3 + 1   # prioridade cíclica 1..3
                visitantes.append((k, prioridade, f"{u},{v}"))
                k += 1
    return palestras, visitantes


# ---------------------------------------------------------------------------
# Escrita das planilhas
# ---------------------------------------------------------------------------

def _escrever_palestras(caminho, palestras):
    wb = Workbook()
    ws = wb.active
    ws.title = "palestras"
    ws.append(CABECALHO_PALESTRAS)
    for linha in palestras:
        ws.append(linha)
    wb.save(caminho)
    wb.close()


def _escrever_visitantes(caminho, visitantes):
    wb = Workbook()
    ws = wb.active
    ws.title = "visitantes"
    ws.append(CABECALHO_VISITANTES)
    for linha in visitantes:
        ws.append(linha)
    wb.save(caminho)
    wb.close()


def gerar(saida, seed=2026):
    """Gera as quatro planilhas em ``saida`` e imprime um resumo."""
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)

    instancias = {
        "instancia2": gerar_apertada(seed),
        "instancia3": gerar_diametro0(seed),
    }

    for nome, (palestras, visitantes) in instancias.items():
        _escrever_palestras(saida / f"{nome}_palestras.xlsx", palestras)
        _escrever_visitantes(saida / f"{nome}_visitantes.xlsx", visitantes)
        topicos = len({p[1] for p in palestras})
        autores = len({p[2] for p in palestras})
        keynotes = sum(p[3] for p in palestras)
        print(f"{nome}: {len(palestras)} palestras "
              f"({keynotes} keynotes, {topicos} tópicos, {autores} autores), "
              f"{len(visitantes)} visitantes")
        for sufixo in ("palestras", "visitantes"):
            print(f"  {saida / f'{nome}_{sufixo}.xlsx'}")

    return instancias


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Gera as instâncias de teste instancia2 (apertada) e "
                    "instancia3 (diâmetro 0).")
    parser.add_argument(
        "--saida",
        default=str(Path(__file__).resolve().parent / "instancias"),
        help="diretório de saída (padrão: guenoche/instancias)")
    parser.add_argument("--seed", type=int, default=2026,
                        help="semente dos sorteios da instância apertada (padrão: 2026)")
    args = parser.parse_args(argv)
    gerar(args.saida, args.seed)


if __name__ == "__main__":
    main()
