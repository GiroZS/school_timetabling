# Modelagem do escalonamento de palestras como partição de grafos em p classes

Projeto de Teoria da Computação: escalonamento de palestras de um congresso em
`p` horários com `R` salas simultâneas por horário. O problema é modelado como
a partição de um grafo valorado em `p` classes (coloração de grafos) e
resolvido pelo **algoritmo de Guénoche**. A **programação inteira (PI)**, com o
solver **Gurobi**, é o baseline exato planejado para comparar com o Guénoche.

> Estado do repositório: o Guénoche está implementado em `guenoche/guenoche.py`
> (núcleo) e `guenoche/executar_guenoche.py` (planilhas e CLI). As formulações
> de PI deste documento ainda **não** estão implementadas.

---

## 1. Ideia central

Alocar palestras a horários sem repetir autor nem tópico é uma **coloração de
grafos**: palestras são vértices, os conflitos são arestas e os horários são as
cores. A analogia com school timetabling é direta:

| School timetabling | Congresso |
|---|---|
| Aula / disciplina | Palestra (o vértice) |
| Horário (cor) | Horário do congresso; são `p` |
| Sala | Sala simultânea; são `R` por horário (capacidade da cor) |
| Aluno | Visitante |
| As disciplinas que o aluno cursa | As palestras que o visitante quer ver |
| Prioridade do aluno | Prioridade do visitante |
| Professor não pode dar duas aulas no mesmo horário | Um autor não apresenta duas palestras no mesmo horário |
| Turma não pode ter duas aulas no mesmo horário | Um tópico não pode aparecer duas vezes no mesmo horário |
| Indisponibilidade do professor | Keynote: a palestra fica sozinha no horário |

As cores representam **horários** (e não salas): com salas de ocupação fixa o
grafo seria de intervalos e o problema seria polinomial. Com horários abstratos
e salas como capacidade, o problema permanece NP-difícil, o que mantém a
motivação teórica.

### Dificuldade

Decidir se existe uma partição de diâmetro 0 com `p` horários é NP-completo
(ver Seção 5 de `problema.md`): sem a capacidade `R` e sem as marcações de
autor/tópico/keynote, é exatamente o problema de `p`-coloração de grafos. A
capacidade acrescenta uma estrutura de empacotamento (bin packing) e as
restrições de keynote/autor/tópico são restrições adicionais de coloração.

---

## 2. Definição formal

### 2.1 Dados

- **P**: conjunto de palestras, com `n = |P|`.
- **a(i)**: autor da palestra `i`.
- **τ(i)**: tópico da palestra `i`.
- **κ(i) ∈ {0, 1}**: indica se `i` é keynote.
- **K**: conjunto de visitantes, com `m = |K|`.
- **Q_k ⊆ P**: as palestras pedidas pelo visitante `k`.
- **π_k > 0**: a prioridade do visitante `k`.
- **p**: número de horários (classes, cores).
- **R**: número de salas por horário (capacidade de cada classe).
- **npedidos**: o número de palestras que um visitante pode pedir (nas
  planilhas, 4).

### 2.2 Formato da instância

Duas planilhas Excel (a linha 1 é cabeçalho).

**Palestras** (`palestras.xlsx`):

| Coluna | Conteúdo |
|---|---|
| 1 | `ID_palestra` (inteiro, único) |
| 2 | `Topico` (inteiro) |
| 3 | `Autor` (inteiro) |
| 4 | `Keynote` (`1` = sim, `0` = não) |

**Visitantes** (`instance.xlsx`):

| Coluna | Conteúdo |
|---|---|
| 1 | Identificador do visitante (linha vazia é ignorada) |
| 2 | Prioridade |
| 3 | Não usada pelo algoritmo |
| 4 | Palestras pedidas, separadas por vírgula (ex.: `1,5,9,12`) |

### 2.3 Restrições duras

Uma escala é viável somente se:

1. toda palestra é alocada em exatamente um horário;
2. cada horário tem no máximo `R` palestras (salas);
3. um autor não aparece duas vezes no mesmo horário;
4. um tópico não aparece duas vezes no mesmo horário;
5. uma palestra keynote não compartilha o horário com nenhuma outra
   (inclusive com outra keynote).

### 2.4 Conflito soft

Visitantes que querem ver duas palestras no mesmo horário não conseguem ver as
duas. O conflito entre `i` e `j` é a soma das prioridades dos visitantes que
pedem as duas:

