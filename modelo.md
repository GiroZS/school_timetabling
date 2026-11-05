# Modelagem do problema ferroviário como partição de grafos em p classes

Projeto de Teoria da Computação: school timetabling aplicado a horários de trens, com programação inteira (PI) e comparação entre o algoritmo de Guénoche e o KaHyPar.

---

## 1. Ideia central

O problema de school timetabling consiste em alocar aulas a períodos de modo que nenhum professor, turma ou sala tenha duas aulas no mesmo período. Isso é exatamente uma **coloração de grafos**: aulas são vértices, conflitos são arestas e períodos são cores.

Na ferrovia, a analogia é direta:

| School timetabling | Ferrovia |
|---|---|
| Aula (evento) | Serviço/viagem de trem |
| Professor, turma, sala | Recursos: composição (material rodante), tripulação, plataforma, trecho de via única |
| Período (slot) | Slot de partida dentro de uma janela/ciclo |
| Professor não pode dar duas aulas ao mesmo tempo | Um recurso não pode atender dois serviços no mesmo slot |
| Indisponibilidade do professor | Slots proibidos para o serviço (manutenção, janela de via, restrição comercial) |
| Número de períodos usados | Número de slots usados (cores) |

### Por que cores = slots de tempo (e não plataformas)

Se as cores fossem plataformas com intervalos de ocupação fixos, o grafo de conflitos seria um **grafo de intervalos**, e a coloração de grafos de intervalos é **polinomial** (guloso ordenado pelo horário de início). A PI seria desnecessária e o projeto perderia a motivação teórica (NP-dificuldade). Com slots abstratos e recursos compartilhados, o grafo de conflitos é geral, e o problema é NP-difícil.

---

## 2. Definição formal

### 2.1 Dados

- **S**: conjunto de serviços (viagens) a programar, com n = |S|.
- **R**: conjunto de recursos (composições, tripulações, plataformas, trechos de via única).
- **R(s) ⊆ R**: recursos usados pelo serviço *s* (em geral de 2 a 5).
- **S_r ⊆ S**: serviços que usam o recurso *r*.
- **w_r > 0**: peso (gravidade) de um conflito no recurso *r*. Ex.: compartilhar um trecho de via única é mais grave que compartilhar uma plataforma.
- **p**: número de slots (classes, cores) disponíveis. Cada slot dura o headway mínimo, de modo que "headway respeitado" equivale a "slots diferentes".
- **A(s) ⊆ {1, …, p}**: slots permitidos para *s* (opcional; o material anexo não prevê esse caso).

### 2.2 Grafo valorado de conflitos

- **Vértices:** serviços.
- **Valor da aresta:** d_ij = soma de w_r sobre os recursos compartilhados por *i* e *j* (d_ij = 0 se não compartilham nenhum). Uma alternativa é usar o máximo dos w_r.
- **Arestas:** A = { (i, j) : d_ij > 0 }.

### 2.3 Partição e diâmetro

Uma **partição** P de S em p classes atribui cada serviço a um slot. O **diâmetro** de P é o maior valor d_ij entre dois serviços da mesma classe (0 se nenhuma classe contém um conflito). Diâmetro baixo significa que os conflitos tolerados dentro dos slots são os de menor gravidade.

### 2.4 As duas versões do problema

| Versão | Entrada | Objetivo |
|---|---|---|
| **A. Coloração clássica** | Grafo de conflitos | Menor número de slots com diâmetro 0 (todos os conflitos separados). É o número cromático. |
| **B. Partição de diâmetro mínimo (Guénoche)** | Grafo valorado e p fixo | Partição em p classes com o menor diâmetro. |

Relação entre as duas: se p é pelo menos o número cromático, o diâmetro mínimo é 0; se p é menor, o diâmetro mínimo é positivo e indica qual é o conflito menos grave que precisa ser aceito. Na ferrovia, a versão B responde: "se só há p slots, qual a pior violação inevitável?".

---

## 3. As duas representações

### 3.1 Grafo valorado G (entrada do Guénoche)

