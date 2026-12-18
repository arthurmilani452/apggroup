# Avenida do Assalto, fase 3, parte C: polícia — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pôr policiais a pé patrulhando as calçadas das zonas 2 a 5 e perseguindo quem carrega malote ou item. Quando a
polícia nocauteia quem carrega, ela recupera o que ele levava. Os seguranças ganham farda nova (Policial, Tropa de choque, FBI)
com peças 3D do Blender, e cada zona com polícia ganha uma viatura parada com a sirene piscando.

**Architecture:**
- **Regras puras no Lune, servidor manda.** `Shared/PoliceRules.luau` guarda as contas: zona de um ponto, lugar seguro,
  escolha do alvo, desistência, reforço do alarme e nível de esteira para fugir.
- **Policiais.** O sistema novo do servidor, `Game/Police.luau`, monta os policiais com o `GuardBody`, que é o mesmo corpo dos
  seguranças. Eles andam pelas pistas das calçadas que os pedestres já usam (`Workspace.Map.Walkways`, `WalkPlan.Lanes`).
- **Quem é perseguido.** O atributo `Chased` passa a ter um dono só, o `Game/Chase.luau`, que junta o que o `Guards` e a
  `Police` informam.
- **Recuperação.** Um nocaute dado pela polícia chega ao `Carry` com o motivo `"police"`, e o `CarryRules` decide o que volta
  para onde.
- **Blender.** As peças da farda e a viatura saem do Blender, pelo caminho de sempre: script → FBX → Open Cloud do grupo →
  `Config.Models`. Por baixo fica sempre o que já existe feito por código.

**Tech Stack:**
- Luau (Roblox) e Python 3 (o gerador).
- Blender 5.x (`bpy`): as peças da farda e a viatura.
- Pillow, three.js e Playwright: a prévia e as folhas.
- Lune, pytest e selene.
- Open Cloud: Assets e Luau Execution.

**Spec:** `docs/superpowers/specs/2026-12-16-avenida-fase3-design.md`, parte C (seção 6) e seção 7. A parte D (`docs/superpowers/plans/2026-12-17-avenida-fase3-parteD-roubo.md`, no ar como v11) deixou para esta parte:
- o atributo `Chased`;
- o `HeldBy` no caixa e nos itens;
- a esteira (velocidade de 16 a 32) no lugar da melhoria de Velocidade.

## Decisões deste plano (o dono pode desfazer)

- **C-1. Velocidade da polícia por zona** (spec): 13 na zona 2, 15 na 3, 17 na 4 e 19 na 5.
  - A spec contava em "melhorias de velocidade", que a parte D trocou pela esteira. Hoje, quem carrega anda a
    `0,75 × (16 + 0,2 × nível)`.
  - Para fugir correndo, o nível de esteira precisa ser **7 na zona 2, 21 na 3, 34 na 4 e 47 na 5**. Na esteira 1 isso dá cerca
    de 5 min, 27 min, 1 h 26 e 4 h de corrida.
  - "Nas zonas altas, só quem treinou foge", como a spec da parte D pediu.
  - Custo se errada: 4 números no `Config`.
- **C-2. Item da vitrine recuperado pela polícia volta para a vitrine dele** (o `Taken` dela volta a `false`), se ainda for a
  mesma rodada; se a rodada já virou, ele só some, porque a vitrine já voltou cheia.
  - O malote do assalto some, como diz a spec.
  - O da invasão volta para o cofre da vítima, também pela spec.
  - Custo se errada: uma linha no `CarryRules`.
- **C-3. O policial é um "segurança" para o resto do jogo.** O modelo tem `IsGuard = true`, então o contorno vermelho
  (`Chasing`), o combate e os efeitos funcionam como hoje, e tem também `IsPolice = true`.
  - O `Combat` manda o golpe do jogador para a `Police` quando vê o `IsPolice`.
- **C-4. `Chased` com um dono só.** O `Game/Chase.luau` é o único que escreve o atributo. O `Guards` e a `Police` informam,
  a cada passo, quem estão perseguindo, e o jogador fica `Chased` se qualquer um deles o perseguir.