**d_ij = Σ_{k : i, j ∈ Q_k} π_k**, e `d_ij = 0` se nenhum visitante pede ambas.

### 2.5 Grafo valorado

- **Vértices:** palestras.
- **Arestas soft:** `{(i, j) : d_ij > 0}`, com valor `d_ij`.
- **Arestas hard:** todo par com mesmo autor, mesmo tópico, ou com ao menos uma
  keynote. Elas nunca podem ficar na mesma classe.

Na implementação, as arestas hard recebem o valor
**M = 1 + Σ_k π_k**, que é maior que qualquer `d_ij` soft. Além disso, os pares
hard são passados ao algoritmo em `hard=[(i, j), ...]`: assim eles entram em
**todo** grafo-teto `G_s`, mesmo quando `s` é infinito. Só o valor `M` não
bastaria, porque o teto pode subir até o infinito e "apagar" as arestas.

A capacidade `R` **não** é uma aresta: é uma restrição de tamanho de classe,
tratada à parte pelo algoritmo e pela PI.

### 2.6 Partição, diâmetro e eficiência

Uma **partição** `P` atribui cada palestra a um horário. O **diâmetro** é o
maior `d_ij` entre duas palestras da mesma classe (0 se nenhuma classe contém
conflito soft). Diâmetro baixo significa que os conflitos tolerados são os de
menor peso.

O visitante `k` é **atendido em a_k(P) palestras**, onde `a_k(P)` é o número de
horários distintos ocupados por `Q_k` (ele vê no máximo uma palestra por
horário). Com `na_i` = número de visitantes atendidos em exatamente `i`
palestras e `x_i = i / npedidos`:

**Eficiência(P) = (Σ_i x_i · na_i) / m = (1/m) · Σ_k a_k(P) / npedidos.**

Propriedades:

- `Eficiência(P) = 1` se e somente se o diâmetro de `P` é 0 (quando todo
  visitante pede `npedidos` palestras).
- A prioridade entra apenas nos pesos `d_ij`; a eficiência trata todos os
  visitantes igualmente.
- Diâmetro e eficiência podem discordar: o diâmetro olha o pior par, a
  eficiência conta quantas palestras se perdem no total. Por isso a
  implementação minimiza o diâmetro e usa a eficiência como desempate.

---

## 3. Grafo-teto e o papel da capacidade

### 3.1 Grafo-teto G_s

`G_s` mantém as arestas com `d_ij ≥ s` **e** todas as arestas hard. Uma classe
que é conjunto independente em `G_s` só contém pares com `d_ij < s`; logo, toda
`p`-coloração de `G_s` (respeitando as hard e a capacidade) é uma partição de
diâmetro menor que `s`.

### 3.2 Capacidade

Sem capacidade, qualquer partição em `p` classes é válida. Com capacidade `R`,
cada classe tem no máximo `R` vértices. Isso não é expressável por arestas,
exceto no caso particular `R = 1` (que equivale a exigir que todos os pares
sejam separados). Por isso a capacidade é tratada:

- na etapa 1, pelo oráculo de viabilidade (Dsatur com limite de tamanho de
  classe);
- na etapa 2, podando ramos de classes cheias;
- na PI, pela restrição `Σ_i x_{i,t} ≤ R`.

---

## 4. O algoritmo de Guénoche implementado

**Entrada:** grafo valorado `G`, número de horários `p`, capacidade `R` e
arestas hard.
**Saída:** todas as partições viáveis em até `p` classes com diâmetro mínimo,
ordenadas por eficiência quando os visitantes são informados.

| Etapa | O que faz | Função | Natureza |
|---|---|---|---|
| 1 | Obtém o teto `s` por busca dicotômica com Dsatur | `find_ceiling` | Heurística |
| 2 | Enumera as `p`-colorações de `G_s` | `enumerate_colorings` | Exata, exponencial |
| 3 | Elimina as partições de diâmetro não mínimo | `minimize_diameter` | Exata |

A orquestração é feita por `guenoche(d, p, capacity=R, hard=pares,
requests=pedidos)`.

### 4.1 Etapa 1: obtenção do teto `s`

