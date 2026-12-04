"""Gerador de modelos LP para o Gurobi — duas fases lexicográficas.

Fase 1 (diâmetro mínimo): minimiza D sujeito a atribuição única, capacidade
R por horário, restrições hard (autor, tópico, keynote) e as desigualdades de
diâmetro sobre as arestas soft. Gera um .lp que se resolve com
`gurobi_cl ResultFile=fase1.sol fase1.lp`; o ótimo D* está na linha
"# Objective value = ..." do .sol.

Fase 2 (eficiência máxima com o diâmetro fixo): não precisa de D nem big-M.
Basta proibir que pares soft com peso > D* compartilhem horário; isso fixa
diâmetro <= D*, e como a fase 1 provou que não existe menor, o diâmetro é
exatamente D*. O objetivo é maximizar a soma das variáveis y_k_t, onde y_k_t
vale 1 se o visitante k tem alguma palestra pedida no horário t (o numerador
da eficiência). Gera um .lp que se resolve com
`gurobi_cl ResultFile=fase2.sol fase2.lp`.

Uso (a partir da raiz do repositório):

    # fase 1: diâmetro mínimo
    python guenoche/gerar_lp.py --fase 1 \\
        --palestras guenoche/instancias/instancia1_palestras.xlsx \\
        --visitantes guenoche/instancias/instancia1_visitantes.xlsx \\
        --p 5 --salas 4 --saida fase1.lp

    # fase 2: informe o D* lido da fase 1
    python guenoche/gerar_lp.py --fase 2 --diametro 56 \\
        --palestras guenoche/instancias/instancia1_palestras.xlsx \\
        --visitantes guenoche/instancias/instancia1_visitantes.xlsx \\
        --p 5 --salas 4 --saida fase2.lp

O gerador só usa openpyxl; a licença do Gurobi é necessária apenas para o
`gurobi_cl`.
"""
import argparse
import sys
from collections import defaultdict
from itertools import combinations

try:                                   # importado como pacote (raiz do repositório)
    from .executar_guenoche import ler_palestras, ler_visitantes
except ImportError:                    # executado como script (pasta guenoche/)
    from executar_guenoche import ler_palestras, ler_visitantes


def _num(x):
    """Formata um número sem sufixo .0 quando inteiro (LP prefere coeficientes limpos)."""
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def pares_hard(palestras):
    """Pares que nunca podem ficar no mesmo horário: autor, tópico ou keynote."""
    n = len(palestras)
    hard = set()
    for i in range(n):
        for j in range(i + 1, n):
            if (palestras[i]["autor"] == palestras[j]["autor"]
                    or palestras[i]["topico"] == palestras[j]["topico"]
                    or palestras[i]["keynote"] or palestras[j]["keynote"]):
                hard.add((i, j))
    return hard


def pares_soft(palestras, visitantes, hard):
    """Arestas soft (i, j, peso), sem as hard, com peso = soma das prioridades."""
    n = len(palestras)
    indice = {p["id"]: i for i, p in enumerate(palestras)}
    pesos = defaultdict(int)
    for prioridade, pedidos in visitantes:
        for pid in pedidos:
            if pid not in indice:
                raise ValueError(f"visitante pede a palestra {pid}, que não existe")
        idxs = sorted({indice[pid] for pid in pedidos})
        for a, b in combinations(idxs, 2):
            pesos[(a, b)] += prioridade
    return [(i, j, w) for (i, j), w in sorted(pesos.items())
            if w > 0 and (i, j) not in hard]


def _cabecalho(fase, n, p, salas):
    return [
        f"\\ Fase {fase}: {n} palestras, {p} horarios, {salas} salas",
        "\\ Gerado por guenoche/gerar_lp.py",
    ]


def gerar_fase1(palestras, visitantes, p, salas, caminho):
    """Escreve o .lp que minimiza o diâmetro D e devolve o caminho."""
    n = len(palestras)
    hard = pares_hard(palestras)
    soft = pares_soft(palestras, visitantes, hard)

    linhas = _cabecalho(1, n, p, salas)
    linhas += ["Minimize", " obj: D", "Subject To"]

    for i in range(n):
        termos = " + ".join(f"x_{i + 1}_{t + 1}" for t in range(p))
        linhas.append(f" c_atr_{i + 1}: {termos} = 1")

    for t in range(p):
        termos = " + ".join(f"x_{i + 1}_{t + 1}" for i in range(n))
        linhas.append(f" c_cap_{t + 1}: {termos} <= {salas}")

    for idx, (i, j) in enumerate(sorted(hard), 1):
        for t in range(p):
            linhas.append(f" c_hard_{idx}_{t + 1}: "
                          f"x_{i + 1}_{t + 1} + x_{j + 1}_{t + 1} <= 1")

    for idx, (i, j, w) in enumerate(soft, 1):
        w_str = _num(w)
        for t in range(p):
            linhas.append(
                f" c_diam_{idx}_{t + 1}: D - {w_str} x_{i + 1}_{t + 1} "
                f"- {w_str} x_{j + 1}_{t + 1} >= -{w_str}")

    linhas += ["Bounds", " D >= 0", "Binaries"]
    linhas += [f" x_{i + 1}_{t + 1}" for i in range(n) for t in range(p)]
    linhas += ["End"]

    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas) + "\n")
    return caminho


