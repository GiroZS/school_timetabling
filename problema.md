# O problema de horários de palestras em um congresso

Enunciado do problema resolvido neste repositório. A modelagem completa, as
formulações de programação inteira e as métricas estão em `modelo.md`.

---

## 1. Contexto

Um congresso tem `n` palestras e quer distribuí-las em `p` horários, com `R`
salas simultâneas por horário. Cada palestra tem um autor, um tópico e pode ser
uma **keynote**. Os visitantes pedem as palestras que querem assistir.

O problema é uma **coloração de grafos**: palestras são vértices, horários são
cores e os conflitos são arestas.

| School timetabling | Congresso |
|---|---|
| Aula / disciplina | Palestra (o vértice) |
| Horário (cor) | Horário do congresso; são `p` |
| Sala | Sala simultânea; são `R` por horário |
| Aluno | Visitante |
| Disciplinas que o aluno cursa | Palestras que o visitante quer ver |
| Prioridade do aluno | Prioridade do visitante |
| Professor não pode dar duas aulas no mesmo horário | Autor não apresenta duas palestras no mesmo horário |
| Turma não pode ter duas aulas no mesmo horário | Tópico não aparece duas vezes no mesmo horário |

---

## 2. Formato da instância

Duas planilhas Excel; a linha 1 é cabeçalho.

**Palestras** (`guenoche/palestras.xlsx`):

| Coluna | Conteúdo |
|---|---|
| 1 | `ID_palestra` (inteiro, único) |
| 2 | `Topico` (inteiro) |
| 3 | `Autor` (inteiro) |
| 4 | `Keynote` (`1` = sim, `0` = não) |

**Visitantes** (`guenoche/instance.xlsx`):

| Coluna | Conteúdo |
|---|---|
| 1 | Identificador do visitante (linha vazia é ignorada) |
| 2 | Prioridade (quanto maior, mais importante) |
| 3 | Não usada pelo algoritmo |
| 4 | Palestras pedidas, separadas por vírgula (ex.: `1,5,9,12`) |

---

## 3. Dados e restrições

- **P**: palestras, `n = |P|`.
- **a(i)**, **τ(i)**, **κ(i) ∈ {0, 1}**: autor, tópico e indicador de keynote da
  palestra `i`.
- **K**: visitantes, `m = |K|`; **Q_k ⊆ P** são as palestras pedidas por `k` e
  **π_k > 0** é a sua prioridade.
- **p**: horários; **R**: salas por horário.
- **npedidos**: palestras que um visitante pode pedir (4 nas planilhas).

### 3.1 Restrições duras

1. Toda palestra é alocada em exatamente um horário.
2. Cada horário tem no máximo `R` palestras.
3. Um autor não aparece duas vezes no mesmo horário.
4. Um tópico não aparece duas vezes no mesmo horário.
5. Uma keynote não compartilha o horário com nenhuma outra palestra.

### 3.2 Conflito soft

Se um visitante pede duas palestras no mesmo horário, ele só consegue ver uma.
O peso do conflito entre `i` e `j` é

**d_ij = Σ_{k : i, j ∈ Q_k} π_k**, com `d_ij = 0` se nenhum visitante pede as
duas.

---

## 4. Partição, diâmetro e eficiência

Uma partição `P` atribui cada palestra a um horário. Duas métricas avaliam a
escala:

**Diâmetro:** o maior `d_ij` entre palestras da mesma classe (0 se nenhuma
classe contém conflito soft). Mede o pior conflito tolerado.

**Eficiência:** o visitante `k` é atendido em `a_k(P)` palestras, o número de
horários distintos ocupados por `Q_k`. Com `na_i` = visitantes atendidos em
exatamente `i` palestras e `x_i = i / npedidos`:

**Eficiência(P) = (Σ_i x_i · na_i) / m = (1/m) · Σ_k a_k(P) / npedidos.**

A eficiência vale 1 se e somente se o diâmetro é 0 (com todos os visitantes
pedindo `npedidos` palestras): todo visitante vê tudo o que pediu.

### O problema a resolver

Dado `p`, encontrar as partições viáveis em até `p` horários de **diâmetro
mínimo** e, entre elas, a de **maior eficiência**. Com capacidade e keynotes,
o menor `p` viável não é simplesmente o número cromático: a capacidade e a
exclusividade das keynotes também restringem a escala.

---

## 5. Complexidade

Decidir se existe escala viável de diâmetro 0 com `p` horários é NP-completo.