1. Construir `G_s` com as arestas `d_ij ≥ s` e as arestas hard.
2. Achar `s` por **busca dicotômica**: se o Dsatur colore `G_s` com até `p`
   cores respeitando a capacidade, o teto pode baixar; senão, sobe.
   - `search="values"` (padrão): bisseção sobre os valores distintos de aresta,
     sem supor pesos inteiros.
   - `search="book"`: bisseção literal do livro sobre `[dMin, dMax]`, parando
     quando `dMax − dMin ≤ tol` (o livro usa `tol = 2`, o que pressupõe pesos
     inteiros).
3. **Dsatur (Brélaz):** colore nó a nó. A saturação de um nó é o número de cores
   distintas entre os vizinhos. Escolhe-se o nó mais saturado; em empate, o de
   maior grau no subgrafo dos não coloridos; em novo empate, o de menor índice.
4. **Modificação de Guénoche (1993):** colore-se o mesmo nó que o Dsatur
   escolheria, mas com a cor que satura o **menor número de nós ainda não
   coloridos** e ainda não saturados por essa cor. Em empate, a menor cor. Uma
   cor nova só é criada quando nenhuma existente é possível (ou está cheia).
5. **Caso de teste do material:** no exemplo de 9 nós e `p = 3`, o Dsatur
   clássico chega a 4 cores e a versão modificada chega a 3.

O teto não afeta o resultado final: a etapa 3 desce até o diâmetro mínimo. Ele
afeta apenas o custo da etapa 2 (quanto menor o teto, mais arestas em `G_s` e
menos colorações para enumerar).

### 4.2 Etapa 2: enumeração das `p`-colorações de `G_s`

1. **Clique inicial:** os primeiros nós coloridos pelo Dsatur, cada um com uma
   cor nova, formam uma clique de tamanho `NbQ`. Se `NbQ = n`, a única coloração
   é a própria clique.
2. **Arborescência em largura:** cada nó da árvore é um par (nó do grafo, cor).
   O caminho da folha até a raiz é o início de uma coloração. Começa com a
   cadeia dos `NbQ` nós da clique, com cores `0, 1, ..., NbQ−1`.
3. **Iteração:** toma-se o próximo nó na ordem do Dsatur. Para cada folha mais
   profunda, sobe-se pela árvore marcando as cores proibidas (usadas por
   vizinhos já coloridos). Cada cor restante gera uma nova folha; com
   capacidade, cores cuja classe já tem `R` vértices são descartadas.
4. **Fim:** cada folha completa corresponde a uma coloração. As partições são
   guardadas em rótulos canônicos, sem duplicatas; o número bruto de colorações
   geradas é registrado à parte.
5. **Estruturas:** vetores `V` (nó), `C` (cor) e `P` (predecessor), mais `Suc`
   (próximo nó) e `Der` (último nó).

A etapa 2 é exponencial no número de colorações. `max_nodes` limita o tamanho da
arborescência e levanta `EnumerationLimitExceeded` ao ultrapassar o limite.

### 4.3 Etapa 3: filtro de diâmetro

Todas as partições enumeradas têm diâmetro menor que `s`. Seja `v` o maior
valor de aresta menor que `s`. Uma partição é **compatível** com as arestas de
valor `v` quando separa as extremidades de todas elas (diâmetro menor que `v`).

1. Se existe partição compatível, guardam-se só as compatíveis e `s` passa a
   `v`; repete-se com o valor imediatamente inferior.
2. Se nenhuma é compatível, todas têm diâmetro exatamente `v`: as partições
   restantes são as de diâmetro mínimo.
3. Se não existe valor de aresta menor que `s`, o diâmetro é 0.

Aqui as arestas hard já estão separadas por construção, então o diâmetro
encontrado é sempre um valor soft (ou 0).

### 4.4 Correção, teto infinito e instâncias infactíveis

- **Hard em todo `G_s`:** como as arestas hard são passadas em `hard`, nenhuma
  partição devolvida as viola, mesmo que o teto seja infinito.
- **Retry:** o Dsatur é heurístico e pode declarar `p`-colorível um `G_s` que
  não tem coloração com capacidade `R`. Se a enumeração não achar nenhuma
  partição viável, a implementação sobe o teto para o próximo valor de aresta e
  reenumera. Subir o teto só aumenta o conjunto de partições viáveis, então a
  correção é preservada.
- **Infactível:** se nem o grafo só com as arestas de maior peso admitir
  partição viável, ou se `p · R < n`, `guenoche` levanta
  `InfeasibleInstance` em vez de devolver uma partição que viola as hard.

### 4.5 Desempate por eficiência

