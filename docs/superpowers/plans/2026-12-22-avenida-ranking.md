# Avenida do Assalto: ranking dos mais ricos — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** mostrar quem são os mais ricos: o dinheiro de agora (carteira + cofre) na lista do canto da tela, um painel na praça com
o Top 10 do jogo inteiro (com o boneco do primeiro lugar de coroa) e outro com o Top 10 de quem mais ganhou na semana.

**Architecture:**
- **Regras puras no Lune:** `Shared/RankingRules.luau` (a chave da semana no horário de Brasília, o valor curto "$1,2M", quem
  entrou no Top 10, quem fica de fora).
- **Servidor:** `Game/Ranking.luau` cuida da `leaderstats`, do "ganho da semana" no save, de gravar e ler dois
  `OrderedDataStore` e de publicar o Top 10 para as telas (atributos em `ReplicatedStorage.Ranking`).
- **Mapa e tela:** o gerador põe dois painéis na praça (âncoras do modelo do Blender `PainelRanking`, com a versão em blocos por
  baixo); a tela de cada jogador escreve as linhas no painel; o servidor monta o boneco do primeiro lugar com uma `Coroa`.

**Tech Stack:** Luau (Roblox: DataStoreService/OrderedDataStore, Players), Python 3 (gerador), Blender 5.x, Lune, pytest,
selene, Open Cloud (Assets, Luau Execution).

**Spec:** `docs/superpowers/specs/2026-12-22-avenida-ranking-design.md` (aprovado pelo dono, "Aprovo os dois", 22/12).

## Global Constraints

- **Só o servidor escreve** o ranking e o "ganho da semana"; os valores saem do save. A tela só mostra.
- **Números no Config:**
  ```
  Config.Ranking = {
    NowStore = "RicosAgora_v1",       -- nunca mude o nome depois de publicar
    WeekPrefix = "RicosSemana_v1_",   -- + a chave da semana (ex.: "2026-52")
    WriteEvery = 120, ReadEvery = 180, -- segundos
    Top = 10,
    UtcOffset = -3,                   -- a semana vira na segunda 00:00 de Brasília
    Exclude = {},                     -- UserIds das contas de teste do dono
    StatName = "Dinheiro",
  }
  ```
- **"Dinheiro de agora"** = `Wallet + Vault`. **"Ganho da semana"** = só dinheiro **ganho**: entrega de malote (`Carry`), parte da
  invasão (`Invasion`), renda da base (o `farmTick` e o cofre parado ao voltar, no `Economy`). Juntar o cofre na carteira
  (`Collect`), devolução de roubo e gasto **não** contam.
- **Save:** `Week = { Key = "", Earned = 0 }`, com padrão no `Data`. O nome do DataStore do save nunca muda.
- **Limites do Roblox:** toda chamada de DataStore num `pcall`; gravar só quem mudou desde a última gravação; nenhuma chamada no
  laço por jogador sem espera. Falhou, tenta na próxima volta; o jogo nunca trava por causa do ranking.
- **Textos** só por chave do `Shared/Strings.luau`, em PT e EN (`test_strings_used.py`). Painéis com `TextKey`.
- **Peso:** a praça tem uns 44.000 triângulos de folga e o mapa umas 190 peças; os painéis usam no máximo **12 peças** no
  lugar gerado e **1.200 triângulos** cada modelo. As travas de sempre (`test_part_budget`, `test_swap_triangle_budget`) não mudam.
- **Testes que têm de passar ao fim de cada tarefa:** `~/.local/bin/lune run avenida/tests/run`; `python3 -m pytest -q avenida`;
  `selene avenida/src`; `python3 avenida/builder/build.py`; nas tarefas com servidor, `game_check.py` (abaixo de 1.000.000 bytes).