- Vértices = serviços; arestas com valor d_ij.
- Cada recurso gera uma **clique** sobre S_r.
- **Grafo-teto G_s:** subgrafo que mantém só as arestas com d_ij ≥ s. Uma classe que seja conjunto independente em G_s só tem pares com d_ij < s.

### 3.2 Hipergrafo H (entrada do KaHyPar)

- Vértices = serviços.
- **Uma hiperaresta por recurso**, contendo S_r, com peso w_r.
- Peso do vértice (opcional): carga do serviço, para balancear blocos.
- Tamanho: Σ |S_r|, contra até O(|S_r|²) arestas por recurso em G. Essa diferença de tamanho e fidelidade é uma das hipóteses a testar.

---

## 4. O algoritmo de Guénoche (resumo do material anexo)

**Entrada:** grafo valorado G e número p de classes.
**Saída:** as partições de S em p classes com diâmetro mínimo.
**Ideia:** classes são cores. Uma p-coloração do grafo-teto G_s é uma partição de diâmetro menor que s. O algoritmo acha um teto s viável, enumera todas as p-colorações de G_s e filtra as de menor diâmetro.

| Etapa | Seção | O que faz | Natureza |
|---|---|---|---|
| 1 | 3.1 | Obtém o grafo-teto G_s por busca dicotômica com Dsatur | Heurística |
| 2 | 3.2 | Enumera todas as p-colorações de G_s | Exata, exponencial |
| 3 | 3.3 | Elimina as partições que não têm diâmetro mínimo | Exata |

### 4.1 Etapa 1: obtenção do grafo-teto G_s (seção 3.1)

1. Construir G_s com as arestas de valor maior ou igual a s.
2. Achar s por **busca dicotômica** entre dMin e dMax (menor e maior valores de aresta): enquanto dMax − dMin > 2, tomar s como o ponto médio, construir G_s e colori-lo com Dsatur. Se o número de cores for menor ou igual a p, o teto pode baixar (dMax recebe s); senão, sobe (dMin recebe s).
3. **Dsatur (Brélaz):** colore nó a nó. A saturação de um nó é o número de cores distintas entre seus vizinhos. Escolhe-se o nó mais saturado; em empate, o de maior grau no subgrafo dos não coloridos; ele recebe a cor de menor índice.
4. **Modificação de Guénoche (1993):** colore-se o mesmo nó que o Dsatur escolheria, mas com a cor que satura o **menor número de nós ainda não coloridos** e ainda não saturados por essa cor. Isso deixa mais cores livres para os nós seguintes, sem mudar a complexidade.
5. **Caso de teste:** no exemplo 3.1 (9 nós, p = 3, Figura 3.1 e Tabela 3.1), o Dsatur clássico chega a 4 cores e a versão modificada chega a 3.

### 4.2 Etapa 2: enumeração das p-colorações de G_s (seção 3.2)

1. **Clique inicial:** os primeiros nós coloridos com cores distintas pelo Dsatur formam uma clique de tamanho NbQ. Se NbQ é igual ao número de cores obtido, a coloração é ótima. A clique não é necessariamente máxima.
2. **Arborescência em largura:** cada nó da árvore é um par (nó do grafo, cor), e o caminho da folha até a raiz é o início de uma coloração. Ela começa com uma cadeia dos NbQ nós da clique, com cores 1, 2, …, NbQ.
3. **Iteração:** toma-se o próximo nó *j* na ordem do Dsatur. Para cada folha mais profunda, sobe-se pela árvore marcando as cores dos nós já coloridos adjacentes a *j* (cores proibidas). Cada cor restante, de 1 a p, gera uma nova folha.
4. **Fim:** quando todos os nós estão coloridos, cada folha e seu caminho correspondem a uma coloração diferente.
5. **Estruturas de dados:** matriz G com a lista de adjacentes de cada nó; vetores V (nó do grafo), C (cor) e P (predecessor), indexados pelos nós da arborescência; Suc (próximo nó na ordem do Dsatur) e Der (último nó a colorir).
6. **Complexidade:** proporcional ao número de nós e ao **número de p-colorações de G_s**. Quanto menor o teto s, mais arestas e menos colorações. Por isso a busca dicotômica baixa s ao máximo antes de aceitar um teto, em vez de usar o primeiro que admite p-coloração.

