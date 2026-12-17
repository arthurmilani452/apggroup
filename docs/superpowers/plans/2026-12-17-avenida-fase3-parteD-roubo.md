# Avenida do Assalto, fase 3, parte D: roubo com cara de filme — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dar ao roubo cara de filme (caixa, alarme, malote, cutscene), pôr o estoque das lojas num relógio de 5 minutos do
servidor, fazer os 26 itens das vitrines poderem ser roubados por raridade e pôr para funcionar a esteira de velocidade de
cada base, com sons e fotos para o dono.

**Architecture:**
- **Regras puras no Lune, servidor manda:** três módulos novos em `Shared` (`StockRules`, `LootRules`, `TreadmillRules`)
  guardam as contas; os módulos novos do servidor (`ShopStock`, `Loot`, `Treadmill`, em `ServerScriptService/Game`, na
  lista `SYSTEMS` do `Main.server.luau`) decidem tudo e publicam o estado em **atributos** que a tela lê.
- **Efeitos só na tela:** um módulo novo do cliente, `RobberyFX`, faz a animação do caixa e do item, a gaveta, as notas, o
  anel e o "tchaching" para quem estiver perto; o resto entra no `FX`, no `Juice` e no `Cutscenes` que já existem.
- **Carregar item = carregar malote:** o `Carry` ganha o tipo `"loot"`, com o modelo do item nas costas.
- **A esteira substitui a melhoria de Velocidade** de hoje (`Config.Upgrades.Speed`), com migração que mantém a velocidade de
  quem já comprou (decisão abaixo).

**Tech Stack:** Luau (Roblox), Python 3 (gerador), Blender 5.x (`bpy`, só a gaveta da caixa), Pillow, three.js + Playwright
(prévia e folhas), Lune, pytest, selene, Open Cloud (Assets e Luau Execution), Higgsfield (sons).

**Spec:** `docs/superpowers/specs/2026-12-16-avenida-fase3-design.md`, parte D (o botão de opinião já foi feito na parte A).
O mapa de hoje está em `avenida/docs/decisoes-e-pendencias.md` (R24–R52) e no `LEIA-ME`.

## Decisões deste plano (o dono pode desfazer)

- **D-1. A esteira substitui a Velocidade.** As duas juntas passariam de 32 (a Velocidade dá até +12). A linha "Velocidade"
  do painel da base vira "Esteira" (tier 1 a 5). Migração no carregamento: quem tem `Speed = s` começa com
  `Treadmill.Level = 10 × s` (mesma velocidade, porque 10 níveis × 0,2 = 2 = 1 nível antigo) e `Speed` vai a 0. O
  `Fôlego` (`Stamina`) não muda. Custo se errada: voltar a linha e somar as duas velocidades.
- **D-2. Números da esteira:** os da spec (os mais novos, "não pode ser fácil"): nível n pede `30 × 1,08^n` de barra,
  +0,2 de velocidade por nível, 80 níveis (16 → 32), a barra enche **1 por segundo** correndo na esteira 1, vezes a taxa do
  tier (1; 1,5; 2; 3; 4), tiers 2 a 5 por $25K, $250K, $2,5M e $25M. Conta: 80 níveis pedem ≈ 190 mil de barra ≈ 13 h na
  esteira 5 e ≈ 53 h na 1, como a spec diz.
- **D-3. Itens têm estoque próprio:** cada item sai uma vez por rodada e **não** gasta os 3 roubos de caixa da loja, nem tem
  o "Reabre" por jogador. O Lendário só existe na rodada em que sai nos 20%.
- **D-4. O alarme do item dispara ao começar a segurar E,** como o do caixa hoje.
- **D-5. "Perseguido"** é o atributo `Chased` (boolean) no **jogador**: o `Guards` liga enquanto algum segurança o tiver
  como alvo; a parte C (polícia) usa o mesmo atributo.
- **D-6. A gaveta** é uma peça nova do modelo `Caixa` do Blender, com rótulo `Gaveta`; sem ela, a animação só pula a
  gaveta.
