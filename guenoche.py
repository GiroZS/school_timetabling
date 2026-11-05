import numpy as np
from openpyxl import load_workbook


def matriz_dissimilaridade(caminho="files/instance.xlsx"):
    wb = load_workbook(caminho, read_only=True)
    ws = wb.active

    tripulantes = []
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0] is None:
            continue
        prioridade = int(linha[1])
        servicos = set(int(s) for s in str(linha[3]).split(","))
        tripulantes.append((prioridade, servicos))

    wb.close()

    n_servicos = max(s for _, servicos in tripulantes for s in servicos)
    D = np.full((n_servicos, n_servicos), np.nan)

    for i in range(1, n_servicos):
        for j in range(i):
            D[i, j] = sum(
                prioridade
                for prioridade, servicos in tripulantes
                if (i + 1) in servicos and (j + 1) in servicos
            )

    return D