def gerar_fase2(palestras, visitantes, p, salas, diametro, caminho, tol=1e-9):
    """Escreve o .lp que maximiza a eficiência com diâmetro <= diametro."""
    n = len(palestras)
    m = len(visitantes)
    indice = {p["id"]: i for i, p in enumerate(palestras)}
    hard = pares_hard(palestras)
    soft = pares_soft(palestras, visitantes, hard)
    pedidos = [[indice[pid] for pid in sorted({*peds})] for _, peds in visitantes]

    linhas = _cabecalho(2, n, p, salas)
    ef = [f"y_{k + 1}_{t + 1}" for k in range(m) for t in range(p)]
    linhas += ["Maximize", " obj: " + " + ".join(ef), "Subject To"]

    for i in range(n):
        termos = " + ".join(f"x_{i + 1}_{t + 1}" for t in range(p))
        linhas.append(f" c_atr_{i + 1}: {termos} = 1")

    for t in range(p):
        termos = " + ".join(f"x_{i + 1}_{t + 1}" for i in range(n))
        linhas.append(f" c_cap_{t + 1}: {termos} <= {salas}")

    for idx, (i, j) in enumerate(sorted(hard), 1):
        for t in range(p):
            linhas.append(f" c_hard_{idx}_{t + 1}: "
                          f"x_{i + 1}_{t + 1} + x_{j + 1}_{t + 1} <= 1")

    for idx, (i, j, w) in enumerate(soft, 1):
        if w <= diametro + tol:
            continue
        for t in range(p):
            linhas.append(f" c_corte_{idx}_{t + 1}: "
                          f"x_{i + 1}_{t + 1} + x_{j + 1}_{t + 1} <= 1")

    for k, req in enumerate(pedidos, 1):
        for t in range(p):
            termos = " - ".join(f"x_{i + 1}_{t + 1}" for i in req)
            linhas.append(f" c_ef_{k}_{t + 1}: y_{k}_{t + 1} - {termos} <= 0")

    linhas += ["Binaries"]
    linhas += [f" x_{i + 1}_{t + 1}" for i in range(n) for t in range(p)]
    linhas += ef
    linhas += ["End"]

    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas) + "\n")
    return caminho


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Gera o modelo LP do Gurobi para a fase 1 (diâmetro mínimo) "
                    "ou a fase 2 (eficiência máxima com diâmetro fixo).")
    parser.add_argument("--fase", type=int, choices=(1, 2), required=True,
                        help="1 = minimiza diâmetro; 2 = maximiza eficiência com D*")
    parser.add_argument("--palestras", required=True, help="planilha de palestras (.xlsx)")
    parser.add_argument("--visitantes", required=True, help="planilha de visitantes (.xlsx)")
    parser.add_argument("--p", type=int, default=5, help="número de horários (padrão: 5)")
    parser.add_argument("--salas", type=int, default=4, help="salas por horário (padrão: 4)")
    parser.add_argument("--diametro", type=float,
                        help="D* obtido na fase 1 (obrigatório para --fase 2)")
    parser.add_argument("--saida", help="arquivo .lp de saída (padrão: fase1.lp/fase2.lp)")
    args = parser.parse_args(argv)

    if args.p < 1:
        parser.error("--p deve ser >= 1")
    if args.salas < 1:
        parser.error("--salas deve ser >= 1")
    if args.fase == 2 and args.diametro is None:
        parser.error("--fase 2 exige --diametro (o D* lido do fase1.sol)")

    palestras = ler_palestras(args.palestras)
    visitantes = ler_visitantes(args.visitantes)
    saida = args.saida or f"fase{args.fase}.lp"

    if args.fase == 1:
        gerar_fase1(palestras, visitantes, args.p, args.salas, saida)
        hard = pares_hard(palestras)
        soft = pares_soft(palestras, visitantes, hard)
        print(f"Fase 1 gerada em {saida}")
        print(f"  {len(palestras)} palestras, {args.p} horários, {args.salas} salas")
        print(f"  {len(hard)} pares hard, {len(soft)} pares soft")
        print(f"  resolva com: gurobi_cl ResultFile=fase1.sol MIPGap=0 {saida}")
    else:
        gerar_fase2(palestras, visitantes, args.p, args.salas, args.diametro, saida)
        hard = pares_hard(palestras)
        soft = pares_soft(palestras, visitantes, hard)
        cortados = sum(1 for _, _, w in soft if w > args.diametro + 1e-9)
        print(f"Fase 2 gerada em {saida} (diâmetro fixo {_num(args.diametro)})")
        print(f"  {len(visitantes)} visitantes, {cortados} pares soft proibidos")
        print(f"  resolva com: gurobi_cl ResultFile=fase2.sol MIPGap=0 {saida}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main()