- **C-5. Patrulha parada sem jogador.** Os policiais de uma zona ficam parados no posto, sem gastar o laço da IA, quando não
  há jogador na zona nem nas zonas vizinhas. Isso confere a cada `Config.Police.WakeCheck` s.
- **C-6. A viatura.**
  - É um modelo novo do Blender (`Viatura`), com as peças do giroflex que piscam, num posto policial na calçada de cada zona
    com polícia.
  - Quem pisca é a tela de cada jogador: vermelho e azul alternando, com luz.
  - Com "gráficos baixos", só a cor troca, sem luz.
- **C-7. Fotos da polícia.** A prévia 3D não tem NPC andando. Os policiais e os seguranças de farda nova aparecem de dois
  jeitos:
  - na folha de prévias do Blender, num boneco R15 simples montado só para a foto;
  - nos quadros posados da prévia com o "boneco de blocos" da Task 8 da parte D.
  - Tudo dito na legenda.

## Global Constraints

- **O servidor decide tudo que vale dinheiro** (alvo, nocaute, recuperação, cofre); a tela só mostra e anima.
- **Números no Config:**
  ```
  Config.Police = {
    PerZone = { [2] = 1, [3] = 2, [4] = 2, [5] = 2 },
    Max = 8,
    Speed = { [2] = 13, [3] = 15, [4] = 17, [5] = 19 },
    Health = 100, Damage = 12, Cooldown = 1.2,
    ChaseRadius = 50, Near = 8, GiveUpAfter = 15,
    DownTime = 20, Reinforce = 1, WakeCheck = 2,
  }
  ```
- **Nenhum policial na zona 1** (a do tutorial), e nunca na praça nem nas bases: lá é seguro, como hoje.
- **Não persegue quem ainda não terminou o tutorial** (atributo `Tutorial` do jogador ≤ `Config.Tutorial.Steps`).
- **Violência leve:** cassetete, sem arma de fogo, sem sangue; o nocaute é com estrelinhas, como o de hoje.
- **Servidor leve:**
  - no máximo `Config.Police.Max` policiais;
  - o mesmo laço de IA a cada `Config.GuardAI.Tick`;
  - caminho direto pela pista da calçada, sem `PathfindingService` a cada passo;
  - parados quando dorme (C-5).
- **Modelos do Blender:**
  - nome `<Label>_<RRGGBB>[_<Material>]`, com `Pivot`;
  - estatísticas em `art/blender/out/models.json`;
  - envio por `tools/roblox_assets.py upload ... --creator group:869887016 --kind model`;
  - sem modelo, fica o que existe feito por código.
- **Textos** só por chave do `Shared/Strings.luau`, em PT e EN (o `test_strings_used.py` confere).
  - O servidor manda chaves pelo `Registry.Remotes.NotifyPlayer/NotifyAll`.
  - As placas no mundo usam o atributo `TextKey` (o `WorldSigns` traduz).
- **Efeito trocável pelo VFX Studio:** todo efeito novo passa pelo `FX.Play(name, ...)`.
- **"Gráficos baixos"** (`LowGfx`) corta luz e partículas, como o `fancy` do `FX`.
- **O nome do DataStore nunca muda.**
- **Testes que têm de passar ao fim de cada tarefa:**
  - `~/.local/bin/lune run avenida/tests/run`;
  - `python3 -m pytest -q avenida`;
  - `selene avenida/src` (da raiz);
  - `python3 avenida/builder/build.py`;
  - nas tarefas com servidor, o `python3 avenida/tools/smoke/game_check.py`. Ele roda duas vezes (conferências e specs) e
    mostra os dois tamanhos; os specs novos rodam lá sozinhos.