- **D-7. Interface mínima no estilo de hoje** (a parte B refaz): um chip no topo com o relógio e o estoque da loja da zona
  onde o jogador está.

## Global Constraints

- **O servidor decide tudo que vale dinheiro** (estoque, item, valor, nível da esteira, compra); a tela só mostra e anima.
- **Números no Config:**
  - `Config.ShopStock = { Round = 300, PerRound = 3 }`;
  - `Config.Loot = { Hold = { Comum = 1.5, Raro = 2.5, Epico = 4, Lendario = 6 }, Value = { Comum = 0.5, Raro = 1.5, Epico = 4, Lendario = 12 }, LegendaryChance = 0.2, Glow = { Comum = {80, 220, 100}, Raro = {70, 140, 255}, Epico = {175, 90, 255}, Lendario = {255, 200, 50} } }`;
  - `Config.Treadmill = { Base = 16, Per = 0.2, MaxLevel = 80, NeedBase = 30, NeedGrowth = 1.08, FillPerSecond = 1, Tiers = { { Price = 0, Rate = 1 }, { Price = 25000, Rate = 1.5 }, { Price = 250000, Rate = 2 }, { Price = 2500000, Rate = 3 }, { Price = 25000000, Rate = 4 } } }`.
- **Valor de um item:** `math.floor(Config.Shops[shopId].Money × Config.Loot.Value[rarity])`.
- **Raridades** com os ids de hoje: `"Comum" | "Raro" | "Epico" | "Lendario"` (os do `LootSpots`).
- **Textos** só por chave do `Shared/Strings.luau`, em PT e EN (o `test_strings_used.py` confere); o servidor manda chaves pelo
  `Registry.Remotes.NotifyPlayer/NotifyAll`.
- **Efeito trocável pelo VFX Studio:** todo efeito novo passa pelo `FX.Play(name, ...)`, que já usa `ReplicatedStorage/VFX/<name>`
  no lugar do feito no código.
- **Nenhuma cutscene com o jogador perseguido** (`Chased`), nocauteado ou com o alarme de invasão (o `calm()` de hoje).
- **"Gráficos baixos"** (`LowGfx`) corta partículas e notas voando pela metade, como o `fancy` do `FX`.
- **O nome do DataStore nunca muda;** campos novos entram no `Data.defaultData()` (o `fill()` completa quem já tem save).
- **Testes que têm de passar ao fim de cada tarefa:** `~/.local/bin/lune run avenida/tests/run`, `python3 -m pytest -q avenida`,
  `selene avenida/src` (da raiz), `python3 avenida/builder/build.py`; e, nas tarefas com servidor, o
  `python3 avenida/tools/smoke/game_check.py` (os specs novos rodam lá sozinhos).