### 4.3 Etapa 3: eliminação das partições de diâmetro não mínimo (seção 3.3)

Todas as partições enumeradas têm diâmetro menor que s. Para achar as de diâmetro mínimo:

1. Considerar as arestas de valor imediatamente inferior a s (em ordem não crescente).
2. Se existe ao menos uma partição que separa as extremidades dessas arestas, todas as compatíveis têm diâmetro menor que s. Guardam-se só elas, atualiza-se s para esse valor, d(P), e repete-se.
3. O algoritmo para quando nenhuma partição é compatível com todas as arestas de valor d(P). As partições restantes têm diâmetro mínimo d(P).

### 4.4 Observações para a implementação

- **Custo:** a etapa 2 é exponencial no número de colorações. Isso limita o Guénoche a instâncias pequenas e médias; calibrar empiricamente e usar limite de tempo e de memória.
- **Correção versus eficiência:** toda partição de diâmetro menor que um teto s′ ≤ s também é uma p-coloração de G_s. Logo, o fato de o Dsatur ser heurístico afeta o custo (quantas colorações são enumeradas), não a otimalidade, desde que G_s seja p-colorível.
- **Soluções múltiplas:** o algoritmo devolve todas as partições ótimas. É preciso um critério de desempate (por exemplo, equilíbrio de carga entre slots).
- **Extensão:** restrições A(s) podem ser tratadas descartando, na etapa 2, as cores proibidas de cada serviço.

---

## 5. Formulações de programação inteira

Notação comum: x_{s,t} ∈ {0,1} vale 1 se o serviço *s* usa o slot *t*.

### 5.1 PI-A: mínimo de slots (versão A)

Variáveis adicionais: y_t ∈ {0,1}, vale 1 se o slot *t* é usado, para t = 1, …, K, onde K é uma cota superior (heurística, como o Dsatur).

- **Minimizar** Σ_t y_t
- Atribuição única: Σ_t x_{s,t} = 1, para todo s.
- **Cliques por recurso:** Σ_{s ∈ S_r} x_{s,t} ≤ y_t, para todo r e t. É mais forte que as restrições por aresta e corresponde a uma restrição por hiperaresta.
- Disponibilidade: x_{s,t} = 0 se t ∉ A(s).
- Quebra de simetria: y_t ≥ y_{t+1}.
- Limite inferior: tamanho da maior hiperaresta.

### 5.2 PI-B: p fixo, diâmetro mínimo (versão B)

Variável adicional: D ≥ 0, o diâmetro.

- **Minimizar** D
- Atribuição única: Σ_{t=1..p} x_{s,t} = 1, para todo s.
- **Diâmetro:** D ≥ d_ij · (x_{i,t} + x_{j,t} − 1), para cada aresta (i, j) e cada slot t. Se *i* e *j* caem no mesmo slot, D precisa ser pelo menos d_ij.
- Disponibilidade: x_{s,t} = 0 se t ∉ A(s).
- **Quebra de simetria:** fixar em slots distintos os vértices de uma clique cujas arestas têm peso maior que uma cota superior conhecida de D. É o análogo da clique inicial do Guénoche e é válido porque essas arestas obrigatoriamente ficam separadas.
- **Ponto de atenção:** a relaxação linear dessa formulação tende a ser fraca (big-M), então espere dificuldade em instâncias maiores.

### 5.3 PI-C: versão por teto (espelha a etapa 1 do Guénoche)

Para um teto s fixo, é um problema de **viabilidade**: existe partição em p classes com diâmetro menor que s?