- **Commits:** na branch `claude/awesome-tesla-ey147e`, terminando com:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Pqt9fzfRJgc5dxSdMgNt2X
  ```
- **Fotos para o dono:** toda tarefa com resultado visível termina com uma folha em `avenida/art/fase3/`, no estilo das folhas
  31 a 38. As folhas saem do `avenida/tools/preview/folhas_fase3.py`, com uma entrada nova por folha: o registro
  `DESENHOS["chave"] = fn` é estendido, nunca trocado. Os quadros posados levam "Posado*".
- **Nada de publicar** sem o "sim" do dono: a última tarefa pergunta.

## Review Focus

1. **Quem carrega entra na praça ou numa base no meio da perseguição.**
   - O policial para na divisa e desiste; nunca entra.
   - Teste: Task 1, `police_spec` "lugar seguro"; e o `police_check` da Task 6, "carregador na praça sem ser seguido".
2. **Jogador do tutorial carregando o malote perto de um policial.**
   - Ele não é escolhido como alvo, mesmo com malote.
   - Teste: Task 1, `police_spec` "tutorial".
3. **A polícia recupera um item depois que a rodada virou.**
   - O item não volta para a vitrine numa rodada que não é a dele.
   - Teste: Task 5, `loot_spec` "recuperado na rodada errada" e o bloco ao vivo da Task 5.
4. **Segurança e policial perseguem o mesmo jogador, e um deles para.**
   - O `Chased` continua ligado enquanto o outro perseguir e só desliga quando nenhum persegue.
   - Teste: Task 2, `chase_spec`.
5. **O alvo sai do servidor ou morre no meio da perseguição.**
   - O policial volta para a patrulha sem erro, e o reforço do alarme volta para a zona dele.
   - Teste: Task 4, bloco ao vivo do `game_check`, "alvo some".

---

### Task 1: Regras da polícia (puras) e números

**Files:**
- Create: `Shared/PoliceRules.luau`
- Modify: `Shared/Config.luau` (`Config.Police` dos Global Constraints)
- Test: `avenida/tests/police_spec.luau`

**Interfaces:**
- Produces:
  - `PoliceRules.ZoneAt(x: number, z: number): number`. Devolve 0 fora da avenida (a praça, as bases e o mar de trás); de 1 a
    `Config.Map.ActiveZones` pela faixa `AvenueStartX + ZoneLength × (n−1)` em X, com `|z| ≤ ZoneWidth / 2`.
  - `PoliceRules.Safe(x: number, z: number): boolean`. É verdadeiro na praça (`√(x²+z²) ≤ PlazaRadius`) e em tudo com
    `ZoneAt == 0`.
  - `PoliceRules.Speed(zone: number): number`, lida do `Config.Police.Speed`.
  - `PoliceRules.LevelToEscape(zone: number): number`. É o menor nível `L` com
    `Config.Carry.SpeedMult × (Treadmill.Base + Treadmill.Per × L) > Speed(zone)`.
  - `PoliceRules.Pick(officer: Officer, people: { Person }, now: number): number?`. Devolve o `Id` do alvo ou `nil`.
    - Os tipos:
      - `Officer = { Zone, X, Z, AttackerId?, AttackerUntil, AlarmShop?, Target? }`;
      - `Person = { Id, X, Z, Carrying: boolean, Holding: string?, Tutorial: boolean, Knocked: boolean }`.
        `Holding` é o shopId do `HeldBy`; `Tutorial = true` quer dizer que o jogador ainda está no tutorial.
    - Fica de fora quem está no tutorial, nocauteado, em lugar seguro ou fora da zona do policial.
    - A ordem de escolha:
      1. o agressor (`AttackerId`, até `AttackerUntil`);
      2. quem segura E na loja do alarme (`AlarmShop`);
      3. quem carrega, a até `ChaseRadius`, do mais perto para o mais longe.
    - Com `Target` ainda válido, fica com ele, sem trocar de alvo a cada passo.
  - `PoliceRules.GiveUp(lastNear: number, now: number): boolean`: `now − lastNear ≥ Config.Police.GiveUpAfter`.
  - `PoliceRules.Reinforce(zone: number, officers: { { Id: string, Zone: number, Busy: boolean } }): { string }`. Devolve
    os policiais da zona e mais `Config.Police.Reinforce` de uma zona vizinha que tenha polícia e esteja livre (`Busy = false`).
    A zona de baixo tem preferência; no empate, vale a ordem do `Id`.

- [ ] **Step 1: Testes que falham.** O `police_spec` tem quatro grupos de casos.
  - **Zona:**
    - `ZoneAt(0, 0) == 0`;
    - `ZoneAt(Config.Map.AvenueStartX + 1, 0) == 1`;
    - `ZoneAt(AvenueStartX + 200 + 1, 0) == 2`;
    - o ponto de uma base é 0.
  - **Lugar seguro:** um ponto na praça e um numa base são `Safe`; a calçada da zona 3 não é.
  - **Nível de esteira para fugir:** `LevelToEscape(2..5) == 7, 21, 34, 47`.
  - **Escolha do alvo:**
    - **"tutorial":** quem carrega e está no tutorial não é escolhido.
    - **"lugar seguro":** quem carrega na praça não é escolhido.
    - **Agressor:** ganha de quem carrega.
    - **Alarme:** quem segura E na loja do alarme ganha de quem carrega.
    - **Mais perto:** entre dois que carregam, o mais perto.
    - **Zona:** fora da zona não é escolhido.
  - **Desistência e reforço:**
    - `GiveUp` com 14,9 s é `false` e com 15 s é `true`;
    - `Reinforce(4, ...)` traz os 2 da zona 4 e 1 livre da zona 3.
- [ ] **Step 2:** rodar o `lune run avenida/tests/run`. Esperado: FALHA (falta o módulo).
- [ ] **Step 3:** implementar o `PoliceRules` e o `Config.Police`.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Commit:** "avenida: police rules (zone, safe places, target, give up, reinforcement)".

### Task 2: `Chased` com um dono só

**Files:**
- Create: `Game/Chase.luau`
- Modify: `Game/Guards.luau` (para de escrever `Chased` e informa ao `Chase`), `Main.server.luau` (`"Chase"` antes de `"Guards"`)
- Test: `avenida/tests/chase_spec.luau` e um bloco curto no `game_check.py`

**Interfaces:**
- Produces:
  - `Chase.Report(source: string, chased: { [Player]: boolean })`: troca o conjunto daquela fonte e escreve o `Chased` de
    todos os jogadores como a união das fontes;
  - `Chase.Clear(source: string)`;
  - `Chase.OnPlayerRemoving(player)`.
  - Fontes de hoje: `"guards"` e `"police"` (esta a partir da Task 4).
  - A conta da união fica numa função pura testável no próprio módulo (`Chase.Union(sets): { [any]: boolean }`).

- [ ] **Step 1: Testes que falham.** O `chase_spec`:
  - a união de `{a}` com `{b}` é `{a, b}`;
  - se a fonte "guards" fica vazia e a "police" ainda tem `a`, `a` continua na união;
  - tudo vazio dá união vazia.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar o módulo. O `Guards.aiStep` passa a chamar `Chase.Report("guards", chasedNow)` no lugar do
  laço que escreve o atributo. Os outros que leem o `Chased` (`Cutscenes`, `HeistRules`) não mudam.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`. O bloco ao vivo põe um segurança perseguindo e confere
  `Chased`; depois esvazia e confere que desligou.