- **Commits:** na branch `claude/awesome-tesla-ey147e`, terminando com:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Pqt9fzfRJgc5dxSdMgNt2X
  ```
- **Fotos para o dono:** toda tarefa com resultado visível termina com uma folha no estilo da Task 36a
  (`avenida/tools/preview/folhas_fase3.py`, uma entrada nova por folha) em `avenida/art/fase3/`, com o nome dito na tarefa.
  O que só acontece no jogo (tela, efeito) entra como quadro posado da prévia ou desenho do Pillow, dito na legenda.
- **Nada de publicar** sem o "sim" do dono (a última tarefa pergunta).

## Review Focus

1. **Virada da rodada no meio de um roubo:** quem começou a segurar E com estoque e termina depois da virada (ou o
   contrário) — o servidor confere o estoque na hora do `Triggered`, com a rodada daquele instante. Teste: Task 1,
   `stock_spec` "virada no meio".
2. **Dois jogadores no último estoque ao mesmo tempo:** só um leva; o outro recebe "FECHADA" sem perder nada. Teste: Task 1,
   `stock_spec` "último estoque".
3. **Item pego duas vezes / Lendário que não saiu:** o servidor recusa pegar item já pego na rodada ou Lendário ausente, mesmo
   com o prompt ainda na tela de alguém. Teste: Task 4, `loot_spec`.
4. **Velocidade nova contra a trava de teleporte do malote:** com 32 de velocidade e malote (×0,75) a entrega não pode cair
   no "rápido demais". Teste: Task 3, `carry_spec` "velocidade máxima entrega".
5. **Quem já comprou Velocidade não perde nada:** o save antigo com `Speed = 6` abre com a mesma velocidade de antes.
   Teste: Task 5, `treadmill_spec` "migração".

---

### Task 1: Estoque das lojas e relógio do servidor

**Files:**
- Create: `avenida/src/ReplicatedStorage/Shared/StockRules.luau`, `avenida/src/ServerScriptService/Game/ShopStock.luau`
- Modify: `Game/Shops.luau` (confere e gasta o estoque), `Main.server.luau` (`SYSTEMS` + `"ShopStock"` antes de `"Shops"`),
  `Shared/Config.luau`, `Shared/Strings.luau`, `StarterPlayerScripts/PromptFilter.luau` (esconde o prompt de loja fechada),
  `avenida/builder/shops.py` (placa "FECHADO" apagada na porta de cada loja)
- Test: `avenida/tests/stock_spec.luau`, `avenida/tests/test_stock.py`

**Interfaces:**
- Produces:
  - `StockRules.RoundAt(now: number, round: number): (index: number, endsAt: number)` — rodadas contadas de 0 em
    `now // round`.
  - `StockRules.New(index: number, perRound: number, shopIds: {string}): State` e `StockRules.Left(state, shopId): number`.
  - `StockRules.CanTake(state, shopId: string, exempt: boolean): boolean` e `StockRules.Take(state, shopId, exempt): boolean`
    (gasta 1 e devolve true; `exempt` = tutorial na Pastelaria: nunca bloqueia nem gasta).
  - `ShopStock.Round(): (index: number, endsAt: number)`, `ShopStock.CanRob(player, shopId): boolean`,
    `ShopStock.Take(player, shopId): boolean`, `ShopStock.OnRound(callback: (index: number) -> ())` (a Task 4 usa).
  - Atributos: em `Workspace.Shops` o `RoundEndsAt` (hora do servidor, `workspace:GetServerTimeNow()`); em cada loja
    (`Workspace.Shops.<Loja>`) `Stock` (número) e `Closed` (boolean); no `Register` o mesmo `Closed`.
- Consumes: `Shops` de hoje (`onHoldBegan`, `onTriggered`), o atributo `Tutorial` do jogador (< 6 = no tutorial),
  `Config.Tutorial.TargetShop`.

- [ ] **Step 1: Testes que falham.** `stock_spec.luau`: `RoundAt(0, 300)` = `(0, 300)`; `RoundAt(299.9, 300)` = `(0, 300)`;
  `RoundAt(300, 300)` = `(1, 600)`; três `Take` deixam `Left = 0` e o quarto devolve false; `Take` com `exempt` não gasta;
  "último estoque": com `Left = 1`, o primeiro `Take` true e o segundo false; "virada no meio": `New` da rodada seguinte
  volta a 3. `test_stock.py`: o `Config.ShopStock` com `Round = 300, PerRound = 3`; cada loja gerada tem a placa
  `FechadoSign` (invisível, sem colisão, `TextKey = "SHOP_FECHADA"`) virada para a rua.
