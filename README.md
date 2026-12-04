# Horários de palestras como partição de grafos

Instruções para executar o projeto. A modelagem, o algoritmo, as formulações de
programação inteira, as instâncias e as métricas estão em
[`modelo.md`](modelo.md).

## Requisitos

- Python 3.9 ou superior.
- `openpyxl` (única dependência de terceiros).

```bash
pip install -r requirements.txt
```

Opcional: criar um ambiente virtual antes (`.venv/` já está no `.gitignore`).

```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Estrutura do repositório

| Caminho | Descrição |
|---|---|
| `guenoche/guenoche.py` | Núcleo do algoritmo de Guénoche. |
| `guenoche/executar_guenoche.py` | Leitura das planilhas, validação e CLI. |
| `guenoche/gerar_instancias.py` | Gerador determinístico das instâncias `instancia2` e `instancia3`. |
| `guenoche/gerar_lp.py` | Gerador dos modelos LP das duas fases do baseline Gurobi. |
| `guenoche/instancias/` | Planilhas das quatro instâncias (palestras e visitantes). |
| `modelo.md` | Enunciado, modelagem, algoritmo, PI, instâncias e métricas. |
| `requirements.txt` | Dependências para executar o código. |

## Formato das planilhas

A primeira linha é sempre o cabeçalho.

**Palestras**

| Coluna | Conteúdo |
|---|---|
| 1 | `ID_palestra` (inteiro, único) |
| 2 | `Topico` (inteiro) |
| 3 | `Autor` (inteiro) |
| 4 | `Keynote` (`1` = keynote, `0` = não) |

**Visitantes**

| Coluna | Conteúdo |
|---|---|
| 1 | Identificador do visitante (vazio = linha ignorada) |
| 2 | Prioridade (quanto maior, mais importante) |
| 3 | Palestras pedidas, separadas por vírgula (ex.: `1,5,9,12`) |

## Como executar

A partir da raiz do repositório:

```bash
python guenoche/executar_guenoche.py guenoche/instancias/instancia1_palestras.xlsx guenoche/instancias/instancia1_visitantes.xlsx 5 4
```

Os dois últimos argumentos são `p` (horários) e `R` (salas por horário). Sem
argumentos, o script imprime o modo de uso.

### Saída

```text
Diâmetro mínimo: 56
Horários usados: 5 (p = 5) | Salas por horário: 4
Partições de diâmetro mínimo: 24
Maior eficiência: 0.8646 (1 partição(ões) empatada(s))
Visitantes atendidos na melhor partição -> 2 palestra(s): 2 | 3 palestra(s): 22 | 4 palestra(s): 24
(* = palestra keynote, sozinha no horário)

Escala 1  [eficiência 0.8646]:
  Horário 1: {1*} (1 sala(s))
  Horário 2: {2, 8, 9} (3 sala(s))
  Horário 3: {3, 6, 12} (3 sala(s))
  Horário 4: {4, 5, 10, 11} (4 sala(s))
  Horário 5: {7*} (1 sala(s))
```

- `{...}` lista as palestras do horário; `*` marca keynote.
- O número entre parênteses é quantas salas aquele horário usa.
- `Diâmetro mínimo` é o maior peso soft tolerado dentro de um horário.
- `Eficiência` é a fração média das palestras pedidas que os visitantes
  conseguem ver (1.0 = todos veem tudo).
- As escalas são listadas da maior para a menor eficiência.

## Instâncias

As quatro instâncias ficam em `guenoche/instancias/`:

| Instância | Arquivos | n | p | R |
|---|---|---:|---:|---:|
| `instancia1` (original) | `instancia1_palestras.xlsx`, `instancia1_visitantes.xlsx` | 12 | 5 | 4 |
| `instancia2` (`apertada`) | `instancia2_palestras.xlsx`, `instancia2_visitantes.xlsx` | 14 | 5 | 4 |
| `instancia3` (`diametro0`) | `instancia3_palestras.xlsx`, `instancia3_visitantes.xlsx` | 10 | 5 | 3 |
| `instancia4` (`muitas_particoes`) | `instancia4_palestras.xlsx`, `instancia4_visitantes.xlsx` | 12 | 5 | 4 |

Para executar o Guénoche em cada uma:

```bash
python guenoche/executar_guenoche.py guenoche/instancias/instancia1_palestras.xlsx guenoche/instancias/instancia1_visitantes.xlsx 5 4
python guenoche/executar_guenoche.py guenoche/instancias/instancia2_palestras.xlsx guenoche/instancias/instancia2_visitantes.xlsx 5 4
python guenoche/executar_guenoche.py guenoche/instancias/instancia3_palestras.xlsx guenoche/instancias/instancia3_visitantes.xlsx 5 3
python guenoche/executar_guenoche.py guenoche/instancias/instancia4_palestras.xlsx guenoche/instancias/instancia4_visitantes.xlsx 5 4
```

As instâncias `instancia2` e `instancia3` podem ser regeneradas de forma
determinística (semente fixa):

```bash
python guenoche/gerar_instancias.py
```

## Baseline com Gurobi

`guenoche/gerar_lp.py` escreve os modelos LP das duas fases lexicográficas. Só
é preciso `openpyxl` para gerar os arquivos; o `gurobi_cl` (com licença)
resolve. O `gurobipy` não é necessário.

Fase 1, diâmetro mínimo:

```bash
python guenoche/gerar_lp.py --fase 1 \
  --palestras guenoche/instancias/instancia1_palestras.xlsx \
  --visitantes guenoche/instancias/instancia1_visitantes.xlsx \
  --p 5 --salas 4 --saida fase1.lp
