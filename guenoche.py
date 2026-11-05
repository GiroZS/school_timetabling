import numpy as np
from openpyxl import load_workbook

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

def main():
    mat_diss = matriz_dissimilaridade("./files/instance.xlsx")