- [ ] **Step 5: Commit:** "avenida: one owner for the Chased attribute (guards and police report to it)".

### Task 3: Postos policiais e viatura no mapa

**Files:**
- Modify:
  - `avenida/builder/world.py` (ou um `police.py` novo, chamado pelo `build.py`): a pasta `Workspace.Police`.
  - `StarterPlayerScripts/WorldLife.luau`: o giroflex piscando.
  - `Shared/Config.luau`: `Config.Police.Post = { Flash = 0.5, Colors = { {255, 40, 40}, {40, 90, 255} }, Light = 6 }`.
  - `Config.Models`: a `Viatura`, quando a Task 7 enviar.
- Test: `avenida/tests/test_police_posts.py` e uma foto.

**Interfaces:**
- Produces:
  - `Workspace.Police.Post_<zona>` para as zonas 2 a 5. É uma peça fantasma no chão da calçada, com o atributo `Zone`.
    Fica num trecho de calçada que não atrapalha porta nem poste.
  - `Workspace.Police.Viatura_<zona>`: a âncora de troca `Viatura`, na rua junto do posto, encostada no meio-fio.
    - Tem `Model3D`, `Anchor` fantasma e `Hitbox` que colide, como as outras âncoras.
    - O corpo de blocos por baixo é um carro azul-escuro e branco.
    - Leva duas peças `Giroflex` de 0,5 stud (atributo `Color` = 1 ou 2) no teto, que a tela pisca.
  - A tela acha os giroflex pelo nome nas duas versões: a de blocos e a do modelo 3D, onde as peças do Blender se chamam
    `Giroflex_FF2828` e `Giroflex_285AFF` (Task 7).