gurobi_cl ResultFile=fase1.sol MIPGap=0 fase1.lp
# D* está na linha "# Objective value = ..." de fase1.sol
```

Fase 2, eficiência máxima com `D = D*` (o objetivo é o total de pedidos
atendidos; divida por `npedidos * nvisitantes` para obter a eficiência):

```bash
python guenoche/gerar_lp.py --fase 2 --diametro 56 \
  --palestras guenoche/instancias/instancia1_palestras.xlsx \
  --visitantes guenoche/instancias/instancia1_visitantes.xlsx \
  --p 5 --salas 4 --saida fase2.lp
gurobi_cl ResultFile=fase2.sol MIPGap=0 fase2.lp
```

Para as demais instâncias, troque os arquivos e os parâmetros conforme a tabela
acima. Para `instancia3` (`diametro0`), use `--salas 3` e `--diametro 0`.

### Comparação de tempo (`instancia4`)

```bash
python guenoche/executar_guenoche.py guenoche/instancias/instancia4_palestras.xlsx guenoche/instancias/instancia4_visitantes.xlsx 5 4

python guenoche/gerar_lp.py --fase 1 \
  --palestras guenoche/instancias/instancia4_palestras.xlsx \
  --visitantes guenoche/instancias/instancia4_visitantes.xlsx \
  --p 5 --salas 4 --saida fase1_muitas.lp
gurobi_cl ResultFile=fase1_muitas.sol MIPGap=0 fase1_muitas.lp

python guenoche/gerar_lp.py --fase 2 --diametro 0 \
  --palestras guenoche/instancias/instancia4_palestras.xlsx \
  --visitantes guenoche/instancias/instancia4_visitantes.xlsx \
  --p 5 --salas 4 --saida fase2_muitas.lp
gurobi_cl ResultFile=fase2_muitas.sol MIPGap=0 fase2_muitas.lp
```

## Uso como biblioteca

Tudo pronto a partir das planilhas:

```python
from guenoche.executar_guenoche import resolver

resultado, palestras = resolver(
    "guenoche/instancias/instancia1_palestras.xlsx",
    "guenoche/instancias/instancia1_visitantes.xlsx",
    p=5,
    salas=4,
)
print(resultado.diameter)          # 56
print(resultado.efficiencies[0])   # 0.864583...
print(resultado.classes(0))        # índices das palestras por horário
```

Direto no núcleo, com uma matriz de pesos e os pares hard:

```python
from guenoche.guenoche import guenoche

resultado = guenoche(
    d,                    # matriz simétrica de pesos, diagonal 0
    p=5,
    capacity=4,           # no máximo R vértices por classe
    hard=[(0, 3), (2, 7)],
    requests=[{0, 1, 2, 3}],
)
resultado.partitions   # todas as partições de diâmetro mínimo
resultado.most_efficient
```

`max_nodes=N` limita o tamanho da enumeração e levanta
`EnumerationLimitExceeded` se o limite for ultrapassado. Se não existir partição
viável (por capacidade ou conflitos hard), `guenoche` levanta
`InfeasibleInstance`.

## Referência

Para a definição formal, a prova de complexidade, o algoritmo, as formulações
de PI e a comparação de resultados, consulte [`modelo.md`](modelo.md).
