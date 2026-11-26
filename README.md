# levantamento-de-conformidade

## Como executar

Estas instruções são para a **verificação de conformidade** dos 600 códigos da amostra. A amostra (`selecao/`) já está no repositório. Há duas opções, que usam o mesmo prompt e geram as mesmas planilhas:

| Opção | Script | Como é cobrado |
|---|---|---|
| **A: Claude Code** | `scripts/verificar_conformidade_V3.py` | Assinatura do Claude (sem chave de API). |
| **B: API da Anthropic** | `scripts/verificar_conformidade_api.py` | Por uso, na API. |

Todos os comandos são executados na raiz do repositório.

### Opção A: com o Claude Code

**Pré-requisitos**

- Git e Python 3 (nenhum pacote extra é necessário).
- Claude Code instalado e logado (rode `claude` uma vez no terminal).
- A variável `ANTHROPIC_API_KEY` **não** pode estar definida no terminal; o script se recusa a rodar, pois o Claude Code cobraria na API.

```powershell
# PowerShell
Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue
```

```bash
# bash
unset ANTHROPIC_API_KEY
```

**1. Clonar e entrar na pasta**

```bash
git clone https://github.com/jakelineGM/mestrado-levantamento-de-conformidade levantamento-de-conformidade
cd levantamento-de-conformidade
claude
```

**2. Pedir a análise**

Cole no Claude Code, trocando a data pela de hoje:

```text
Rode a verificação de conformidade seguindo o README.md, com a versão
2026-11-26_claude-opus_prompt-v2 (modelo opus, esforço low,
prompt/prompt_conformidade_V2.txt), usando scripts/verificar_conformidade_V3.py.
1. Rode com --tamanho.
2. Rode com --limite 20, mostre os vereditos e o custo informado e espere minha confirmação.
3. Depois de confirmado, rode todos os itens em segundo plano e gere o relatório.
4. Copie o itens.csv para resultados/ sem sobrescrever arquivo existente.
Não altere os scripts nem o prompt e não faça commit sem me perguntar.
```

**Ou rode os comandos você mesmo** (o `--versao` é o nome da execução):

```bash
python scripts/verificar_conformidade_V3.py --versao 2026-11-26_claude-opus_prompt-v2 --tamanho      # tamanho dos prompts, sem custo
python scripts/verificar_conformidade_V3.py --versao 2026-11-26_claude-opus_prompt-v2 --limite 20    # calibração com 20 itens
python scripts/verificar_conformidade_V3.py --versao 2026-11-26_claude-opus_prompt-v2                # todos os itens (retoma de onde parou)
python scripts/relatorio_conformidade.py --versao 2026-11-26_claude-opus_prompt-v2                   # relatório
```

> **Atenção ao consumo:** são 600 chamadas, uma por item. No [diário de pesquisa](diario-de-pesquisa.md), 10 itens com `opus` e esforço `low` tiveram custo equivalente de US$ 0,58 (com `sonnet` e `low`, US$ 0,29). Na assinatura, isso consome o limite de uso; se a execução parar, repita o mesmo comando para continuar.