- **Commits** na branch `claude/awesome-tesla-ey147e`, terminando com:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Pqt9fzfRJgc5dxSdMgNt2X
  ```
- **Fotos para o dono:** folhas `59_` a `61_` em `avenida/art/fase3/` pelo `folhas_fase3.py` (`DESENHOS["chave"] = fn`,
  estendido), legendas em português simples, "Posado*" nos quadros posados.
- **Nada de publicar** sem o "sim" do dono.

## Review Focus

1. **A semana vira com o jogador no servidor.** O "ganho" zera e começa a contar na semana nova, sem somar na velha. Teste:
   Task 1, `ranking_spec` "virada da semana"; Task 2, linha do `game_check` "semana virou".
2. **O DataStore falha ou demora.** O jogo segue, a `leaderstats` continua certa, e o painel mostra o último Top 10 lido (ou
   "Carregando..."). Teste: Task 2, linha "ranking com DataStore falhando".
3. **Jogador sai antes da gravação.** O valor dele é gravado na saída (`OnPlayerRemoving`) uma vez. Teste: Task 2, linha "saiu e
   gravou".
4. **Conta de teste do dono no topo.** Não aparece no painel nem no aviso, mesmo com mais dinheiro. Teste: Task 1, `ranking_spec`
   "fica de fora".
5. **O primeiro lugar sai do jogo ou é banido; o boneco não carrega.** O boneco troca na próxima leitura; sem roupa, fica um
   boneco simples com a coroa. Teste: Task 3, linha "boneco do primeiro sem roupa".

---

### Task 1: Regras do ranking (puras), números e save

**Files:**
- Create: `avenida/src/ReplicatedStorage/Shared/RankingRules.luau`, `avenida/tests/ranking_spec.luau` (e o `run.luau`)
- Modify: `Shared/Config.luau` (`Config.Ranking`; `Config.Analytics.TopNow = "top10_geral"`, `TopWeek = "top10_semana"`),
  `Game/Data.luau` (padrão `Week`)

**Interfaces:**
- Produces:
  - `RankingRules.WeekKey(unixSeconds: number, utcOffsetHours: number) -> string` — `"AAAA-SS"`, semana começando na segunda
    00:00 do fuso (ISO: a semana 1 tem a primeira quinta do ano)
  - `RankingRules.AddEarned(week: { Key: string, Earned: number }, amount: number, key: string)` — muda `week`: se `Key ~= key`,
    zera e troca a chave; soma `math.floor(amount)` só se `amount > 0`
  - `RankingRules.Short(n: number) -> string` — "$950", "$12,5K", "$1,2M", "$3,4B" (vírgula decimal, uma casa)
  - `RankingRules.Clean(entries: { { Id: number, Value: number } }, exclude: { number }, top: number) -> { ... }` — tira os de
    fora, ordena por valor (empate: menor Id), corta em `top`
  - `RankingRules.Entered(before: { number }?, after: { number }) -> { number }` — Ids que estão no `after` e não estavam no
    `before` (com `before` nil, ninguém "entrou": é a primeira leitura do servidor)

- [ ] **Step 1: Testes que falham** (`ranking_spec`): `WeekKey` de 2026-12-21 (segunda) 02:59 UTC é a semana anterior e 03:00
  UTC é a nova (UTC-3); 2026-12-31 e 2027-01-01 na mesma semana; `AddEarned` soma, ignora 0 e negativos, zera na chave nova;
  `Short` nos 4 tamanhos e em 0; `Clean` tira o excluído, desempata pelo Id e corta em 10; `Entered` com `before` nil devolve
  vazio. E o `Data` lê um save antigo sem `Week` como `{ Key = "", Earned = 0 }`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Commit:** "avenida: ranking rules, numbers and the weekly earnings in the save".

### Task 2: O ranking no servidor (leaderstats, ganho da semana, DataStore, avisos)

**Files:**
- Create: `avenida/src/ServerScriptService/Game/Ranking.luau`
- Modify: `Main.server.luau` (`"Ranking"` no `SYSTEMS`, depois de `"Economy"`), `Game/Economy.luau` (chama
  `Ranking.Earned` na renda da base e no cofre parado; o `Push` avisa `Ranking.Changed`), `Game/Carry.luau` (entrega),
  `Game/Invasion.luau` (parte do invasor), `Shared/Strings.luau`, `avenida/tools/smoke/game_check.py` (bloco novo)
- Test: `game_check.py` (linhas do bloco "ranking") e o teste offline das linhas, se o `game_check` tiver (como o do
  `police_check`)

**Interfaces:**
- Consumes: `RankingRules` (Task 1).
- Produces:
  - `Ranking.Earned(player, amount)`; `Ranking.Changed(player)` (atualiza a `leaderstats` e marca para gravar);
    `Ranking.OnPlayerRemoving(player)` (grava uma vez).
  - `ReplicatedStorage.Ranking` (Folder) com os atributos `Now` e `Week` (texto JSON: `{ {Id, Name, Value}, ... }`, até 10) e
    `UpdatedAt`. As telas leem isso (Task 3).
  - Aviso `RANKING_ENTERED` ("{name} entrou no Top 10 dos mais ricos!") para todo o servidor, por `NotifyAll`, só para quem está
    neste servidor e entrou agora; `RANKING_ENTERED_WEEK` para o da semana. Analytics `TopNow` / `TopWeek`.
  - Nos testes ao vivo, os nomes dos stores levam o sufixo `"_check"` (nunca gravar no store de verdade numa conferência).

- [ ] **Step 1: Testes que falham** (linhas do `game_check`, bloco "ranking"): `leaderstats.Dinheiro` = carteira + cofre e muda
  quando o dinheiro muda; entrega soma no ganho da semana, `Collect` não soma, comprar não diminui; "semana virou" (chave velha no
  save: zera e conta na nova); gravar e ler com o store `_check` traz o jogador falso no Top; "saiu e gravou"; "ranking com
  DataStore falhando" (um store falso que dá erro: nada quebra e o `Now` fica o de antes); aviso só para quem entrou.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints e o `game_check.py`.
- [ ] **Step 5: Foto** `59_ranking_lista.jpg` (a lista do canto, posada). **Commit:**
  "avenida: richest players ranking on the server (player list, weekly earnings, top 10 stores)".

### Task 3: Os painéis na praça e o boneco do primeiro lugar

**Files:**
- Create: `avenida/art/blender/Ranking.py` (`PainelRanking` e `Coroa`), `avenida/src/StarterPlayer/StarterPlayerScripts/RankingBoards.luau`
- Modify: o gerador da praça (dois painéis lado a lado perto do disco de nascer, sem atrapalhar caminho, de frente para quem
  nasce, com `SurfaceGui` e as linhas), `Config.Models`, `models.json`, `Game/Ranking.luau` (o boneco do primeiro),
  `Shared/Strings.luau` (`RANKING_TITLE_NOW` = "OS MAIS RICOS", `RANKING_TITLE_WEEK` = "OS QUE MAIS GANHARAM NA SEMANA",
  `RANKING_LOADING`)
- Test: `avenida/tests/test_ranking_boards.py`, `game_check.py` (linhas novas)

**Interfaces:**
- Consumes: `ReplicatedStorage.Ranking` (Task 2).
- Produces:
  - **Mapa:** pasta `Workspace.Map.Ranking` com `Board_Now` e `Board_Week` (âncoras `PainelRanking`), cada uma com uma peça
    `Screen` (com `SurfaceGui`, título por `TextKey`, 10 linhas vazias) e um ponto `Statue` (só no `Board_Now`).
  - **Tela:** `RankingBoards` escreve posição, nome e `RankingRules.Short(valor)` em cada linha quando os atributos mudam;
    "Carregando..." enquanto não há leitura.
  - **Servidor:** o boneco do primeiro do `Now` em pé no `Statue` (montado pela descrição de roupa do Roblox, como os
    seguranças), ancorado, sem colisão, com a `Coroa`; troca quando o primeiro muda; sem roupa, boneco simples com a coroa.

- [ ] **Step 1: Testes que falham:** `test_ranking_boards.py` (os 2 painéis existem na praça, de frente para o disco, fora das
  pistas e do caminho do disco às saídas; no máximo 12 peças no total; os modelos ≤ 1.200 triângulos com `Pivot`; as travas de
  peso passam); linhas do `game_check`: "painel recebe as linhas" e "boneco do primeiro sem roupa".
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** modelar (painel redondo, de desenho, com moldura dourada; coroa redonda), enviar (`roblox_assets.py upload`),
  pôr os ids, montar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints, `game_check.py`, `models_check.py` e `swaps_check.py`.
- [ ] **Step 5: Foto** `60_ranking_paineis.jpg` (os dois painéis na praça, com linhas de exemplo, posados). **Commit:**
  "avenida: ranking boards in the plaza with the crowned first place".

### Task 4: Fechamento do ranking

**Files:**
- Modify: `avenida/LEIA-ME.md` (lista de teste: a lista do canto com 2 jogadores, o painel depois de alguns minutos, o aviso de
  Top 10, a virada da semana), `avenida/docs/decisoes-e-pendencias.md`, `folhas_fase3.py` e `album_fase3.pdf` (folha
  `61_ranking.jpg`)

- [ ] **Step 1:** rodar os comandos e os checks `game_check.py`, `guards_check.py`, `police_check.py`, `swaps_check.py`,
  `models_check.py` e `terrain_check.py`, todos com 0 falhas.
- [ ] **Step 2:** fazer a folha final e o álbum; mandar ao dono.
- [ ] **Step 3:** perguntar ao dono se pode publicar (pode ir junto com o acabamento do mapa); com o "sim", publicar e conferir no
  ar (incluindo o painel lendo o Top 10 de verdade).
- [ ] **Step 4: Commit:** "avenida: ranking closed (checks, docs, photos)".
