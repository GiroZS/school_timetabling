# Horários de palestras como partição de grafos

Projeto de Teoria da Computação: escalonamento de palestras de um congresso em
`p` horários com `R` salas simultâneas por horário, modelado como partição de
um grafo valorado (coloração de grafos) e resolvido pelo **algoritmo de
Guénoche**.

- **Vértice** = palestra.
- **Cor** = horário.
- **Conflito hard** = pares que não podem cair no mesmo horário (mesmo autor,
  mesmo tópico, keynote com qualquer outra).
- **Conflito soft** = visitantes que querem ver as duas palestras; o peso é a
  soma das prioridades desses visitantes.
- **Objetivo** = minimizar o diâmetro (o pior conflito soft dentro de um
  horário) e, entre as partições de diâmetro mínimo, maximizar a eficiência
  (quantas palestras pedidas cada visitante consegue ver).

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
| `guenoche/guenoche.py` | Núcleo do algoritmo de Guénoche: teto, enumeração e filtro de diâmetro, com suporte a capacidade por classe, arestas hard e eficiência. |
| `guenoche/executar_guenoche.py` | Leitura das planilhas, matriz de conflitos, validação e CLI. |
| `guenoche/palestras.xlsx` | Planilha de palestras (id, tópico, autor, keynote). |
| `guenoche/instance.xlsx` | Planilha de visitantes (prioridade e palestras pedidas). |
| `modelo.md` | Modelagem completa: definições, algoritmo implementado, formulações de PI e métricas. |
| `problema.md` | Enunciado enxuto do problema: instância, complexidade, algoritmo e métricas. |
| `requirements.txt` | Dependências para executar o código atual. |

## Formato das planilhas

A primeira linha é sempre o cabeçalho.

**`palestras.xlsx`**

| Coluna | Conteúdo |
|---|---|
| 1 | `ID_palestra` (inteiro, único) |
| 2 | `Topico` (inteiro) |
| 3 | `Autor` (inteiro) |
| 4 | `Keynote` (`1` = keynote, `0` = não) |

**`instance.xlsx`** (visitantes)

| Coluna | Conteúdo |
|---|---|
| 1 | Identificador do visitante (vazio = linha ignorada) |
| 2 | Prioridade (quanto maior, mais importante) |
| 3 | Não usada pelo algoritmo |
| 4 | Palestras pedidas, separadas por vírgula (ex.: `1,5,9,12`) |

## Como executar

A partir da raiz do repositório:

```bash
python guenoche/executar_guenoche.py guenoche/palestras.xlsx guenoche/instance.xlsx 5 4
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

### Observação sobre esta instância

Com `p = 5`, as duas keynotes (palestras 1 e 7) ocupam um horário inteiro cada,
restando 3 horários para as outras 10 palestras. Como os tópicos 2 e 4 têm 3
palestras não-keynote cada, cada um dos 3 horários recebe uma palestra desses
tópicos. Isso força um horário com 4 palestras, logo **`R = 4` é o mínimo
viável**. Com `R = 3` não há solução e o script termina com
`Instância infactível: ...`.

## Uso como biblioteca

Tudo pronto a partir das planilhas:

```python
from guenoche.executar_guenoche import resolver

resultado, palestras = resolver(
    "guenoche/palestras.xlsx",
    "guenoche/instance.xlsx",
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

## Algoritmo (resumo)

1. **Teto `s`**: busca dicotômica pelo menor valor para o qual o grafo-teto
   `G_s` (arestas com `d >= s`, mais as hard) admite coloração com até `p`
   cores e capacidade `R`, usando o Dsatur com a modificação de Guénoche.
2. **Enumeração**: arborescência em largura que gera todas as colorações de
   `G_s` com até `p` cores, podando classes cheias.
3. **Filtro de diâmetro**: elimina as partições que não têm diâmetro mínimo.
4. **Desempate**: ordena as partições ótimas pela eficiência dos visitantes.

## Estado atual

Apenas o **Guénoche** está implementado. A formulação de programação inteira
(PI) descrita em `modelo.md` é o **baseline exato** planejado para comparar com
o Guénoche e será resolvida com **Gurobi** (`gurobipy`, que exige licença e por
isso não está no `requirements.txt`).