- Atribuição única, como acima.
- Para cada par (i, j) com d_ij ≥ s e cada slot t: x_{i,t} + x_{j,t} ≤ 1.
- **Reforço por recurso:** se w_r ≥ s, todos os pares de S_r têm d_ij ≥ s, então Σ_{i ∈ S_r} x_{i,t} ≤ 1 para todo t. Pares que compartilham vários recursos, cada um com w_r < s, continuam precisando da restrição por par.

**Busca por bisseção sobre s:** o menor teto viável s* entre os valores distintos de d_ij dá o diâmetro mínimo D* = maior valor distinto (ou 0) estritamente menor que s*. Isso substitui o Dsatur da etapa 1 por um teste exato. Diferença em relação ao Guénoche: a PI devolve uma partição ótima (ou um conjunto pequeno, com pool de soluções), enquanto o Guénoche enumera todas.

### 5.4 Onde a PI entra no projeto

1. **Baseline exato:** PI-B monolítica, como referência de qualidade.
2. **Variante "Guénoche com PI":** PI-C no lugar da etapa 1 (e, opcionalmente, da etapa 2).
3. **Reparo da saída do KaHyPar:** PI restrita aos vértices em conflito (Seção 6).

---

## 6. O KaHyPar e como compará-lo ao Guénoche

### 6.1 O que o KaHyPar faz

Particiona um hipergrafo em k blocos, com tolerância de desbalanceamento ε, **minimizando o peso das hiperarestas cortadas** (métricas cut ou km1/connectivity). É heurístico e randomizado.

### 6.2 Descasamento de objetivos

Na coloração, serviços que compartilham um recurso devem ficar em classes **diferentes**. O KaHyPar faz o contrário: tende a manter os vértices de uma hiperaresta no **mesmo** bloco. Aplicado diretamente ao hipergrafo de conflitos H, ele agruparia os conflitos dentro dos slots. Além disso, a restrição de balanceamento (ε) não existe na coloração, porque uma classe de cor pode ter qualquer tamanho.

### 6.3 Opções de uso

| Opção | Como usar | Prós | Contras |
|---|---|---|---|
| **1. Decomposição** | k blocos de serviços fortemente ligados (objetivo alinhado: recursos ficam dentro dos blocos). Cada bloco é resolvido por PI. Depois, reconciliar as fronteiras. | Objetivo coerente; paraleliza | Não gera diretamente uma partição em p slots; precisa de reconciliação |
| **2. Partição direta em p classes** | k = p, com um hipergrafo de **compatibilidade** (hiperarestas = conjuntos de serviços que podem dividir um slot), de modo que minimizar o corte equivale a agrupar serviços compatíveis. | Mesma saída que o Guénoche (partição em p classes); comparação direta | Construir esse hipergrafo é decisão de projeto; ε precisa ser alto |
| **Controle (ingênuo)** | KaHyPar em H com k = p, sem adaptar. | Mostra empiricamente o descasamento | Resultado esperado ruim; serve só de controle |

**Estratégias de reconciliação (Opção 1):**

| Estratégia | Descrição | Vantagem | Desvantagem |
|---|---|---|---|
| Paletas disjuntas | Cada bloco usa uma faixa de slots própria | Simples e sempre válida | Desperdiça slots |
| Paleta compartilhada + reparo | Resolve os blocos, detecta conflitos de fronteira e recolore só os vértices de fronteira com uma PI pequena | Melhor qualidade | Mais complexa |

### 6.4 Comparação justa

- Mesma instância (S, R, w) e mesmo **p** para todos.
- Mesma métrica de saída: **diâmetro d(P)** e número de conflitos dentro das classes.
- A PI-B é a referência de ótimo; o Guénoche e o KaHyPar (Opção 2) são comparados a ela.
- Se for preciso reparar a saída do KaHyPar com PI, relatar o custo separadamente.

---

## 7. Fluxos de execução

| Método | Fluxo |
|---|---|
| **Baseline PI** | Construir G → PI-B (ou PI-A, se o objetivo for o número de slots) → partição ótima |
| **Guénoche** | Construir G valorado → etapa 1 (busca dicotômica de s com Dsatur, ou PI-C) → etapa 2 (enumerar p-colorações) → etapa 3 (filtrar diâmetro mínimo) → partições ótimas |
| **KaHyPar** | Construir H (Opção 2) → KaHyPar com k = p → reparo opcional por PI → calcular d(P) |