- Consumes: as pistas `Workspace.Map.Walkways` (o posto fica numa pista da zona).

- [ ] **Step 1: Testes que falham.** O `test_police_posts.py`:
  - os 4 postos existem, com `Zone` de 2 a 5;
  - cada posto está a até 3 studs de uma pista `Lane` da mesma zona;
  - cada viatura tem `Hitbox` e não cobre nenhuma pista (o pedestre não bate);
  - não há posto na zona 1 nem na praça.
- [ ] **Step 2:** rodar `python3 -m pytest -q avenida/tests/test_police_posts.py`. Esperado: FALHA.
- [ ] **Step 3:** gerar os postos e as viaturas e fazer o giroflex piscar no `WorldLife` (com `LowGfx`, só a cor).
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`.
- [ ] **Step 5: Foto** `39_postos.jpg`: a viatura de cada zona na calçada, de dia e de noite, com a luz posada. **Commit:**
  "avenida: police posts and parked police cars with flashing lights".

### Task 4: Policiais patrulhando e perseguindo

**Files:**
- Create: `Game/Police.luau`
- Modify: `Main.server.luau` (`"Police"` depois de `"Guards"`), `Game/Combat.luau` (o golpe num modelo com `IsPolice` vai
  para `Police.OnHit`)
- Test: um bloco ao vivo no `game_check.py` e uma foto

**Interfaces:**
- Consumes:
  - `PoliceRules` (Task 1);
  - `Chase.Report("police", ...)` (Task 2);
  - `Workspace.Police.Post_<zona>` (Task 3);
  - `GuardBody.Build(name, "Policial", index)` / `GuardBody.Place` / `GuardBody.LoadAnim`: sem o tipo `Policial` no
    `Config.GuardLook` (ele chega na Task 8), o `GuardBody` usa o do Posto;
  - `GuardPose`; `WalkPlan.Lanes`;
  - o `HeldBy` do `Register` e do `LootItem`;
  - `Shops.AlarmOn(shopId)`;
  - `Combat.DamagePlayer`.
- Produces:
  - `Police.OnHit(model: Model, attacker: Player?)`;
  - `Police.OnPlayerRemoving(player)`;
  - cada policial é o modelo `Workspace.Police.Officer_<zona>_<n>`, com `IsGuard = true`, `IsPolice = true`, `Kind =
    "Policial"`, `Zone`, `Health`, `Knocked` e `Chasing`.

- [ ] **Step 1:** um bloco ao vivo no `game_check.py`, compacto, que roda no servidor com as fontes atuais.
  - **Contagem:** nascem 7 policiais, 1 na zona 2 e 2 em cada uma das zonas 3, 4 e 5, nenhum na zona 1.
  - **Perseguição:** com um carregador falso (o personagem de teste do `game_check`, `Carrying > 0`) a 30 studs na zona 3,
    um policial da zona 3 fica com `Chasing = true` e o `Chased` do jogador liga.
  - **Praça:** o mesmo carregador posto na praça faz o policial desistir no passo seguinte e voltar para a pista.
  - **"Alvo some":** com o jogador removido no meio da perseguição, o policial volta a patrulhar sem erro no Output.
  Rodar: esperado FALHA.
- [ ] **Step 2:** implementar o `Police`, nesta ordem de comportamento:
  - **Patrulha:** cada policial anda pelas pistas da zona dele, de ponta a ponta, com a pausa de `Config.GuardAI.PatrolPause`.
  - **Dormir (C-5):** sem jogador na zona nem nas vizinhas, fica parado no posto.
  - **Alvo:** a cada passo do laço, o alvo sai do `PoliceRules.Pick`.
  - **Perseguição:** persegue na velocidade da zona; bate com `Damage` a cada `Cooldown`, no alcance de
    `Config.GuardAI.AttackReach`, pelo `Combat.DamagePlayer(target, Damage, nil, "police")` (o 4º parâmetro chega na
    Task 5; antes dela, o `Combat` ignora).
  - **Desistir:** o `PoliceRules.GiveUp` fica com o último instante a até `Near` do alvo. O policial desiste também quando
    o alvo fica `Safe` ou sai da zona dele, e então volta para a pista mais perto.
  - **Nocaute:** nocauteado, fica `DownTime` s tonto (efeito `Dizzy`, como o segurança) e volta inteiro no posto.
  - **Alarme:** com o alarme de uma loja da zona (`Shops.AlarmOn`), os escolhidos pelo `PoliceRules.Reinforce` correm até a
    loja e o `AlarmShop` deles vira o id dela. Acabado o alarme, voltam para a zona.
  - **`Chased`:** a cada passo, `Chase.Report("police", quem algum policial persegue)`.
  - **Combate:** no `Combat`, o golpe num modelo com `IsPolice` chama o `Police.OnHit` em vez do `Guards.OnHit`.
- [ ] **Step 3:** rodar os quatro comandos e o `game_check.py`. Esperado: o bloco passa e o Output fica sem erro.
- [ ] **Step 4: Foto** `40_patrulha.jpg`. São quadros posados com o boneco de blocos no lugar do policial: a patrulha na
  calçada e a perseguição com o contorno vermelho. Mais um desenho do Pillow com a tabela da C-1 (zona, velocidade e nível
  de esteira para fugir). **Commit:** "avenida: police officers patrol the sidewalks and chase carriers".

### Task 5: A polícia recupera o malote e o item

**Files:**
- Modify:
  - `Game/Combat.luau`: `Combat.DamagePlayer(victim, amount, attacker?, by: string?)` e `Combat.Knock(player, by: string?)`;
    o nocaute passa `by` para o `Carry.Drop`.
  - `Game/Carry.luau`: `Carry.Drop(player, "police")`.
  - `Shared/CarryRules.luau`: `CarryRules.OnPolice(m): "vanish" | "return_to_vault" | "return_to_showcase"`.
  - `Game/Loot.luau`: `Loot.Restore(shopId: string, slot: number, round: number): boolean`.
  - `Shared/Strings.luau`: `POLICE_RECOVERED` = "A polícia recuperou o malote!", `POLICE_RECOVERED_ITEM` = "A polícia
    recuperou o item!", e as duas em EN.
  - `Config.Analytics.PoliceRecovered = "policia_recuperou"`.
- Test: `carry_spec`, `loot_spec` e um bloco ao vivo no `game_check.py`

**Interfaces:**
- Consumes: o registro do `Carry` (`Kind`, `ShopId`, `Item`, `Rarity`, `Slot`, `Round`) e o `ShopStock.Round()`.
  - Se o registro do item ainda não guarda `Slot` e `Round`, o `Loot` passa a guardar quando dá o item, e o `Carry` mantém
    os dois no chão e na volta para as costas (`table.clone`).
- Produces: com `by = "police"`, conforme o tipo do malote:
  - `shop`: some, com o aviso `POLICE_RECOVERED`;
  - `invasion`: volta para o cofre da vítima, como o `expireDropped` faz hoje;
  - `loot`: chama o `Loot.Restore`, com o aviso `POLICE_RECOVERED_ITEM`; se o `Restore` devolver `false`, só some.
  - Nos três casos fica o evento `PoliceRecovered`, e nada fica no chão.
  - O nocaute por jogador ou por segurança continua igual: o malote fica no chão por 20 s.

- [ ] **Step 1: Testes que falham.**
  - **`carry_spec`:** `OnPolice` dá `"vanish"` para `shop`, `"return_to_vault"` para `invasion` e `"return_to_showcase"`
    para `loot`; um registro `loot` sobrevive à ida ao chão com `Slot` e `Round`.
  - **`loot_spec`:**
    - "recuperado na rodada errada": `Restore` com uma rodada que não é a atual devolve `false`;
    - na mesma rodada, devolve `true` e o item volta a poder ser pego (`CanTake`).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar o caminho do nocaute até o `Carry` e o `Loot.Restore`.
  - O `Restore` mostra o item de novo, com o `Taken = false`, a luz e o prompt.
  - O Lendário ausente nunca volta.
- [ ] **Step 4:** rodar os quatro comandos e o `game_check.py`. O bloco ao vivo testa os três tipos:
  - **Malote do assalto:** o carregador falso é nocauteado com `by = "police"`; o malote some, nada fica no chão e chega o
    aviso.
  - **Invasão:** o cofre da vítima falsa sobe.
  - **Item:** o item volta para a vitrine.
- [ ] **Step 5: Foto** `41_recupera.jpg`: desenho do Pillow do aviso e do item voltando para a vitrine, posado. **Commit:**
  "avenida: police recover the bag, the stolen money and the item".

### Task 6: Conferência ao vivo da polícia (`police_check`)

**Files:**
- Create: `avenida/tools/smoke/police_check.py`, no molde do `guards_check.py`: usa o `luau_exec` e as fontes atuais
  embutidas.
- Test: o próprio check, com uma linha por conferência e "N ok, M falharam" no fim; `avenida/tests/test_builder.py` (o
  script do check compila).

- [ ] **Step 1:** escrever o check com as conferências da seção 7 da spec, cada uma com a sua linha:
  - um carregador falso perto do policial é perseguido;
  - o policial bate e nocauteia;
  - o malote é recuperado, sem nada no chão e com o aviso;
  - um carregador na praça não é seguido;
  - um jogador do tutorial com malote não é seguido;
  - o policial nocauteado volta em `DownTime` s no posto;
  - os 7 policiais existem e nenhum está na zona 1;
  - o Output fica sem erro.
- [ ] **Step 2:** rodar `python3 avenida/tools/smoke/police_check.py`. Esperado: todas ok. Se alguma falhar por defeito do
  jogo, parar e dizer qual; não esconder a falha no check.
- [ ] **Step 3:** rodar os quatro comandos.
- [ ] **Step 4: Commit:** "avenida: live police check".

### Task 7: Blender: viatura e peças da farda

**Files:**
- Modify: `avenida/art/blender/Carros.py` (a `Viatura`)
- Create: `avenida/art/blender/Fardas.py`, com um modelo por peça:
  - `Quepe` (com o distintivo dourado);
  - `Capacete` (com a viseira escura);
  - `ColetePolicia` (preto) e `ColeteFBI` (azul);
  - `Distintivo`, `Radio`, `Cassetete`, `Oculos` e `Ponto`;
  - `ChapeuChef`, `Avental`, `Apito` e `Boia`.
- Modify também: `avenida/art/blender/build_all.py`, `art/blender/out/models.json` e o `preview.jpg`.
- Test: `avenida/tests/test_blender_models.py`

**Interfaces:**
- **Viatura:** carro azul-escuro e branco no estilo dos carros de hoje, com as peças `Giroflex_FF2828` e `Giroflex_285AFF`
  no teto.
- **Peças da farda:** cada peça é feita no tamanho de um R15 padrão. O `Pivot` fica no ponto onde ela encosta no membro:
  - na cabeça: o quepe, o capacete, os óculos e o ponto;
  - no tronco: o colete, o distintivo, o rádio e o avental;
  - na mão direita: o cassetete;
  - no pescoço: o apito;
  - nas costas: a boia.
- O `models.json` guarda o tamanho de cada peça. A Task 8 lê isso para encaixar.
- Arredondadas no estilo dos bichinhos (sem quina viva), até 400 triângulos por peça e 1.500 na viatura.

- [ ] **Step 1: Testes que falham** no `test_blender_models.py`:
  - as 14 peças e a `Viatura` estão no `models.json`, cada uma com `Pivot` e com o triângulo máximo respeitado;
  - a `Viatura` tem as duas peças `Giroflex_*`;
  - as letras não estão no modelo do colete (elas vêm por texto).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** modelar e exportar. Enviar ao grupo e pôr os ids no `Config.Models`.
- [ ] **Step 4:** rodar os quatro comandos e o `models_check.py`.
- [ ] **Step 5: Foto** `42_fardas.jpg`: a folha de prévias do Blender, com as peças e a viatura. Cada segurança aparece
  montado num boneco R15 simples, só para a foto. **Commit:** "avenida: police car and uniform pieces (Blender)".

### Task 8: Seguranças com farda nova

**Files:**
- Modify:
  - `Game/GuardBody.luau`: as peças do `Models3D` são soldadas no R15 pelo `Config.GuardLook.Gear`. Sem o modelo, fica a peça
    feita por código de hoje.
  - `Shared/Config.luau`, `Config.GuardLook`:
    - `Kinds.Posto` → `Outfit = "Police"` (farda azul-escura, quepe, cinto com rádio e cassetete);
    - `Kinds.Eletronicos` → `Outfit = "Riot"` (colete preto POLÍCIA, capacete com viseira);
    - `Kinds.Joalheria` → `Outfit = "FBI"` (terno preto, colete azul FBI amarelo, óculos, ponto);
    - `Kinds.Policial` = a mesma farda do Posto, para a patrulha;
    - o `Pasteleiro` e o `SalvaVidas` ganham as peças do Blender;
    - `Gear = { [modelo] = { Part = "Head" | "UpperTorso" | "RightHand" | ..., Offset = {x, y, z}, Rot = {x, y, z} } }`.
  - `Shared/Strings.luau`: `GUARD_VEST_POLICIA` = "POLÍCIA" / "POLICE" e `GUARD_VEST_FBI` = "FBI" / "FBI". É um `TextLabel`
    no colete, com o atributo `TextKey`.
- Test: `avenida/tests/test_guard_look.py` (ou um caso no `config_spec`) e o `guards_check.py`

**Interfaces:**
- Consumes: os modelos da Task 7 em `Models3D`.
- Produces: o `GuardBody.Build(name, kind, index)` sem mudar a assinatura; o tipo `Policial` existe.

- [ ] **Step 1: Testes que falham.**
  - Cada peça citada num `Kinds.*.Gear` tem uma linha no `Gear` e um modelo no `models.json`.
  - `Kinds.Policial` existe.
  - As chaves `GUARD_VEST_*` existem em PT e EN.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** implementar o encaixe das peças.
  - A peça escala pelo tamanho do membro do boneco: o segurança mais gordo ou mais alto não fica com o quepe flutuando.
  - Nenhuma peça colide, pesa, entra em consulta ou dispara toque, como as de hoje.
- [ ] **Step 4:** rodar os quatro comandos, o `guards_check.py` e o `game_check.py`.
- [ ] **Step 5: Foto** `43_seguranca.jpg`: cada segurança com a farda nova e o policial da patrulha, posados na prévia com o
  boneco R15 da Task 7. **Commit:** "avenida: new guard uniforms (police, riot, FBI) with Blender pieces".

### Task 9: Fechamento da parte C

**Files:**
- Modify:
  - `avenida/LEIA-ME.md`: a lista de teste no Studio. Ela inclui:
    - fugir de cada zona com e sem esteira;
    - a polícia não entrar na praça nem nas bases;
    - o jogador do tutorial não ser seguido;
    - o malote e o item recuperados;
    - a viatura piscando de dia e de noite;
    - as fardas novas;
    - o contorno vermelho;
    - o celular com "gráficos baixos".
  - `avenida/docs/decisoes-e-pendencias.md`: C-1 a C-7 e as decisões das tarefas.
  - O `folhas_fase3.py` e o `album_fase3.pdf`, com as páginas da parte C.

- [ ] **Step 1:** rodar os quatro comandos e os checks `game_check.py`, `guards_check.py`, `police_check.py`,
  `swaps_check.py`, `models_check.py` e `terrain_check.py`, todos com 0 falhas.
- [ ] **Step 2:** fazer a folha final `44_parte_c.jpg` e o álbum com as páginas novas; mandar ao dono.
- [ ] **Step 3:** perguntar ao dono se pode publicar. Com o "sim", publicar como na parte D e conferir no ar.
- [ ] **Step 4: Commit:** "avenida: phase 3 part C closed (checks, docs, photos)".