Todas as partições de diâmetro mínimo são mantidas. Se `requests` é informado,
elas são ordenadas da maior para a menor eficiência; `most_efficient` devolve
todas as empatadas no topo e `best_profile` devolve o perfil `na_i` da melhor.
Sem `requests`, a ordem é a canônica (lexicográfica).

---

## 5. Formulações de programação inteira (Gurobi)

A PI é o **baseline exato** planejado: resolve uma partição ótima e serve de
referência de diâmetro (e de eficiência) para o Guénoche. A implementação
usará `gurobipy`, que exige licença Gurobi; por isso não está no
`requirements.txt` atual.

### 5.1 Notação

- `x_{i,t} ∈ {0, 1}`: vale 1 se a palestra `i` usa o horário `t`,
  `t = 1, ..., p`.
- `y_t ∈ {0, 1}`: vale 1 se o horário `t` é usado (para PI-A).
- `D ≥ 0`: diâmetro da partição (para PI-B).
- `R`: salas por horário.
- Arestas hard `E_H`; arestas soft com `d_ij > 0`.

### 5.2 PI-A: mínimo de horários

Minimiza o número de horários usados, sujeito a todas as restrições duras:

- **Minimizar** `Σ_t y_t`.
- **Atribuição única:** `Σ_t x_{i,t} = 1`, para toda palestra `i`.
- **Capacidade:** `Σ_i x_{i,t} ≤ R · y_t`, para todo `t`.
- **Hard:** `x_{i,t} + x_{j,t} ≤ 1`, para todo `(i, j) ∈ E_H` e todo `t`.
- **Keynote:** `x_{k,t} + x_{i,t} ≤ 1`, para toda keynote `k`, toda `i ≠ k` e
  todo `t`.
- **Quebra de simetria:** `y_t ≥ y_{t+1}`.
- **Cota inferior:** o maior número de palestras não-keynote de um mesmo
  tópico (mais as keynotes, que são horários separados).

O ótimo da PI-A é o menor `p` para o qual existe escala viável.

### 5.3 PI-B: `p` fixo, diâmetro mínimo

Espelha o objetivo do Guénoche. Além de atribuição única, capacidade, hard e
keynote:

- **Minimizar** `D`.
- **Diâmetro:** `D ≥ d_ij · (x_{i,t} + x_{j,t} − 1)`, para cada par soft com
  `d_ij > 0` e cada horário `t`.

Se dois conflitos caem no mesmo horário, `D` precisa ser pelo menos o peso
deles. A relaxação linear é fraca por causa do big-M, o que se espera em
instâncias maiores.

### 5.4 PI-C: versão por teto (espelha a etapa 1)

Para um teto `s` fixo, é um problema de **viabilidade**: existe partição em `p`
horários com diâmetro menor que `s`?

- Atribuição única, capacidade, hard e keynote como acima.
- Para cada par soft com `d_ij ≥ s` e cada `t`: `x_{i,t} + x_{j,t} ≤ 1`.

Bissecionando `s` sobre os valores distintos de `d_ij`, o menor teto viável
`s*` dá o diâmetro mínimo `D*`: o maior valor de aresta estritamente menor que
`s*` (ou 0). Isso substitui o Dsatur da etapa 1 por um teste exato. A diferença
em relação ao Guénoche é que a PI devolve uma partição ótima, enquanto o
Guénoche enumera todas.

### 5.5 PI-D: desempate por eficiência

Para reproduzir o critério do código (diâmetro mínimo e, depois, eficiência
máxima), resolva primeiro a PI-B, obtenha `D*`, fixe `D ≤ D*` e então maximize
`Σ_{k,t} y_{k,t}`, com:

- `y_{k,t} ≤ Σ_{i ∈ Q_k} x_{i,t}`, para todo visitante `k` e horário `t`;
- `y_{k,t} ∈ {0, 1}`.

O total `Σ_{k,t} y_{k,t}` é exatamente o numerador da eficiência
(`Σ_k a_k`), então o ótimo é a escala de diâmetro mínimo mais eficiente.

### 5.6 Onde a PI entra no projeto

1. **Baseline de qualidade:** PI-B (ou PI-D) monolítica para instâncias
   pequenas e médias.
2. **Comparação:** mesmo `p`, `R` e instância para Guénoche e PI; comparar
   diâmetro e eficiência.
3. **Certificação:** como a PI é exata, ela confirma que o diâmetro devolvido
   pelo Guénoche é ótimo.

---

## 6. Fluxos de execução