- [ ] **Step 2:** rodar o Lune e o pytest. Esperado: FALHA (módulo e placa não existem).
- [ ] **Step 3: Implementar.** `ShopStock` cria o estado da rodada no `Init`, vira a rodada num `task` que acorda no
  `endsAt`, repõe `Stock`/`Closed` e chama os `OnRound`. O `Shops` chama `ShopStock.CanRob` no `onHoldBegan` (recusa com
  `SHOP_FECHADA`) e `ShopStock.Take` no `onTriggered` antes do `Carry.Give` (se false: notifica e não dá malote). O
  `PromptFilter` esconde o prompt quando o `Register` tem `Closed`, menos para quem está no tutorial e a loja é a
  `TargetShop`. A placa e uma luz vermelha da porta acendem com `Closed`.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`. Esperado: tudo passa; o spec novo roda no Roblox.
- [ ] **Step 5: Foto** `31_estoque.jpg`: a porta da Pastelaria aberta e FECHADA (prévia, quadro posado). **Commit:**
  "avenida: shop stock round (5 min, 3 per shop, closed sign)".

### Task 2: Relógio e estoque no topo da tela

**Files:**
- Modify: `StarterPlayerScripts/Hud.luau` (chip novo), `StarterPlayerScripts/ClientMain.client.luau` (`layoutTop`),
  `Shared/StockRules.luau` (`Dots`), `Shared/Strings.luau`, `Shared/Config.luau` (`Config.UI.Stock`)
- Test: `avenida/tests/hud_stock_spec.luau` (só a parte pura: texto do relógio e as bolinhas)

**Interfaces:**
- Consumes: os atributos da Task 1 e `ZoneLight.Current()`; a loja da zona é a que tem o mesmo número de zona no
  `Config.Shops` (o campo que liga loja e zona hoje; se não houver, a ordem das lojas é a das zonas 1 a 5).
- Produces: `StockRules.Dots(left: number, per: number): string` (ex.: `"●●○"`), usado aqui e na placa.

- [ ] **Step 1: Teste que falha.** `Dots(2, 3) == "●●○"`, `Dots(0, 3) == "○○○"`; o texto `HUD_STOCK_TIMER` com
  `{time = "4:32"}` vira "Lojas reabastecem em 4:32" (PT) e "Shops restock in 4:32" (EN).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** o chip mostra o relógio (`RoundEndsAt − GetServerTimeNow()`, `Locale.Time`), uma vez por segundo, e embaixo
  o nome e as bolinhas da loja da zona onde o jogador está (some na praça); "FECHADA" em vermelho quando `Stock = 0`.
- [ ] **Step 4:** rodar os quatro comandos. Esperado: passa.
- [ ] **Step 5: Foto** `32_relogio.jpg` (desenho do chip no Pillow, nos tamanhos do `Config.UI`, aberto e FECHADA).
  **Commit:** "avenida: restock timer and shop stock on the HUD".

### Task 3: Carregar item como o malote

**Files:**
- Modify: `Game/Carry.luau` (tipo `"loot"`), `Shared/CarryRules.luau`, `Shared/Config.luau` (`Config.Carry.ItemBackSize`)
- Test: `avenida/tests/carry_spec.luau` (casos novos)

**Interfaces:**
- Produces: `Carry.Give(player, { Kind = "loot", Amount, ShopId, Item, Rarity })`; nas costas vai um clone de
  `Models3D.Item<Item>` escalado para caber em `Config.Carry.ItemBackSize` (sem modelo: o malote de hoje); no chão, o drop
  guarda `Kind`, `Item` e `Rarity` e devolve o mesmo registro ao pegar; na entrega, o `deliver` paga o `Amount`, soma
  `Stats.Loot` (campo novo no `defaultData`) e dispara o `Event "Delivered"` com `item` e `rarity`.
- Consumes: o `Carry` de hoje (`makeBag`, `attachBack`, `deliver`, `Drop`).

- [ ] **Step 1: Testes que falham.** `carry_spec`: um registro `"loot"` é aceito; `CarryRules.StatFor("loot") == "Loot"`,
  `StatFor("shop") == "Robberies"`, `StatFor("invasion") == "Invasions"`; "velocidade máxima entrega":
  `MinDeliveryTime(d, 32 × 0.75)` fica abaixo do tempo de correr `d` a essa velocidade.
- [ ] **Step 2:** rodar. Esperado: FALHA (`StatFor` não existe).
- [ ] **Step 3:** implementar `CarryRules.StatFor(kind): string` e usar no `deliver`; o gancho do modelo das costas por tipo.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Commit:** "avenida: carry loot items on the back like the bag".

### Task 4: Itens das vitrines com raridade

**Files:**
- Create: `Shared/LootRules.luau`, `Game/Loot.luau`
- Modify: `Main.server.luau` (`"Loot"` depois de `"ShopStock"`), `Shared/Config.luau` (`Config.Loot`), `Shared/Strings.luau`
  (`PROMPT_GRAB`, `ITEM_<Item>` dos 26, `LOOT_LEGENDARY`, `LOOT_TAKEN`), `avenida/tests/test_strings_used.py`
  (`PREFIX_RULES` para `ITEM_`), `Game/Shops.luau` (exporta o alarme por loja se faltar)
- Test: `avenida/tests/loot_spec.luau`

**Interfaces:**
- Produces:
  - `LootRules.Hold(rarity): number`, `LootRules.Value(shopMoney: number, rarity): number`,
    `LootRules.Roll(index: number, shopId: string): boolean` (Lendário sai nesta rodada? determinístico por rodada e loja,
    pelo `Shared/Rng`, com chance `LegendaryChance`), `LootRules.New(index, spots): State`, `LootRules.CanTake(state, shopId,
    slot): boolean`, `LootRules.Take(state, shopId, slot): boolean`.
  - Em cada `LootItem` (`Workspace.Shops.<Loja>.LootItems`): um `ProximityPrompt` com `HoldDuration = Hold(rarity)`,
    `For = "All"`, `ActionKey = "PROMPT_GRAB"`, `ObjectKey = "ITEM_<Item>"`; atributo `Taken` (boolean); a `ItemLight` com a cor
    de `Config.Loot.Glow[rarity]`.
- Consumes: `ShopStock.OnRound`, `Shops.StartAlarm(shopId)`, `Carry.Give` (Task 3), `LootSpots`.

- [ ] **Step 1: Testes que falham.** `loot_spec`: `Hold("Lendario") == 6`, `Value(60, "Comum") == 30`,
  `Value(40000, "Lendario") == 480000`; `Roll` dá o mesmo resultado para a mesma rodada e loja; em 10.000 rodadas a taxa fica
  entre 0,18 e 0,22; `Take` de um item já pego devolve false; o Lendário de uma rodada sem sorteio não pode ser pego.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** o `Loot` põe o prompt em cada item; no `PromptButtonHoldBegan` confere distância, nocaute, carregando e
  `CanTake`, e chama `Shops.StartAlarm`; no `Triggered` confere de novo, faz `Take`, esconde o item (o clone do modelo e a luz;
  `Taken = true`) e dá o item pelo `Carry`. Na virada da rodada mostra tudo de novo, sorteia o Lendário de cada loja e, se
  saiu, avisa todo mundo (`NotifyAll("LOOT_LEGENDARY", { shop = ... }, "good")`). O Lendário que não saiu fica escondido.
  `RateLimit` como o do caixa.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Foto** `33_itens.jpg`: a vitrine de cada loja com o brilho de cada raridade e o Lendário (prévia). **Commit:**
  "avenida: showcase items can be stolen by rarity".

### Task 5: Regras da esteira, save e compra

**Files:**
- Create: `Shared/TreadmillRules.luau`
- Modify: `Shared/Config.luau` (`Config.Treadmill`; tira `Config.Upgrades.Speed`), `Shared/Formulas.luau` (`WalkSpeed`),
  `Game/Data.luau` (`Treadmill = { Tier = 1, Level = 0, Bar = 0 }` e a migração D-1), `Shared/PurchaseRules.luau` (tipo
  `"Treadmill"`), `Game/Economy.luau` (`PLOT_KINDS`, `applyMovement`), `StarterPlayerScripts/BasePanel.luau` (linha "Esteira"),
  `Shared/Strings.luau`
- Test: `avenida/tests/treadmill_spec.luau`

**Interfaces:**
- Produces:
  - `TreadmillRules.Need(level: number): number` (barra para ir de `level` a `level + 1`; `nil` no máximo),
  - `TreadmillRules.Speed(level: number): number` (= `Base + Per × level`, até `MaxLevel`),
  - `TreadmillRules.Add(state: {Level, Bar}, amount: number): (levelsGained: number)` (sobe quantos níveis couberem),
  - `TreadmillRules.TierPrice(tier: number): number?` e `TreadmillRules.Rate(tier): number`,
  - `TreadmillRules.Migrate(data)` (D-1), `Formulas.WalkSpeed(treadmillLevel)`.
- Consumes: `Data.defaultData`, `PurchaseRules.Validate/Apply`, `Economy.applyMovement`.

- [ ] **Step 1: Testes que falham.** `Need(1) ≈ 32.4`, `Need(80) == nil`; `Speed(0) == 16`, `Speed(80) == 32`, `Speed(200) == 32`;
  `Add` com barra para 3 níveis sobe 3 e guarda a sobra; soma de `Need(1..80)` / (1 × 4) entre 12 e 14 horas e / 1 entre
  50 e 56 horas; `TierPrice(2) == 25000`, `TierPrice(5) == 25000000`, `TierPrice(6) == nil`; "migração": `{Speed = 6}` vira
  `Treadmill.Level = 60`, `Speed = 0`, e `Speed(60) == 16 + 12`; um save sem `Speed` não muda.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar; o `Data` chama `TreadmillRules.Migrate` no carregamento; a linha "Esteira" do painel compra o
  próximo tier (dentro da própria base, como a casa).
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Commit:** "avenida: treadmill rules, save and tier purchase (replaces the speed upgrade)".

### Task 6: A esteira de verdade na base

**Files:**
- Create: `Game/Treadmill.luau`
- Modify: `Main.server.luau` (`"Treadmill"` depois de `"Plots"` e `"Economy"`), `Game/Plots.luau` (religa a esteira no
  `Rebuild`), `Game/PlotBuilder.luau` (tela na `Console`), `Shared/Strings.luau`, `Shared/Config.luau`
  (`Config.Treadmill.CheckEvery = 0.25`, `MinMove = 0.5`)
- Test: `avenida/tests/treadmill_spec.luau` (casos novos) e uma linha nova no `game_check.py` ("esteira")

**Interfaces:**
- Consumes: `TreadmillRules` (Task 5), `Built.Treadmill` (`Belt`, `Console`, `Screen`) do `PlotBuilder`, `Plots.Of/Rebuild`,
  `Economy.applyMovement`, `Data.Get`.
- Produces: `Treadmill.OnPlot(player)` (o `Plots.Rebuild` chama); `Event "TreadmillLevel"` `{ level, speed }`.

- [ ] **Step 1: Testes que falham.** `treadmill_spec`: `TreadmillRules.Running(moveMagnitude, onBelt, isOwner)` só é true para o
  dono, em cima da esteira e andando (≥ `MinMove`); `game_check` "esteira": um dono falso em cima da `Belt` andando por 2 s
  ganha `2 × FillPerSecond × Rate` de barra (± 1 passo).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** o `Treadmill` olha a cada `CheckEvery` quem está na própria esteira (raio para baixo acertando a `Belt` e
  `Humanoid.MoveDirection`), soma a barra, sobe nível (salva, aplica a velocidade pelo `applyMovement`, manda o
  `Event "TreadmillLevel"`) e põe a `Belt` como esteira rolante (`AssemblyLinearVelocity` contra a direção da corrida, na
  velocidade do dono enquanto ele está nela), para ele correr parado. A tela da `Console` (`SurfaceGui`) mostra o nível, a
  velocidade e a barra; o cliente mostra um aviso "Velocidade +0,2!" no `TreadmillLevel`.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Foto** `34_esteira.jpg`: a esteira da base com a tela (prévia) e o painel com a linha "Esteira" (desenho).
  **Commit:** "avenida: speed treadmill in every base".

### Task 7: Malote na mão: ASSALTO!, câmera e cutscene do primeiro roubo

**Files:**
- Modify: `Game/Guards.luau` (atributo `Chased` no jogador, D-5), `Game/Shops.luau` e `Game/Loot.luau` (mandam
  `Event "Robbed"` `{ shopId, first }` e `FX.Play("Heist", register)`), `Game/Data.luau` (`Stats.ShopsRobbed = {}`),
  `StarterPlayerScripts/Juice.luau` (`Juice.Punch(fov: number, time: number)`, tirado do `Alarm`), `StarterPlayerScripts/Alarm.luau`
  (usa o `Juice.Punch`), `StarterPlayerScripts/Cutscenes.luau` (`Cutscenes.Heist(seconds)` e `calm()` com `Chased`),
  `StarterPlayerScripts/FX.luau` (efeito `Heist`: notas e confete), `StarterPlayerScripts/ClientMain.client.luau`, `Shared/Config.luau`
  (`Config.Cutscenes.Heist = { Seconds = 1.5, Radius = 12, Height = 5, Turn = 200 }`), `Shared/Strings.luau` (`HEIST_TITLE`)
- Test: `avenida/tests/heist_spec.luau`

**Interfaces:**
- Produces: `Juice.Punch`, `Cutscenes.Heist(seconds: number): boolean`, atributo `Chased`.
- Consumes: Tasks 1 e 4 (os dois caminhos de roubo).

- [ ] **Step 1: Teste que falha.** `heist_spec`: uma regra pura `Shared/HeistRules.luau` `HeistRules.FirstTime(robbed: {[string]:
  boolean}, shopId): boolean` e `HeistRules.CutsceneAllowed({ chased, knocked, invasionAlarm, first }): boolean` (só com
  `first` e nenhum dos outros).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** no sucesso, o servidor marca `ShopsRobbed[shopId]` e manda `Robbed`; a tela faz o "ASSALTO!" grande (texto
  da chave `HEIST_TITLE`), o soco de câmera (`Juice.Punch` + `Juice.Shake`) e, se `CutsceneAllowed`, a volta de câmera de
  1,5 s em volta do jogador.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Foto** `35_assalto.jpg` (a cutscene posada na prévia e o "ASSALTO!" desenhado). **Commit:**
  "avenida: heist moment (ASSALTO!, camera punch, first-robbery orbit)".

### Task 8: Segurando E: braços, gaveta, notas, anel e tchaching

**Files:**
- Create: `StarterPlayerScripts/RobberyFX.luau`, `Shared/RobberyRules.luau`
- Modify: `avenida/art/blender/<script da Caixa>` (peça `Gaveta`, D-6; reenvio com `roblox_assets.py update`),
  `StarterPlayerScripts/ClientMain.client.luau` (liga o `RobberyFX` num `pcall`, como os outros), `Shared/Config.luau`
  (`Config.RobberyFX = { Reach = 0.9, DrawerOut = 0.8, Bills = 8, RingRadius = 2.6 }`), `Game/Loot.luau` (atributo `HeldBy` no
  `LootItem`, como o `Register`)
- Test: `avenida/tests/robberyfx_spec.luau`, `avenida/tests/test_blender_models.py` (a `Caixa` tem `Gaveta`)

**Interfaces:**
- Consumes: o atributo `HeldBy` do `Register` e do `LootItem`, o `HoldDuration` do prompt, `FX.Sound`.
- Produces: `RobberyRules.Quarter(elapsed: number, hold: number): number` (0 a 4) e `RobberyRules.ArmPose(t: number): (number,
  number)` (ângulos dos ombros, vai e volta).

- [ ] **Step 1: Testes que falham.** `Quarter(0, 3) == 0`, `Quarter(0.75, 3) == 1`, `Quarter(3, 3) == 4`; `ArmPose` volta ao
  começo a cada ciclo; a `Caixa` no `models.json` tem uma peça `Gaveta_…`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** para todo `Register`/`LootItem` perto com `HeldBy ≠ 0`, cada tela: mexe os braços do boneco de quem segura
  pelo `Motor6D.Transform` (ombros), abre a gaveta (só caixa), faz notas voarem do caixa para a mão (`LowGfx`: metade),
  mostra um anel girando em volta do caixa/item com o progresso e toca o `Tchaching` a cada quarto. Solta tudo quando
  `HeldBy` volta a 0.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Foto** `36_caixa.jpg` (a gaveta aberta, as notas e o anel posados na prévia). **Commit:** "avenida: robbery
  hold cinematic (arms, drawer, bills, ring)".

### Task 9: Alarme com cara de filme

**Files:**
- Modify: `Shared/RobberyRules.luau` (`Inside`), `StarterPlayerScripts/FX.luau` (o `Siren` de hoje: luz da loja vermelha e sirene girando visível),
  `StarterPlayerScripts/ClientMain.client.luau` (borda vermelha da tela), `Shared/Config.luau` (`Config.FX.Siren.Tint`,
  `Config.FX.ScreenEdge`)
- Test: `avenida/tests/alarm_fx_spec.luau`

**Interfaces:**
- Consumes: o efeito `Siren` (`at` = a peça `Alarm`, `extra.duration`), a loja como ancestral com `ShopId`.
- Produces: `RobberyRules.Inside(shopBox: {CFrame, Size}, point: Vector3): boolean` para a borda da tela.

- [ ] **Step 1: Teste que falha.** `Inside` dentro, fora e na parede.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** no `Siren`: as luzes da loja ficam vermelhas pelo `duration` e voltam à cor de antes; um farol vermelho gira
  na peça `Alarm`; quem está dentro da loja vê a borda da tela piscando em vermelho (some ao sair ou no fim).
- [ ] **Step 4:** rodar os quatro comandos.
- [ ] **Step 5: Foto** `37_alarme.jpg` (a loja vermelha posada). **Commit:** "avenida: cinematic shop alarm".

### Task 10: Sons dos efeitos

**Antes de começar:** quem coordena gera os sons pelo Higgsfield (o dono aprovou créditos) e põe em `avenida/art/sons/fx/`:
`tchaching`, `gaveta`, `notas`, `sirene` (laço), `assalto`, `pegar_comum`, `pegar_raro`, `pegar_epico`, `pegar_lendario`,
`lendario_apareceu`, `esteira` (laço), `nivel`, `fechada`. A tarefa começa com os arquivos lá.

**Files:**
- Modify: `avenida/art/sons/make.py` (normaliza os efeitos em −18 LUFS e o laço da sirene sem emenda), `Shared/AssetIds.luau`,
  `Shared/Config.luau` (`Config.Sounds`: `Tchaching`, `Gaveta`, `Notas`, `Siren`, `Heist`, `Grab_<raridade>`, `Legendary`,
  `Treadmill`, `LevelUp`, `ShopClosed`), os pontos que tocam cada um (Tasks 1, 4, 6, 7, 8, 9)
- Test: `avenida/tests/test_sons.py` (casos novos)

- [ ] **Step 1: Teste que falha.** Toda chave de som nova do `Config.Sounds` tem um `rbxassetid://` do `AssetIds` e um arquivo
  em `art/sons/fx/`; o volume de cada um entre −20 e −16 LUFS.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** processar, enviar (`--kind audio`, grupo 869887016, conferir `Approved`) e ligar cada som onde o efeito
  acontece.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Commit:** "avenida: robbery, loot, alarm and treadmill sounds".

### Task 11: Fechamento da parte D

**Files:**
- Modify: `avenida/LEIA-ME.md` (lista de teste no Studio: roubar até FECHADA, relógio, item de cada raridade e o Lendário,
  malote e item nas costas, esteira subindo de nível, cutscene só no primeiro roubo e nunca perseguido, sons),
  `avenida/docs/decisoes-e-pendencias.md` (D-1 a D-7 e as decisões das tarefas), `avenida/tools/preview/folhas_fase3.py` e
  o `album_fase3.pdf` (páginas da parte D)

- [ ] **Step 1:** rodar os quatro comandos e `game_check.py`, `guards_check.py`, `swaps_check.py`, `models_check.py`,
  `terrain_check.py`: 0 falhas.
- [ ] **Step 2:** folha final `38_parte_d.jpg` e o álbum com as páginas novas; mandar ao dono.
- [ ] **Step 3:** perguntar ao dono se pode publicar; com o "sim", publicar como na Task 36 da parte A e conferir no ar.
- [ ] **Step 4: Commit:** "avenida: phase 3 part D closed (checks, docs, photos)".
