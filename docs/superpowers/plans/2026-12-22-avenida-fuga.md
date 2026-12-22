# Avenida do Assalto: ferramentas de fuga e esconderijos — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** dar a quem carrega malote ou item jeitos espertos de fugir da polícia e dos seguranças: bomba de fumaça e casca de
banana (de usar e acabar), skate (compra uma vez, liga e desliga), esconderijos nas lixeiras e arbustos e túneis pelos bueiros
das zonas 2 a 5, com animações e cenas curtas, e tudo comprado na aba nova "Fuga" do ferro-velho.

**Architecture:**
- **Regras puras no Lune.** `Shared/EscapeRules.luau` guarda as contas (sumido, rastro frio, raio de escolha, poder esconder,
  poder largar banana, velocidade do skate, "escapou"). O `PoliceRules` ganha dois campos na `Person`.
- **Um sistema novo no servidor**, `Game/Escape.luau`: estado de cada jogador (sumido, rastro frio, skate, esconderijo), o
  remoto `Escape`, as cascas no chão e os esconderijos. A polícia, os seguranças e o combate perguntam a ele.
- **Velocidade num lugar só:** `Economy.RefreshSpeed(player)` passa a ser quem escreve a velocidade base (esteira + skate),
  com ou sem malote.
- **Tela:** uma barrinha de ação (`EscapeBar.luau`) e a aba "Fuga" no `JunkShop`, no estilo de hoje (a parte B troca depois).
- **Mapa:** o gerador marca as lixeiras e arbustos que viram esconderijo (`Workspace.Map.Hideouts`).
- **Blender:** bomba, casca, skate e as versões "esconderijo" da lixeira e do arbusto, pelo caminho de sempre.

**Tech Stack:** Luau (Roblox), Python 3 (o gerador), Blender 5.x (`bpy`), Pillow/three.js/Playwright (prévia e folhas),
Lune, pytest, selene, Open Cloud (Assets e Luau Execution).

**Spec:** `docs/superpowers/specs/2026-12-22-avenida-fuga-design.md` (com as decisões F-1 a F-7). A v12 (polícia) está no ar;
o plano da polícia (`docs/superpowers/plans/2026-12-18-avenida-fase3-parteC-policia.md`) explica `PoliceRules`, `Police`,
`Chase` e `police_check`.

## Global Constraints

- **O servidor decide** quem tem item, quem usa, quem some, quem escorrega e quem pode ser alvo; a tela só mostra e anima.
- **Números no Config** (todos ajustáveis pelo dono):
  ```
  Config.Escape = {
    Smoke  = { Price = 2500, Max = 3, Cloud = 6, Radius = 25, After = 4 },
    Banana = { Price = 800, Max = 3, Slip = 2, Life = 20, OnGround = 2, Trigger = 1.5 },
    Skate  = { Price = 60000, Bonus = 3, FallTime = 3 },
    Hide   = { Max = 20, Grace = 1.5, Cooldown = 30, Seen = 8, Step = 4, PerZone = { 4, 6 }, Zones = { 2, 3, 4, 5 } },
    Sewer  = { Travel = 2, Cooldown = 30, MinPerZone = 2 },
    Cold   = { Time = 10, Radius = 15 },
    EscapedAfter = 15,
    UseRate = 4, -- pedidos ao remoto Escape por segundo por jogador
    Keys = { Smoke = "F", Banana = "G", Skate = "B" },
  }
  ```
- **Contra quem vale:** policiais e seguranças, do jeito que cada um persegue hoje. Outros jogadores não são afetados por
  fumaça nem escorregam na banana.
- **Nada de roubar sem risco (F-4):** usar fumaça ou entrar num esconderijo solta o caixa ou a vitrine que o jogador segurava.
- **Lugares sem efeito:** banana não cai na praça nem nas bases (`PoliceRules.Safe`); skate não liga dentro das bases.
- **O tempo do malote (`Config.Carry.MaxCarry` = 180 s) continua correndo escondido.**
- **Save:** `profile.Escape = { Smoke = 0, Banana = 0, Skate = false }`, com padrão pelo `Data` (reconcile). O nome do
  DataStore nunca muda.