| Método | Fluxo |
|---|---|
| **Guénoche (implementado)** | Ler planilhas → montar `G` (hard + soft) → etapa 1 (teto com Dsatur e capacidade) → etapa 2 (enumerar colorações de `G_s`) → etapa 3 (filtrar diâmetro mínimo) → ordenar por eficiência |
| **PI / Gurobi (planejado)** | Ler planilhas → montar `G` → PI-B (ou PI-D) → partição ótima |

---

## 7. Instâncias

### 7.1 Dados fornecidos

- `guenoche/palestras.xlsx`: 12 palestras, 4 tópicos, 12 autores distintos e 2
  keynotes (palestras 1 e 7).
- `guenoche/instance.xlsx`: 48 visitantes, cada um pedindo 4 palestras, com
  prioridades de 1 a 10.

Como os 12 autores são distintos, a restrição de autor não restringe esta
instância, mas está implementada. As restrições de tópico e keynote são as que
determinam a estrutura da solução.

### 7.2 Gerador sintético (sugestões)

- **n** pequeno e médio, porque a enumeração do Guénoche cresce com o número de
  colorações; calibrar empiricamente.
- Número de tópicos e de autores, permitindo repetições para ativar essas
  restrições.
- Fração de keynotes; cada keynote consome um horário inteiro.
- Prioridades e número de palestras por visitante (`npedidos`).
- **`R` apertado** (próximo de `n / (p − nº de keynotes)`) para que a
  capacidade seja ativa.
- **`p` em relação ao mínimo viável:** usar `p` igual ao mínimo para forçar
  diâmetro positivo e comparar qualidade.

---

## 8. Exemplo resolvido (instância real)

Com `p = 5` e `R = 4`, o Guénoche encontra 24 partições de diâmetro mínimo 56;
a mais eficiente tem eficiência 0.8646:

| Horário | Palestras | Salas |
|---|---|---|
| 1 | 1 (keynote) | 1 |
| 2 | 2, 8, 9 | 3 |
| 3 | 3, 6, 12 | 3 |
| 4 | 4, 5, 10, 11 | 4 |
| 5 | 7 (keynote) | 1 |

Perfil de atendimento da melhor partição: 2 visitantes veem 2 palestras, 22 veem
3 e 24 veem as 4 pedidas.

**Por que `R = 4` é o mínimo:** as keynotes 1 e 7 ocupam dois horários inteiros;
sobram 3 horários para 10 palestras. Os tópicos 2 (`{2, 6, 10}`) e 4
(`{4, 8, 12}`) têm 3 palestras cada, então cada um dos 3 horários recebe uma de
cada. Restam as 4 palestras dos tópicos 1 (`{5, 9}`) e 3 (`{3, 11}`), que
precisam de horários distintos dentro do mesmo tópico. Isso força um horário
com `2 + 2 = 4` palestras. Com `R = 3` não há solução.

O resultado foi conferido por enumeração independente de todas as escalas
viáveis: mesmo diâmetro (56), mesmas 24 partições e mesma eficiência máxima.

---

## 9. Métricas para avaliação

- **Qualidade:** diâmetro `d(P)`, eficiência e perfil `na_i` (visitantes
  atendidos em 1, 2, ..., `npedidos` palestras); distância ao ótimo da PI.
- **Tempo:** total e por etapa do Guénoche (teto, enumeração, filtro,
  eficiência) e tempo da PI.
- **Específicas do Guénoche:** número de colorações geradas, teto `s`, tamanho
  da clique inicial (`NbQ`) e número de partições ótimas.
- **Específicas da PI:** valor do objetivo, gap e tempo até o ótimo.
- **Escalabilidade:** desempenho em função de `n`, `m`, densidade, `p` e `R`.
- **Robustez:** instâncias geradas com várias sementes; média e desvio padrão.

---

## 10. Limitações e extensões

- A etapa 2 é exponencial; instâncias grandes exigem `max_nodes` e podem
  estourar o limite.
- O Guénoche minimiza o pior conflito, não a soma; a eficiência entra apenas
  como desempate. Se o objetivo for maximizar a eficiência diretamente, use a
  PI-D.
- A saída não atribui salas específicas, apenas garante que o horário usa no
  máximo `R` salas; a distribuição por sala pode ser feita depois, se houver
  restrições de sala.
- A PI com Gurobi ainda não está implementada; quando estiver, será a
  referência exata para validar o Guénoche.