**Onde aparecem os resultados:** em `conformidade/<versao>/`; depois, [copie para `resultados/`](#copiar-o-resultado-para-resultados).

### Opção B: com a API do Claude (Anthropic)

**Pré-requisitos**

- Git e Python 3.
- Chave de API da Anthropic, com créditos.

**1. Clonar e entrar na pasta**

```bash
git clone https://github.com/jakelineGM/mestrado-levantamento-de-conformidade levantamento-de-conformidade
cd levantamento-de-conformidade
```

**2. Criar o ambiente e instalar as dependências**

```powershell
# PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

```bash
# bash (Linux/macOS; no Git Bash do Windows, use: source .venv/Scripts/activate)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**3. Configurar a chave no `.env`**

```powershell
# PowerShell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

```bash
# bash
cp -n .env.example .env
nano .env
```

Preencha `ANTHROPIC_API_KEY=` no arquivo `.env`. O script lê esse arquivo sozinho, e a chave preenchida nele vale mais que uma já definida no terminal. Nunca coloque a chave no código, no README ou em um commit; o `.env` está no `.gitignore`.

**4. Rodar o script**

```bash
python scripts/verificar_conformidade_api.py --tamanho                                                       # tamanho dos prompts, sem custo
python scripts/verificar_conformidade_api.py --versao 2026-11-26_claude-opus-api_prompt-v2 --limite 20       # calibração com 20 itens
python scripts/verificar_conformidade_api.py --versao 2026-11-26_claude-opus-api_prompt-v2                   # todos os itens (retoma de onde parou)
python scripts/relatorio_conformidade.py --versao 2026-11-26_claude-opus-api_prompt-v2                       # relatório
```

O modelo padrão é `claude-opus-5-5`, com esforço `low`. O sufixo `-api` no nome separa estas execuções das feitas pelo Claude Code.

> **Atenção ao custo:** são 600 chamadas pagas. Rode primeiro com `--limite 20` e multiplique o custo estimado mostrado ao final por 30. A estimativa usa uma tabela de preços fixa no script; o valor cobrado é o do console da Anthropic.

Se a chave, os créditos ou o modelo forem inválidos, a execução é interrompida. Outras falhas, inclusive recusas do modelo, vão para `erros.jsonl` e são tentadas de novo na próxima execução.

**Onde aparecem os resultados:** em `conformidade/<versao>/`; depois, [copie para `resultados/`](#copiar-o-resultado-para-resultados).

### Opções dos scripts de verificação

| Opção | Efeito |
|---|---|
| `--versao <nome>` | Nome da execução (pasta em `conformidade/`). Obrigatório na API. |
| `--modelo <modelo>` | Claude Code: `opus` (padrão), `sonnet`, `haiku`. API: id do modelo, como `claude-opus-5-5` (padrão) ou `claude-sonnet-5-5`. |
| `--esforco low\|medium\|high\|padrao` | Raciocínio do modelo (padrão `low`). |
| `--paralelo N` | Chamadas simultâneas (padrão 2). |
| `--limite N` / `--uids AED-001,AED1-014` | Só os N primeiros itens / itens específicos. |
| `--prompt <arquivo>` | Testar outro prompt (use outra `--versao`). |
| `--tamanho` | Mostra o tamanho dos prompts, sem chamar o modelo. |
| `--so-relatorio` | Só refaz as planilhas. |

Relatórios (`scripts/relatorio_conformidade.py`): `--versao <nome>` (proporção de desvios), `--comparar <A> <B>` (compara versões nos mesmos itens) e `--versao <nome> --gabarito` (concordância com a revisão manual).

### Copiar o resultado para `resultados/`

Os scripts não gravam em `resultados/` sozinhos. Depois que a execução terminar sem itens pendentes, copie a planilha (na Opção B, use o nome com `-api`):

```powershell
# PowerShell
$V = "2026-11-26_claude-opus_prompt-v2"
if (Test-Path "resultados\$V.csv") { Write-Warning "resultados\$V.csv já existe; use outro nome" } else { Copy-Item "conformidade\$V\itens.csv" "resultados\$V.csv" }
```

```bash
# bash
V=2026-11-26_claude-opus_prompt-v2
if [ -e "resultados/$V.csv" ]; then echo "resultados/$V.csv já existe; use outro nome"; else cp "conformidade/$V/itens.csv" "resultados/$V.csv"; fi
```

### Onde aparecem os resultados

| Local | Conteúdo |
|---|---|
| `conformidade/<versao>/itens.csv` | Uma linha por item, ordenada por prioridade de revisão. |
| `conformidade/<versao>/desvios.csv` | Uma linha por desvio apontado. |
| `conformidade/<versao>/resultados.jsonl` | Respostas do modelo, uma por item. |
| `conformidade/<versao>/execucao.json` | Ferramenta, modelo, esforço, datas e prompt usado. |
| `conformidade/<versao>/tamanho_do_problema.csv`, `tipos_de_desvio.csv` | Saída do relatório. |
| `resultados/<versao>.csv` | Cópia do `itens.csv` para compartilhar. |

## Resultados compartilhados

A pasta versionada `resultados/` reúne as planilhas que serão compartilhadas.

### Nome dos arquivos

```
resultados/<data>_<modelo>_prompt-<versão do prompt>.csv
resultados/2026-11-26_claude-opus_prompt-v2.csv
```

- Use o mesmo nome em `--versao`. Assim a pasta `conformidade/<versao>/` também fica separada por execução.
- Para **continuar** uma execução interrompida, repita o mesmo `--versao`, mesmo em outro dia.
- Para uma execução **nova** com a mesma data, modelo e prompt, acrescente um sufixo (ex.: `..._prompt-v2_2`). Nunca sobrescreva um arquivo de `resultados/`.
- Ao trocar `--modelo` ou `--prompt`, ajuste o nome de acordo. O esforço não aparece no nome; ele fica registrado em `execucao.json`.

### Publicar depois de cada execução

```bash
git add resultados/ && git commit -m "resultados: 2026-11-26 claude-opus prompt-v2" && git push
```

No Windows PowerShell 5.1 (sem `&&`):

```powershell
git add resultados/
git commit -m "resultados: 2026-11-26 claude-opus prompt-v2"
git push
```

Para publicar também as respostas brutas e o registro da execução, inclua a pasta no `git add`: `git add resultados/ conformidade/2026-11-26_claude-opus_prompt-v2/`.

### Obter os resultados mais recentes

Para receber o que o professor publicar no repositório:

```bash
git pull
```

Se você trabalha em um **fork**, configure o `upstream` uma única vez:

```bash
git remote add upstream https://github.com/jakelineGM/mestrado-levantamento-de-conformidade
```

E sincronize sempre que quiser atualizar:

```bash
git fetch upstream && git merge upstream/main
git push    # envia a atualização para o seu fork
```

No Windows PowerShell 5.1, rode `git fetch upstream` e `git merge upstream/main` em linhas separadas.

## Explicações

### Objetivo do estudo

Levantamento de conformidade entre enunciados e códigos de alunos aceitos pelo juiz online (CodeBench) (dataset `../cb-dataset`, disciplinas AED, AED I e AED II). O juiz só confere a saída; aqui se verifica, com um LLM, se o código também cumpre o que o enunciado exige (método, algoritmo, estrutura de dados, restrições). O objetivo é obter dados númericos a cerca de "desvios" que os alunos podem cometer e o juiz online não identificar. Além disso, avaliar a LLM como agente desse papel.

### Dataset

O dataset fica fora deste repositório, em [`dbfernandes/cb-dataset`](https://github.com/dbfernandes/cb-dataset). Ele contém disciplinas, turmas, avaliações, exercícios (enunciado, dicas e casos de teste) e códigos de alunos com submissão correta; a estrutura está descrita no README dele.

A verificação não precisa do dataset: usa a amostra em `selecao/`. `indexar_exercicios.py` e `selecionar_amostra.py` leem o dataset de `../cb-dataset` (ou da variável de ambiente `CB_DATASET`).

A amostra tem 600 códigos: 200 por disciplina, sorteados com semente 42 entre as categorias e subtemas listados em `selecao/parametros.json`.

### Definição de "desvio"

Definição usada no prompt atual (`prompt/prompt_conformidade_V2.txt`, que é a referência):

> Há DESVIO quando o código, mesmo aceito pelo juiz, não cumpre uma EXIGÊNCIA do enunciado, e isso pode ser demonstrado lendo o código.

**Exigência** é somente:

- instrução explícita do enunciado ou das dicas sobre como resolver (técnica, algoritmo, estrutura de dados, função a escrever, forma de resolução); ou
- o objeto que o enunciado nomeia como aquilo a ser implementado.

Não são exigências: formato da saída, nomes, estilo, legibilidade, eficiência, tratamento de casos não especificados e escolhas que o enunciado deixa livres.

| Veredito | Quando |
|---|---|
| `desvio` | Ao menos um desvio, com linhas e evidência copiada do código. |
| `sem_desvio` | Todas as exigências verificadas foram cumpridas (ou não há exigências). |
| `indeterminado` | Nenhum desvio apontado, mas ao menos uma exigência não pôde ser verificada por ambiguidade do enunciado ou do código. |

| Tipo de desvio | Grupo nos relatórios | Descrição |
|---|---|---|
| `saida_fixa` | `saida_fabricada` | Resultados fixos para entradas específicas, em vez de calculá-los. |
| `saida_simulada` | `saida_fabricada` | Produz a saída exigida sem executar o processo pedido. |
| `funcao_pronta` | `metodo_diferente` | Função ou biblioteca pronta faz a parte central exigida. |
| `algoritmo_diferente` | `metodo_diferente` | Algoritmo diferente do exigido. |
| `estrutura_diferente` | `metodo_diferente` | Estrutura de dados diferente da exigida. |
| `requisito_ignorado` | `metodo_diferente` | Outra exigência explícita não cumprida. |
| `outro` | `metodo_diferente` | Desvio que não se encaixa acima. |

Um item com desvios dos dois grupos é classificado como `misto`. A proporção de desvios é uma estimativa da LLM; valide com a revisão manual (`--gabarito`) antes de citar.

### Metodologia

#### Pipeline

```
indexar_exercicios -> classificar_exercicios -> selecionar_amostra -> verificar_conformidade -> relatorio_conformidade
```

Os scripts gravam nas pastas deste diretório.

#### Como funcionam as chamadas à LLM

| Etapa | Ferramenta | Granularidade da chamada |
|---|---|---|
| `classificar_exercicios.py` | API da Anthropic | **Em lote**: uma chamada por 20 enunciados únicos (`--lote`). |
| `verificar_conformidade.py`, `_V2.py`, `_V3.py` | Claude Code (`claude -p`) | **Individual**: uma chamada por item da amostra (1 enunciado + 1 código). |
| `verificar_conformidade_api.py` | API da Anthropic | **Individual**, como acima. |

Na verificação, cada chamada é independente e sem memória das outras: o prompt leva só o enunciado,
as dicas, o código do aluno e os casos de teste daquele item, e a resposta é um JSON (veredito, exigências, desvios).
Não há contexto compartilhado entre itens, então a ordem não influencia o resultado. As chamadas rodam
em paralelo (`--paralelo`, via threads). No Claude Code, cada uma roda em um processo `claude -p` próprio, sem ferramentas
e, nas versões V2 e V3 do script, sem MCP, skills nem persistência de sessão; na API, cada uma é uma requisição
separada. As duas formas usam o mesmo prompt, mas rodam em ambientes diferentes: compare os resultados
(`--comparar`) antes de tratá-los como equivalentes. Respostas inválidas são registradas em `erros.jsonl` e
tentadas de novo na próxima execução. Nas versões V2, V3 e API, cada item guarda os tokens usados (`_uso`).

### Estrutura de pastas

```
levantamento-de-conformidade/
├── .env.example
├── requirements.txt
├── diario-de-pesquisa.md
├── scripts/
├── prompt/
├── classificacao/
├── selecao/
├── conformidade/
└── resultados/
```

#### `diario-de-pesquisa.md`
Diário de pesquisa (decisões e comparações de modelos e esforços).

#### `scripts/`
| Arquivo | O que faz |
|---|---|
| `indexar_exercicios.py` | Percorre o dataset e gera o índice de exercícios e a lista de enunciados únicos (saída em `classificacao/`). |
| `classificar_exercicios.py` | Classifica cada enunciado único em categoria/subtema com a API da Anthropic, em lotes. Retomável; precisa de `ANTHROPIC_API_KEY`. |
| `selecionar_amostra.py` | Sorteia 200 códigos por disciplina, alternando categorias e subtemas (semente fixa), e monta a pasta `selecao/`. |
| `verificar_conformidade.py` | Envia cada item da amostra (um enunciado + um código, **uma chamada por item**) ao Claude Code (`claude -p`) com o prompt escolhido e grava os resultados em `conformidade/<versao>/`. Retomável; exige `ANTHROPIC_API_KEY` **não** definida. Modelo padrão: `opus`, versão `v2`. Também fornece funções usadas por `relatorio_conformidade.py`. |
| `verificar_conformidade_V2.py` | Igual, com `--esforco` (raciocínio do modelo) e `--tamanho` (mostra o tamanho dos prompts sem chamar a LLM). Modelo padrão: `sonnet`, versão `v2`. |
| `verificar_conformidade_V3.py` | Igual à V2, mas com padrão `opus` e versão `v3-opus`. |
| `verificar_conformidade_api.py` | Mesmo prompt, validação e planilhas da V3, mas pela API da Anthropic, com `ANTHROPIC_API_KEY`. Modelo padrão: `claude-opus-5-5`. |
| `relatorio_conformidade.py` | Gera relatórios: proporção de desvios (com IC95 e ponderação pela população), comparação entre versões do prompt e concordância com a revisão manual. |

#### `prompt/`
Prompts usados na verificação de conformidade.

| Arquivo | Conteúdo |
|---|---|
| `prompt_conformidade_V1.txt` | Primeira versão do prompt. Veredito: `conforme` / `nao_conforme`. |
| `prompt_conformidade_V2.txt` | Versão atual (padrão dos scripts). Veredito: `sem_desvio` / `desvio` / `indeterminado`, com tipos de desvio. |

#### `classificacao/`
Resultado da indexação e da classificação dos enunciados.

| Arquivo | Conteúdo |
|---|---|
| `indice_exercicios.csv` | Uma linha por exercício (caminho no dataset, disciplina, turma, avaliação, linguagem, título, nº de alunos, hash e texto do enunciado). |
| `enunciados_unicos.jsonl` | Um registro por enunciado único (é o que vai ao LLM). |
| `classificacao.csv` | Categoria, subtema, categoria secundária, confiança e justificativa por enunciado único. |
| `exercicios_classificados.csv` | O índice completo com a classificação anexada. |
| `resumo_por_categoria.csv` | Enunciados, exercícios e códigos de alunos por categoria/subtema. |
| `para_revisar.csv` | Itens com confiança média/baixa ou rótulo fora da taxonomia, para revisão manual. |
| `execucao.json` | Modelo, data, tamanho do lote e prompt usados na classificação. |

#### `selecao/`
Amostra sorteada para a verificação.

| Item | Conteúdo |
|---|---|
| `amostra.csv` | Uma linha por código sorteado (uid, categoria, subtema, caminhos no dataset), sem textos longos. |
| `amostra.jsonl` | O mesmo, com enunciado, código e casos de teste. É a entrada dos scripts `verificar_conformidade*.py`. |
| `resumo_categorias.csv` | Por disciplina, categoria e subtema: exercícios, códigos disponíveis e sorteados. Usado na ponderação do relatório. |
| `resumo.md` | O resumo acima em texto legível. |
| `parametros.json` | Semente, nº por disciplina, categorias e subtemas, data do sorteio. |
| `AED/`, `AED1/`, `AED2/` | 200 pastas por disciplina, no formato `<ordem>_<categoria>-<subtema>_<exercicio>_<aluno>/`, cada uma com `enunciado.md`, `metadados.json`, `codigo/` (código do aluno) e `test-cases/` (`N.input.txt` / `N.output.txt`). |

#### `conformidade/`
Resultados da verificação, uma subpasta por execução (versão/modelo, ex.: `v2/`, `v2-opus/`, `v2-sonnet/`). `--comparar` grava `comparacao_<A>_<B>.csv` na raiz de `conformidade/`; a subpasta `comparacao/` guarda comparações localmente e é ignorada pelo Git.

| Arquivo (em `<versao>/`) | Conteúdo |
|---|---|
| `resultados.jsonl` | Resposta bruta do LLM por item, com metadados. |
| `itens.csv` | Uma linha por item, ordenada por prioridade de revisão. As colunas `revisao_manual_desvio` e `revisao_manual_comentario` são preenchidas à mão e preservadas ao refazer. |
| `desvios.csv` | Uma linha por desvio apontado (exigência, tipo, linhas, evidência, descrição). |
| `execucao.json` | Modelo, datas, hash e texto exato do prompt (para a metodologia). |
| `erros.jsonl` | Itens sem resposta válida (só existe se houver falhas). |
| `tamanho_do_problema.csv`, `tipos_de_desvio.csv` | Saída de `relatorio_conformidade.py`. |
| `desacordos.csv` | Saída de `--gabarito`. |

Cada versão aceita um único prompt e modelo (nas versões V2, V3 e API do script, também um único esforço); para testar outro prompt ou modelo, use outra `--versao`.

#### `resultados/`
Planilhas compartilhadas, uma por execução (ver [Resultados compartilhados](#resultados-compartilhados)).