- **Textos** só por chave do `Shared/Strings.luau`, em PT e EN (o `test_strings_used.py` confere). O servidor manda chaves
  pelo `Registry.Remotes.NotifyPlayer`.
- **Efeitos** pelo `FX.Play(name, ...)`; "gráficos baixos" (`LowGfx`) corta partícula e luz.
- **Modelos do Blender:** nome `<Label>_<RRGGBB>[_<Material>]`, com `Pivot`; `art/blender/out/models.json`; envio por
  `tools/roblox_assets.py upload ... --creator group:869887016 --kind model`; sem modelo, fica a versão em blocos.
- **Peso:** as travas de sempre (`test_part_budget` ≤ 10.000 peças, `test_swap_triangle_budget` ≤ 600.000 por vista).
- **Testes que têm de passar ao fim de cada tarefa:** `~/.local/bin/lune run avenida/tests/run`; `python3 -m pytest -q avenida`;
  `selene avenida/src`; `python3 avenida/builder/build.py`; nas tarefas com servidor, `game_check.py` e `police_check.py`
  (cada script abaixo de 1.000.000 bytes).
- **Commits** na branch `claude/awesome-tesla-ey147e`, terminando com:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Pqt9fzfRJgc5dxSdMgNt2X
  ```
- **Fotos para o dono:** toda tarefa visível termina com uma folha em `avenida/art/fase3/` pelo `folhas_fase3.py`
  (`DESENHOS["chave"] = fn`, estendido, nunca trocado), legendas em português simples, só o que o quadro mostra, "Posado*" nos
  quadros posados.
- **Nada de publicar** sem o "sim" do dono.

- **Ferramentas do dono (22/12):** ele quer as animações, cenas e efeitos no VFX Studio, no Moon Animator e no editor de animação do
  Roblox. Os três rodam só no Studio do computador dele, então cada um tem um lugar que recebe a versão dele, e a nossa, por código,
  vale enquanto ela não chega: efeitos em `ReplicatedStorage/VFX/<Nome>` (pelo `FX.Play`), corpo em `Config.Animations.<Clipe>` (o ID
  publicado no grupo dono do jogo; `BodyAnim.Play`), câmera das cenas em `ReplicatedStorage/CameraPaths/<Nome>`.
- **Aviso de animação:** `Remotes.Event:FireAllClients("EscapeAnim", { Kind, UserId?, Model?, At, To?, Seconds?, Place? })`; a tela
  toca pelo `EscapeFX.On(data)`. As Tasks 7 (telas) e 8 (Blender) andam em cópias separadas; esta trilha faz o servidor e a barrinha.

## Review Focus

1. **Jogador sai do jogo escondido, no skate ou com casca no chão.** O esconderijo fica livre, as cascas dele somem e nada
   fica preso. Teste: Task 5, `escape_check` linha "saiu escondido"; Task 4, linha "cascas somem quando o dono sai".
2. **Usar sem ter, ou comprar acima do máximo, ou pedir rápido demais.** Recusa com a chave certa, sem cobrar nem gastar.
   Teste: Task 2, `purchase_spec` "fuga no máximo"; Task 3, `escape_check` "sem fumaça" e "pedido rápido demais".
3. **Dois jogadores no mesmo esconderijo ao mesmo tempo.** Só um entra; o outro recebe "Tem alguém aí". Teste: Task 5,
   `escape_check` "esconderijo ocupado".
4. **Nocauteado tenta usar ou se esconder; nocauteado no skate.** Recusa; o nocaute desliga o skate. Teste: Task 3,
   `escape_spec` "nocauteado não usa"; Task 4, `escape_check` "nocaute desliga o skate".
5. **O rastro frio acaba e o jogador está colado no policial.** O policial volta a perseguir na hora; longe (mais que 15 e
   menos que 50 studs) só depois dos 10 s. Teste: Task 1, `police_spec` "raio do rastro frio"; Task 3, `escape_check`.

---

### Task 1: Regras da fuga (puras) e o alvo da polícia

**Files:**
- Create: `avenida/src/ReplicatedStorage/Shared/EscapeRules.luau`
- Modify: `avenida/src/ReplicatedStorage/Shared/Config.luau` (`Config.Escape`, como nos Global Constraints;
  `Config.Analytics.EscapeBuy = "fuga_compra"`, `EscapeUse = "fuga_uso"`, `Hide = "esconderijo"`, `Escaped = "fugiu"`),
  `avenida/src/ReplicatedStorage/Shared/PoliceRules.luau` (`Person`)
- Test: `avenida/tests/escape_spec.luau` (e o `run.luau`), `avenida/tests/police_spec.luau`

**Interfaces:**
- Produces:
  - `EscapeRules.State(s: { VanishUntil: number?, ColdUntil: number? }, now: number) -> "vanished" | "cold" | nil`
  - `EscapeRules.PickRadius(state: string?) -> number` — `"vanished"` → 0; `"cold"` → `Config.Escape.Cold.Radius`;
    nil → `Config.Police.ChaseRadius`
  - `EscapeRules.AfterSmoke(now) -> (vanishUntil: number, coldUntil: number)` — `now + Cloud + After`, e `+ Cold.Time` depois
  - `EscapeRules.AfterHide(now) -> (vanishUntil, coldUntil)` — ao sair: `now + Grace`, e `+ Cold.Time` depois
  - `EscapeRules.CanUse(kind: "Smoke"|"Banana", count: number, knocked: boolean, hidden: boolean) -> (boolean, string?)`
    — motivos `"ESCAPE_NONE"`, `"ESCAPE_KNOCKED"`, `"ESCAPE_HIDDEN"`
  - `EscapeRules.CanHide(p: { Knocked, Hidden, CooldownUntil: number?, SeenDist: number?, Occupied: boolean }, now)
    -> (boolean, string?)` — motivos `"HIDE_KNOCKED"`, `"HIDE_ALREADY"`, `"HIDE_WAIT"`, `"HIDE_SEEN"` (alguém a até
    `Hide.Seen`), `"HIDE_BUSY"`
  - `EscapeRules.CanBanana(onGround: number, safe: boolean) -> (boolean, string?)` — `"BANANA_LIMIT"`, `"BANANA_NOT_HERE"`
  - `EscapeRules.SkateBonus(on: boolean, fallenUntil: number?, inBase: boolean, now) -> number` — `Skate.Bonus` ou 0
  - `EscapeRules.Escaped(usedAt: number, lastChasedAt: number?, now) -> boolean` — verdade quando passaram
    `EscapedAfter` s desde o uso sem ninguém perseguir depois do uso
  - `PoliceRules.Person` ganha `Vanished: boolean?` e `PickRadius: number?`. `eligible` recusa `Vanished`; a escolha de quem
    carrega usa `person.PickRadius or P.ChaseRadius`; quem está sumido não é escolhido nem como atacante nem como quem segura o
    caixa.

- [ ] **Step 1: Testes que falham.**
  - `escape_spec`: cada função acima, com os números do Config (fumaça: sumido até `now + 10`, frio até `now + 20`;
    esconderijo: sumido até `now + 1.5`, frio até `now + 11.5`; `PickRadius` 0/15/50; skate 3 fora da base, 0 na base, 0 caído;
    `Escaped` falso aos 14 s e verdadeiro aos 15 s sem perseguição; falso se alguém perseguiu depois do uso).
  - `police_spec`: "sumido não é alvo" (carregando, a 5 studs); "raio do rastro frio" (com `PickRadius = 15`: a 14 é alvo, a 16
    não; sem `PickRadius`: a 49 é alvo); "atacante sumido não é alvo"; "quem segura o caixa sumido não é alvo".
- [ ] **Step 2:** rodar o Lune. Esperado: FALHA.
- [ ] **Step 3:** implementar `EscapeRules`, o `Config.Escape` e os dois campos do `PoliceRules`.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Commit:** "avenida: escape rules (smoke, banana, skate, hideouts) and the police target filter".

### Task 2: Save, compra e a aba "Fuga" do ferro-velho

**Files:**
- Modify: `Game/Data.luau` (padrão `Escape = { Smoke = 0, Banana = 0, Skate = false }`), `Shared/PurchaseRules.luau`
  (tipo `"Escape"`), `Game/Economy.luau` (`handleBuy` aplica a compra; o snapshot do `State` leva `Escape`),
  `StarterPlayerScripts/JunkShop.luau` (aba "Fuga"), `Shared/Strings.luau`
- Test: `avenida/tests/purchase_spec.luau`, `avenida/tests/test_strings_used.py` (passa sozinho)

**Interfaces:**
- Produces:
  - `PurchaseRules.Validate(profile, "Escape", id: "Smoke"|"Banana"|"Skate")` → `(ok, custo, motivo)`; motivos novos
    `"ESCAPE_MAX"` (já tem `Max`) e `"ESCAPE_OWNED"` (skate já comprado).
  - Compra aplicada: `Smoke`/`Banana` +1; `Skate = true`.
  - Analytics `EscapeBuy` (`item`, `price`) a cada compra.
  - Snapshot `State`: `snap.Escape = { Smoke, Banana, Skate }`.
  - Chaves: `ESCAPE_TAB`, `ESCAPE_SMOKE`, `ESCAPE_SMOKE_DESC`, `ESCAPE_BANANA`, `ESCAPE_BANANA_DESC`, `ESCAPE_SKATE`,
    `ESCAPE_SKATE_DESC`, `ESCAPE_MAX`, `ESCAPE_OWNED`, `ESCAPE_COUNT` ("{n} de {max}").

- [ ] **Step 1: Testes que falham** (`purchase_spec`): comprar fumaça com 0, 1 e 2 dá certo e custa 2.500; com 3 recusa
  `ESCAPE_MAX`; banana igual com 800; skate custa 60.000 e, comprado, recusa `ESCAPE_OWNED`; sem dinheiro recusa como as armas;
  `id` desconhecido recusa `NOT_FOR_SALE`; um save antigo sem `Escape` lê como zerado.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar. A aba "Fuga" segue o jeito das abas de hoje (linha com ícone, nome, descrição, "n de max" ou
  "comprado", preço e botão; os botões usam o mesmo `PurchaseRules` e o `Buy:InvokeServer("Escape", id)`).
- [ ] **Step 4:** rodar os comandos dos Global Constraints, mais o `game_check.py`. Uma linha nova no `game_check`: "compra de
  fuga" (comprar fumaça até o máximo; a quarta recusa; o skate duas vezes recusa a segunda; o dinheiro bate).
- [ ] **Step 5: Foto** `51_loja_fuga.jpg`: a aba "Fuga" (posada pela prévia de telas que as folhas já usam). **Commit:**
  "avenida: escape items in the save and the junk shop's Escape tab".

### Task 3: O sistema da fuga no servidor: sumido, rastro frio e a bomba de fumaça

**Files:**
- Create: `avenida/src/ServerScriptService/Game/Escape.luau`
- Modify: `Main.server.luau` (`"Escape"` no `SYSTEMS`, logo depois de `"Police"`), `Game/Remotes.luau`
  (`Remotes.Escape = RemoteFunction`: jogador → servidor `(action: string)` → `(ok, reasonKey?)`), `Game/Police.luau`,
  `Game/Guards.luau`, `Game/Combat.luau`, `Game/Shops.luau`, `Game/Loot.luau`, `Shared/Strings.luau`
- Test: `avenida/tools/smoke/police_check.py` (bloco novo "fuga"), `avenida/tests/test_builder.py` (o teste offline das linhas
  do `police_check`, como o `test_police_check_rows_offline`)

**Interfaces:**
- Consumes: `EscapeRules` (Task 1), `profile.Escape` (Task 2).
- Produces:
  - `Escape.StateOf(player) -> (vanished: boolean, pickRadius: number?)` — o `Police` põe isso na `Person`; o
    `Guards.validTarget` recusa quem está sumido.
  - `Escape.IsHidden(player) -> boolean` (Task 5 preenche; até lá, falso).
  - `Escape.Use(player, action: "Smoke"|"Banana"|"Skate") -> (boolean, string?)` — o remoto chama isto, com
    `RateLimit.Allow(player, "Escape", Config.Escape.UseRate)`.
  - `Police.Forget(player)` e `Guards.Forget(player)`: quem tinha o jogador como alvo ou atacante larga (e o reforço do alarme
    também).
  - `Shops.Release(player)` e `Loot.Release(player)`: soltam o caixa / a vitrine que o jogador segura, sem mais nada (o mesmo
    caminho de soltar que o `OnPlayerRemoving` já usa para o `HeldBy`).
  - `Escape.OnPlayerRemoving(player)`.
- Fumaça: gasta 1, chama `Release` e `Forget`, marca `AfterSmoke`, toca `FX` "Smoke" na posição (`Remotes.Effect`), Analytics
  `EscapeUse` (`item = "Smoke"`); "escapou" é contado pelo `EscapeRules.Escaped` no laço do Escape (Analytics `Escaped`).
  Policiais e seguranças a até `Smoke.Radius` também esquecem o jogador.
- Chaves novas: `SMOKE_USED` ("Sumiu na fumaça!"), `ESCAPE_NONE`, `ESCAPE_KNOCKED`, `ESCAPE_HIDDEN`, `ESCAPE_ROB_CANCEL`
  ("Você soltou o roubo").

- [ ] **Step 1: Testes que falham** (linhas do `police_check`, estilo "decisão", sem física):
  - "fumaça: o policial larga" (carregador perseguido, usa fumaça, o policial larga na hora e não escolhe de novo por 10 s);
  - "rastro frio" (aos 11 s, a 14 studs volta a ser alvo; a 20 studs não, até os 20 s);
  - "fumaça solta o caixa" (quem segura o caixa no alarme usa fumaça: `HeldBy` volta a 0 e o alarme não o persegue);
  - "sem fumaça" (com 0, recusa `ESCAPE_NONE` e nada muda); "pedido rápido demais" (o 5º pedido no mesmo segundo é recusado);
  - "nocauteado não usa".
  - E o teste offline das linhas no `test_builder.py` (cada linha pode falhar).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar o `Escape` (estado por jogador numa tabela do servidor; espelhar `Vanished` como atributo do
  personagem só para a tela), os ganchos no `Police` (a `Person` com `Vanished` e `PickRadius`), no `Guards`, no `Combat`
  (golpe em quem está escondido não acontece), no `Shops` e no `Loot`.
- [ ] **Step 4:** rodar os comandos dos Global Constraints, mais `police_check.py` e `game_check.py`.
- [ ] **Step 5: Foto** `52_fumaca.jpg` (posada: o carregador na nuvem e o policial parado olhando em volta). **Commit:**
  "avenida: escape system with smoke, vanish and cold trail".

### Task 4: Casca de banana e skate

**Files:**
- Modify: `Game/Escape.luau`, `Game/Police.luau` e `Game/Guards.luau` (`Slip`), `Game/Economy.luau` (`RefreshSpeed`),
  `Game/Carry.luau` (a velocidade de quem carrega lê a base do `RefreshSpeed`), `Game/Combat.luau` (golpe derruba do skate),
  `Shared/Strings.luau`
- Test: `police_check.py` (linhas novas), `test_builder.py` (offline), `escape_spec` se alguma regra mudar

**Interfaces:**
- Produces:
  - `Police.Slip(model: Model, seconds: number)` e `Guards.Slip(model, seconds)`: o boneco cai (`PlatformStand`), não anda nem
    bate por `seconds`, e volta ao que fazia.
  - `Economy.RefreshSpeed(player)`: base = `Formulas.WalkSpeed(nível da esteira) + EscapeRules.SkateBonus(...)`; grava
    `BaseWalkSpeed`; põe `WalkSpeed` = base sem malote ou `base × Config.Carry.SpeedMult` com malote. O `applyMovement` da esteira
    e o `Carry` (pegar e largar o malote) passam a chamar isto, para haver um caminho só.
  - Banana: `Escape.Use(player, "Banana")` põe um modelo `CascaBanana` em `Workspace.Escape.Bananas` atrás do jogador (2 studs,
    no chão), com o dono e a hora; o laço do Escape (a cada `Config.GuardAI.Tick`) procura policial ou segurança a até
    `Banana.Trigger` de cada casca, chama `Slip(model, Banana.Slip)` e tira a casca; some sozinha em `Banana.Life`; no máximo
    `Banana.OnGround` por jogador; some quando o dono sai.
  - Skate: `Escape.Use(player, "Skate")` liga/desliga (só com `Skate = true` no save; não liga na base; desliga ao entrar na
    base). Ligado, o `Skate` aparece soldado embaixo dos pés (servidor, todos veem) e o jogador não ataca. Golpe recebido
    (`Combat`) ou nocaute: `fallenUntil = now + Skate.FallTime`, aviso `SKATE_FELL`.
  - Chaves: `BANANA_DROPPED`, `BANANA_LIMIT`, `BANANA_NOT_HERE`, `SKATE_ON`, `SKATE_OFF`, `SKATE_FELL`, `SKATE_NONE`,
    `SKATE_NOT_HERE`.

- [ ] **Step 1: Testes que falham** (linhas do `police_check`):
  - "banana: o policial escorrega" (casca a 1 stud do caminho do policial: `Slip` 2 s, a casca some, ele volta a perseguir);
  - "jogador não escorrega"; "banana na praça recusa `BANANA_NOT_HERE`"; "terceira casca no chão recusa `BANANA_LIMIT`";
  - "cascas somem quando o dono sai";
  - "skate: velocidade" (sem malote 16 + 3 = 19; com malote 0,75 × 19 = 14,25; desligado volta a 16 / 12);
  - "golpe derruba do skate" (bônus 0 por 3 s); "nocaute desliga o skate"; "skate não liga na base".
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints, mais `police_check.py`, `game_check.py` e `guards_check.py`.
- [ ] **Step 5: Foto** `53_banana_skate.jpg` (posada: o policial escorregando na casca; o boneco no skate). **Commit:**
  "avenida: banana peel and skateboard".

### Task 5: Esconderijos nas lixeiras e arbustos, e os bueiros-túnel

**Files:**
- Modify: o gerador (`avenida/builder/props.py` e/ou `decor.py`, e `world.py`): marcar esconderijos;
  `Game/Escape.luau`; `Shared/Strings.luau`
- Create: `avenida/tests/test_hideouts.py`
- Test: `police_check.py` (linhas novas), `test_builder.py` (offline)

**Interfaces:**
- Produces:
  - **Mapa:** pasta `Workspace.Map.Hideouts` com uma peça fantasma por esconderijo (`Hideout_<n>`, `Anchored`, sem colisão nem
    consulta), no meio da lixeira ou do arbusto escolhido, com os atributos `Kind` ("Lixeira" ou "Arbusto") e `Zone`. A escolha é
    pela posição (um hash, como o `enfeites.mix` ou o `lawn._mix` da trilha do Blender; sem sortear do RNG do mapa), entre
    `Hide.PerZone[1]` e `Hide.PerZone[2]` por zona das `Hide.Zones`, a pelo menos 6 studs da porta de qualquer loja e da pista
    dos pedestres. A âncora do objeto escolhido troca o `Model3D` para `LixeiraEsconde` / `ArbustoEsconde` (Task 7; até lá a
    versão em blocos continua).
  - **Servidor:** um `ProximityPrompt` por esconderijo ("Esconder" / "Sair", chaves `HIDE_PROMPT` e `HIDE_LEAVE`).
    - Entrar (`EscapeRules.CanHide`): `Release` e `Forget` (como a fumaça); o boneco vai até a peça (no máximo `Hide.Step`
      studs, para o antitrapaça do malote não cair), fica ancorado e invisível para todos (guardar e devolver a transparência de
      cada parte e acessório), sem colisão; `Escape.IsHidden` verdadeiro.
    - Sair (o prompt de novo, ou `Hide.Max` s): devolve tudo, põe o jogador ao lado da peça (o lado mais longe do policial mais
      perto), marca `AfterHide` e `CooldownUntil = now + Hide.Cooldown` para aquele esconderijo.
    - Um por vez; nocaute, sair do jogo ou ser teleportado pelo jogo tiram do esconderijo.
    - Analytics `Hide`.
  - **Bueiros (F-6):** os bueiros da rua das zonas 2 a 5 ganham uma peça fantasma em `Workspace.Map.Sewers` (`Sewer_<n>`,
    atributo `Zone`) e um prompt "Entrar no bueiro" (`SEWER_PROMPT`). Entrar segue o `EscapeRules.CanHide` (menos o tempo
    máximo); o jogador some, viaja `Sewer.Travel` s e sai pelo bueiro da mesma zona mais longe à frente de para onde olhava
    (`EscapeRules.SewerExit(entrada, saidas, olhar) -> índice`, puro, testado no Lune); depois `AfterHide`. Espera
    `Sewer.Cooldown` s por jogador. Zona com menos de `Sewer.MinPerZone` bueiros não ganha túnel.
  - Chaves: `HIDE_PROMPT`, `HIDE_LEAVE`, `HIDE_SEEN` ("A polícia está vendo!"), `HIDE_BUSY` ("Tem alguém aí"), `HIDE_WAIT`
    ("Espere {s} s"), `HIDE_KNOCKED`, `HIDE_ALREADY`, `HIDE_OUT` ("Você saiu do esconderijo"), `SEWER_PROMPT`.

- [ ] **Step 1: Testes que falham.**
  - `test_hideouts.py`: entre 4 e 6 esconderijos em cada zona de 2 a 5; nenhum nas zonas 1, 6–8, praça ou bases; cada um a ≥ 6
    studs de porta de loja e de pista; sempre os mesmos em dois builds; o RNG do mapa não muda (`test_each_part_draws_from_its_own_seed`).
  - `police_check`: "esconder perto do policial recusa `HIDE_SEEN`"; "esconder longe: o policial larga e não escolhe enquanto
    escondido"; "esconderijo ocupado" (`HIDE_BUSY`); "sai sozinho aos 20 s com 1,5 s de folga e rastro frio"; "espera de 30 s
    no mesmo esconderijo"; "esconder solta o caixa"; "saiu escondido" (o esconderijo fica livre e nada fica ancorado);
    "golpe em quem está escondido não acontece"; "o tempo do malote continua correndo"; "bueiro: sai por outro bueiro da
    mesma zona, à frente, depois de 2 s, sumido na viagem e com rastro frio"; "bueiro com policial olhando recusa";
    "espera de 30 s no bueiro".
  - `escape_spec`: `SewerExit` (escolhe o mais longe à frente; sem saída à frente, o mais longe; zona com 1 bueiro, nil).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints, mais `police_check.py`, `game_check.py` e o `swaps_check.py`.
- [ ] **Step 5: Foto** `54_esconderijos.jpg` (um esconderijo de cada tipo em duas zonas, um bueiro, e o mapinho de onde ficam). **Commit:**
  "avenida: hideouts in bins and bushes, and sewer tunnels".

### Task 6: A tela: barrinha de ação e efeitos

**Files:**
- Create: `avenida/src/StarterPlayer/StarterPlayerScripts/EscapeBar.luau`
- Modify: `ClientMain.client.luau` (liga a barrinha), `FX.luau` (efeitos `Smoke`, `Slip`), `Highlights.luau` se o contorno
  vermelho precisar sumir de quem está sumido, `Shared/Strings.luau`
- Test: `avenida/tests/test_builder.py` (a barrinha existe no lugar gerado e só usa chaves de texto), `test_strings_used.py`

**Interfaces:**
- Consumes: `snap.Escape` (Task 2), `Remotes.Escape` (Task 3), os atributos `Vanished` / esconderijo do personagem.
- Produces: barrinha no rodapé, no estilo do `UIKit` de hoje, com três botões (fumaça com "n", banana com "n", skate liga/desliga);
  aparece só para quem tem o item; teclas `Config.Escape.Keys`; o botão fica cinza enquanto não dá (nocauteado, escondido, 0).
  Os efeitos: nuvem redonda de 6 s (mais simples com `LowGfx`), estrelinhas de escorregão, a tela balançando leve dentro do
  esconderijo.

- [ ] **Step 1: Teste que falha:** o `test_builder` acha o `EscapeBar` no `StarterPlayerScripts` gerado e confere que ele só
  usa chaves do `Strings`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Foto** `55_barra_fuga.jpg` (a barrinha no celular e no computador, posada). **Commit:**
  "avenida: escape action bar and effects".

### Task 7: Animações e cenas curtas (F-7)

**Files:**
- Create: `avenida/src/StarterPlayer/StarterPlayerScripts/EscapeFX.luau` (as animações por código, na tela de cada jogador)
- Modify: `Cutscenes.luau` (`Cutscenes.Sewer(entrada, saida, seconds)` e `Cutscenes.Escaped()`), `Game/Escape.luau` (avisa a tela
  pelo `Remotes.Event`: `"EscapeAnim"` com o tipo e as posições), `Shared/Strings.luau` (`ESCAPED_BANNER` = "ESCAPOU!")
- Test: `avenida/tests/test_builder.py` (os módulos existem e só usam chaves), Lune se houver conta pura nova

**Interfaces:**
- Animações (todas por código, girando as juntas `Motor6D` e mexendo nas peças, como `GuardPose` e o balanço das armas):
  jogar a bomba; largar a casca; o policial/segurança escorregando (pés para cima, de costas, estrelinhas, a casca voando); o
  skate (impulso ao subir, inclinação nas curvas, queda no golpe); a lixeira (tampa abre, pulo, tampa fecha e treme); o
  arbusto balançando; o bueiro (a tampa desliza, desce; na saída a tampa salta e ele pula para fora).
- Cenas: `Cutscenes.Sewer` (olha para o buraco e escurece, túnel escuro com barulho de água, volta na saída; dura a viagem) e
  `Cutscenes.Escaped` (letreiro "ESCAPOU!" e a câmera afastando ~1,5 s, só quando ninguém persegue). As duas seguem as regras
  do `Cutscenes` (faixas pretas, botão Pular, sempre devolvem a câmera) e não rodam com nocaute.
- "Gráficos baixos": sem partícula e sem a câmera afastando.

- [ ] **Step 1: Testes que falham:** o `test_builder` acha `EscapeFX` e as duas cenas novas no lugar gerado, e confere que só
  usam chaves do `Strings`; uma linha nova no `police_check`: o servidor manda o `EscapeAnim` certo em cada uso.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints, mais o `police_check.py`.
- [ ] **Step 5: Foto** `56_animacoes.jpg` (quadros posados de cada animação, em sequência). **Commit:**
  "avenida: escape animations and short scenes".

### Task 8: Modelos do Blender (segunda frente)

**Files:**
- Create: `avenida/art/blender/Fuga.py` (bomba de fumaça, casca de banana, skate, `LixeiraEsconde` e `ArbustoEsconde`)
- Modify: `models.json`, `Config.Models`, o gerador (as âncoras de esconderijo trocam o `Model3D`), `Game/Escape.luau` (usa os
  modelos novos, com a versão em blocos de reserva)
- Test: `avenida/tests/test_blender_models.py` (os 5 modelos, `Pivot`, até 600 triângulos, bordas redondas)

- [ ] **Step 1: Testes que falham** (os 5 modelos no `models.json`, com `Pivot` e ≤ 600 triângulos; os esconderijos usam
  `LixeiraEsconde` / `ArbustoEsconde`; a conta de triângulos por vista continua ≤ 600.000).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** modelar (redondos, como os bichinhos: a lixeira com a tampa entreaberta, o arbusto mais cheio, a casca
  amarela com pontinhas, o skate com rodinhas), enviar e pôr os ids.
- [ ] **Step 4:** rodar os comandos dos Global Constraints, mais `models_check.py` e `swaps_check.py`.
- [ ] **Step 5: Foto** `57_modelos_fuga.jpg` (os 5 modelos na prévia do Blender). **Commit:**
  "avenida: escape models (smoke bomb, banana peel, skateboard, hideout bin and bush)".

### Task 9: Fechamento

**Files:**
- Modify: `avenida/LEIA-ME.md` (lista de teste no Studio: fumaça perto de 2 policiais; banana no caminho do policial; skate
  fugindo da zona 2 e não da 3 sem treino; esconder longe e perto do policial; sair aos 20 s; o bueiro-túnel; as animações e as duas cenas; o celular com "gráficos baixos"),
  `avenida/docs/decisoes-e-pendencias.md` (F-1 a F-5 e as decisões das tarefas), `folhas_fase3.py` e `album_fase3.pdf`
  (folha final `58_fuga.jpg`)

- [ ] **Step 1:** rodar os comandos e os checks `game_check.py`, `guards_check.py`, `police_check.py`, `swaps_check.py`,
  `models_check.py` e `terrain_check.py`, todos com 0 falhas.
- [ ] **Step 2:** fazer a folha final e o álbum; mandar ao dono.
- [ ] **Step 3:** perguntar ao dono se pode publicar. Com o "sim", publicar como na parte C (v12) e conferir no ar.
- [ ] **Step 4: Commit:** "avenida: escape tools and hideouts closed (checks, docs, photos)".
