"""Do Excel ao Guénoche.

Lê a planilha de passageiros, monta a matriz de dissimilaridade entre serviços,
roda o algoritmo de Guénoche (guenoche.py) para dividir os serviços em p horários
e, entre as partições de diâmetro mínimo, destaca a mais eficiente.

Uso:
    python3 executar_guenoche.py planilha.xlsx 4          # p = 4 horários
    python3 executar_guenoche.py planilha.xlsx 4 12       # completa até 12 serviços

Colunas da planilha (a linha 1 é cabeçalho):
    coluna 1: identificador do passageiro (vazio = linha ignorada)
    coluna 2: prioridade
    coluna 3: linha (1 a 3; não é usada pelo algoritmo)
    coluna 4: os 4 serviços do passageiro, separados por vírgula (ex.: "1,5,9,12")
"""
import sys

import numpy as np
from openpyxl import load_workbook

from guenoche import guenoche, symmetrize_lower


# ---------------------------------------------------------------------------
# Suas funções (sem alteração)
# ---------------------------------------------------------------------------

def matriz_conflito(caminho):
    """Matriz de potencial de conflito entre serviços (12x12). """
    # wb = workbook (arquivo Excel inteiro), ws = worksheet (aba ativa)
    wb = load_workbook(caminho, read_only=True)
    ws = wb.active

    # Coleta apenas o conjunto de serviços de cada tripulante (sem prioridade)
    tripulantes = []
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0] is None:
            continue
        servicos = set(int(s) for s in str(linha[3]).split(","))
        tripulantes.append(servicos)

    wb.close()

    # Matriz nxn inicializada com NaN; serviços são numerados de 1 a n
    n_servicos = max(s for servicos in tripulantes for s in servicos)
    D = np.full((n_servicos, n_servicos), np.nan)

    # Diagonal: total de tripulantes do serviço i (i = j)
    # Abaixo da diagonal: tamanho da interseção entre os serviços i e j
    for i in range(n_servicos):
        D[i, i] = sum(1 for servicos in tripulantes if (i + 1) in servicos)
        for j in range(i):
            D[i, j] = sum(
                1
                for servicos in tripulantes
                if (i + 1) in servicos and (j + 1) in servicos
            )

    return D


def matriz_dissimilaridade(caminho):
    """Matriz de dissimilaridade entre serviços (12x12)."""
    wb = load_workbook(caminho, read_only=True)
    ws = wb.active
    # Cada tripulante vira uma tupla (prioridade, conjunto de serviços)
    tripulantes = []
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0] is None:
            continue
        prioridade = int(linha[1])
        servicos = set(int(s) for s in str(linha[3]).split(","))
        tripulantes.append((prioridade, servicos))

    wb.close()

    # Matriz nxn inicializada com NaN; serviços são numerados de 1 a n
    n_servicos = max(s for _, servicos in tripulantes for s in servicos)
    D = np.full((n_servicos, n_servicos), np.nan)

    # Apenas abaixo da diagonal: soma das prioridades dos tripulantes
    # presentes simultaneamente nos serviços i e j
    for i in range(1, n_servicos):
        for j in range(i):
            D[i, j] = sum(
                prioridade
                for prioridade, servicos in tripulantes
                if (i + 1) in servicos and (j + 1) in servicos
            )

    return D


# ---------------------------------------------------------------------------
# Ligação com o Guénoche
# ---------------------------------------------------------------------------

def lista_passageiros(caminho):
    """Serviços (numerados a partir de 1) de cada passageiro, na ordem da planilha.

    Mesma leitura das funções acima: coluna 1 vazia = linha ignorada e coluna 4
    com os serviços separados por vírgula.
    """
    wb = load_workbook(caminho, read_only=True)
    ws = wb.active
    passageiros = []
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0] is None:
            continue
        passageiros.append(set(int(s) for s in str(linha[3]).split(",")))
    wb.close()
    return passageiros


def resolver(caminho, p, n_servicos=None, npedidos=None, **opcoes):
    """Planilha -> partições de diâmetro mínimo, da mais para a menos eficiente.

    n_servicos completa a matriz com serviços sem conflito algum, caso os últimos
    não apareçam na planilha. npedidos é o número de serviços que um passageiro
    pode pedir (padrão: o maior número de serviços de um passageiro, 4 na sua
    planilha). As demais opções (ceiling_search, modified_dsatur, tol, max_nodes)
    vão direto para guenoche().
    """
    D = matriz_dissimilaridade(caminho)
    d = symmetrize_lower(D, n_servicos)
    pedidos = [{s - 1 for s in servicos} for servicos in lista_passageiros(caminho)]
    return guenoche(d, p, requests=pedidos, npedidos=npedidos, **opcoes)


def mostrar(r, p, max_particoes=5):
    print(f"Diâmetro mínimo: {r.diameter}")
    print(f"Partições de diâmetro mínimo: {len(r.partitions)}")
    if r.efficiencies is not None:
        print(f"Maior eficiência: {r.efficiencies[0]:.4f} "
              f"({len(r.most_efficient)} partição(ões) empatada(s))")
        perfil = " | ".join(f"{i} serviço(s): {na}" for i, na in r.best_profile.items())
        print(f"Passageiros atendidos na melhor partição -> {perfil}")
    mostradas = min(max_particoes, len(r.partitions))
    print(f"As {mostradas} primeiras (da mais para a menos eficiente):")
    for k in range(mostradas):
        classes = r.classes(k, base=1)
        texto = "  |  ".join("{" + ", ".join(map(str, c)) + "}" for c in classes)
        ef = f"  [eficiência {r.efficiencies[k]:.4f}]" if r.efficiencies is not None else ""
        print(f"  {k + 1}. {texto}{ef}")
    print(f"Teto s = {r.ceiling} | NbQ = {r.nb_q} | colorações geradas = {r.n_colorings}")
    print(f"Tempo: teto {r.t_ceiling:.3f}s, enumeração {r.t_enumeration:.3f}s, "
          f"filtro {r.t_filter:.3f}s, eficiência {r.t_efficiency:.3f}s")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    arquivo, p = sys.argv[1], int(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else None
    mostrar(resolver(arquivo, p, n), p)