**Prova (redução da `p`-coloração):** dado um grafo `G = (V, E)`, crie uma
palestra para cada vértice, dê a todas autores e tópicos distintos e marque
todas como não-keynote. Para cada aresta `{u, v} ∈ E`, crie um visitante de
prioridade 1 que pede exatamente as palestras `u` e `v`. Escolha `R ≥ n` e
`npedidos = 2`. Então `d_uv > 0` se e somente se `{u, v} ∈ E`, e:

- se `G` é `p`-colorível, as cores dão uma escala com diâmetro 0;
- se existe escala com diâmetro 0, cada aresta tem extremidades em horários
  diferentes, ou seja, os horários são uma `p`-coloração de `G`.

Logo, diâmetro 0 com `p` horários existe se e somente se `G` é `p`-colorível.
Como `p`-coloração é NP-completo para `p ≥ 3`, o problema é NP-difícil; e
verificar uma escala é polinomial, logo está em NP.

A capacidade `R` acrescenta uma estrutura de empacotamento e as restrições de
autor/tópico/keynote são restrições adicionais de coloração.

---

## 6. O algoritmo de Guénoche implementado

Implementação em `guenoche/guenoche.py`, com leitura de planilhas e CLI em
`guenoche/executar_guenoche.py`.

**Entrada:** matriz de pesos `d`, número de horários `p`, capacidade
`capacity = R`, pares hard `hard=[(i, j), ...]` e, opcionalmente, os pedidos dos
visitantes (`requests`) para o desempate por eficiência.

**Saída:** todas as partições viáveis em até `p` classes de diâmetro mínimo,
ordenadas da maior para a menor eficiência.

| Etapa | O que faz | Natureza |
|---|---|---|
| 1 | Acha um teto `s` para o qual o grafo-teto `G_s` admite coloração com `p` cores e capacidade `R` | Heurística (Dsatur) |
| 2 | Enumera todas as colorações viáveis de `G_s` | Exata, exponencial |
| 3 | Elimina as partições que não têm diâmetro mínimo | Exata |

### 6.1 Grafo-teto

`G_s` mantém as arestas soft com `d_ij ≥ s` e **todas** as arestas hard (mesmo
autor, mesmo tópico, keynote com qualquer outra). As hard são passadas
explicitamente em `hard`, de modo que nunca são "apagadas" quando o teto sobe.
Elas recebem peso `M = 1 + Σ_k π_k`, maior que qualquer peso soft.

A capacidade `R` não é uma aresta: é uma restrição de tamanho de classe,
tratada no oráculo de viabilidade e na enumeração.

### 6.2 Etapa 1: teto `s`

Busca dicotômica sobre os valores distintos de aresta (ou sobre
`[dMin, dMax]`, com a opção `ceiling_search="book"`). Para cada `s`, o Dsatur
com a modificação de Guénoche tenta colorir `G_s` com até `p` cores, sem passar
de `R` vértices por cor. Se conseguir, o teto desce; senão, sobe.

### 6.3 Etapa 2: enumeração

Arborescência em largura a partir da clique inicial que o Dsatur coloriu com
cores distintas. Cada folha é uma coloração de `G_s`; classes cheias são
podadas. As partições são guardadas sem duplicatas, em rótulos canônicos.
`max_nodes` limita a enumeração (`EnumerationLimitExceeded`).

### 6.4 Etapa 3: filtro de diâmetro

Desce pelos valores de aresta abaixo do teto: se alguma partição separa todas
as arestas do valor corrente, só essas ficam; quando nenhuma separa, o diâmetro
mínimo é esse valor.

### 6.5 Desempate e infactibilidade

- Com `requests`, as partições ótimas são ordenadas por eficiência;
  `most_efficient` devolve as empatadas no topo.
- Se não existir partição viável (capacidade ou hard), `guenoche` levanta
  `InfeasibleInstance`. Se o Dsatur subestimar o teto, a implementação sobe o
  teto e reenumera antes de desistir.

### 6.6 Execução

```bash
python guenoche/executar_guenoche.py guenoche/palestras.xlsx guenoche/instance.xlsx 5 4
```

Os argumentos finais são `p` e `R`. Na instância fornecida, `p = 5` e `R = 4`
produzem 24 partições de diâmetro mínimo 56; a mais eficiente tem eficiência
0.8646. Com `R = 3` não há solução.

---

## 7. Métricas de avaliação

- **Qualidade:** diâmetro, eficiência e perfil `na_i`; comparação com o ótimo da
  PI.
- **Tempo:** total e por etapa do Guénoche (teto, enumeração, filtro,
  eficiência) e tempo da PI.
- **Específicas do Guénoche:** colorações geradas, teto `s`, `NbQ` e número de
  partições ótimas.
- **Comparação Guénoche × PI (Gurobi):** mesma instância, mesmo `p` e mesmo
  `R`; a PI é a referência exata de diâmetro e eficiência.