---

## 8. Instâncias

### 8.1 Gerador sintético

Parâmetros sugeridos:

- **|S|:** pequenos e médios, porque a enumeração do Guénoche cresce com o número de colorações. Calibrar empiricamente.
- **|R|** e número de recursos por serviço (2 a 5).
- **Pesos w_r** por tipo de recurso (via única mais grave que plataforma).
- **Distribuição do tamanho de S_r:** uniforme versus cauda pesada (recursos "gargalo", como uma estação central).
- **Fração de serviços com A(s) restrito.**
- **Estrutura de comunidades:** serviços agrupados por linha ou região, com poucos recursos ligando as comunidades.
- **Valor de p em relação ao número cromático:** usar p menor que o número cromático para forçar diâmetro positivo. Com p maior ou igual a ele, o diâmetro mínimo é 0 e o problema fica trivial para comparação.

### 8.2 Dados reais (GTFS)

- Serviços: viagens por linha.
- Recursos de plataforma/estação: derivados de paradas e horários.
- Composições: derivadas de `block_id`, quando o feed o fornece.
- **Limitação:** tripulação e material rodante normalmente **não** aparecem no GTFS; precisam ser inferidos ou sintetizados.

### 8.3 Validação

- **Exemplo 3.1 do material anexo** (9 nós, p = 3): conferir que o Dsatur clássico dá 4 cores e a versão modificada dá 3.
- **DIMACS Graph Coloring:** valida PI-A com ótimos conhecidos. São grafos sem pesos; usar peso unitário (diâmetro 0 ou 1) ou atribuir pesos aleatórios.

---

## 9. Exemplo mínimo (para o relatório)

Seis serviços e quatro recursos, com pesos ilustrativos:

| Recurso | Serviços | Peso w_r |
|---|---|---|
| Plataforma P1 | s1, s2, s3 | 2 |
| Composição C1 | s3, s4 | 3 |
| Tripulação T1 | s4, s5 | 3 |
| Via única V1 | s5, s6, s1 | 5 |

- **Hipergrafo H:** 6 vértices e 4 hiperarestas.
- **Grafo valorado G:** 8 arestas. s1–s2, s1–s3, s2–s3 valem 2; s3–s4 e s4–s5 valem 3; s5–s6, s5–s1, s6–s1 valem 5. Nenhum par compartilha dois recursos, então os valores são os pesos de cada recurso.
- **Versão A:** número mínimo de slots = 3 (os triângulos P1 e V1). Coloração: s1=1, s2=2, s3=3, s4=1, s5=2, s6=3.
- **Versão B com p = 3:** diâmetro mínimo 0 (a coloração acima separa todos os conflitos).
- **Versão B com p = 2:** diâmetro mínimo 5. Qualquer partição em 2 classes junta dois dos três serviços do triângulo V1 (peso 5). Em termos do Guénoche, G_5 contém esse triângulo e não é 2-colorível, então nenhuma partição em 2 classes tem diâmetro menor que 5. Um exemplo de partição com diâmetro 5: {s5, s6} e {s1, s2, s3, s4}.

---

## 10. Métricas para avaliação

- **Qualidade:** diâmetro d(P), número de conflitos dentro das classes e distância ao ótimo da PI-B. Na versão A, número de slots.
- **Tempo:** total, separado por componente (etapas 1, 2 e 3 do Guénoche; particionamento e reparo do KaHyPar; PI).
- **Específicas do Guénoche:** número de p-colorações enumeradas e valor do teto s obtido pelo Dsatur.
- **Escalabilidade:** desempenho em função de |S|, da densidade e de p.
- **Robustez:** várias sementes para o KaHyPar (média e desvio padrão).
- **Estatística:** teste de Wilcoxon pareado entre métodos.