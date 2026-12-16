# Avenida do Assalto: primeiro teste (plano de implementação)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gerar `avenida/place/AvenidaDoAssalto.rbxlx`, um jogo do Roblox completo para o primeiro teste (zonas 1 a 5, 7 bases, assalto, malote, invasão, armas 1 a 7, save, PT/EN, PC e celular).

**Architecture:** Igual ao Zona Zero. Um gerador em Python (`avenida/builder/`) monta o mapa com peças e embute os scripts de `avenida/src` (estilo Rojo) no `.rbxlx`. As regras puras (fórmulas, sorteio, invasão, malote, combate, compras) ficam em módulos de `ReplicatedStorage/Shared` sem serviços do Roblox e são testadas com o Lune. A cola com o Roblox (servidor e tela) é conferida com selene e com a lista de teste no Studio da Tarefa 18.

**Tech Stack:** Luau (Roblox), Python 3 + `tools/rbxlx.py`, Lune (testes), selene (lint, `std = "roblox_lenient"` da raiz), pytest (gerador), Open Cloud do Roblox (envio de arte).

**Spec:** `avenida/docs/GDD.md` (versão 1.1). Os números das tabelas do GDD valem como estão lá; este plano diz onde cada um entra, sem repetir as tabelas.

## Global Constraints

- Todos os números do jogo ficam em `avenida/src/ReplicatedStorage/Shared/Config.luau`. Nenhum número de regra escrito direto na lógica.
- O que é "depois" no GDD entra no `Config` com `Enabled = false` e não aparece no jogo.
- O servidor decide tudo: o cliente só pede ("ataquei", "comprar X", "mirei aqui"). Todo pedido passa pelo `RateLimit` e é validado no servidor.
- Textos: o servidor manda **chaves** de `Strings` com argumentos; a tela monta em PT ou EN pelo `Locale` (copiados do Zona Zero). Toda chave existe em `pt` e `en`.
- Nada de nomes, marcas, personagens ou mapa de jogo existente. Estabelecimentos inventados, sem marcas reais.
- Violência Leve: sem sangue, sem morte. O `Humanoid` nunca morre por dano do jogo; quem cai a zero de fôlego fica tonto.
- Estilo de código: o mesmo do Zona Zero (tabs, comentários em português, `--!strict` não obrigatório, tipos onde ajudam). Um módulo por arquivo.
- IDs de itens (usados no Config, no save, nos remotes e nos nomes de ícone):
  - armas `Soco, Chinelo, TacoMadeira, PeDeCabra, Estilingue, TacoAluminio, Pistola` (depois: `LancaRede, EscopetaEspuma, BazucaGrana`);
  - estabelecimentos `Pastelaria, Quiosque, Posto, Eletronicos, Joalheria` (depois: `Banco, Museu, CofreVulcao`);
  - pistões `Ferro, Aco, Blindado` (depois: `Titanio, Quantico`);
  - decodificadores `Comum, Raro, Epico` (depois: `Lendario`).
- Commits pequenos, um por tarefa no mínimo, terminando com as duas linhas de atribuição pedidas na sessão. Push só para `claude/awesome-tesla-ey147e`.
- Comandos, sempre a partir de `/home/user/apggroup`:
  - testes puros: `lune run avenida/tests/run` (ou `lune run avenida/tests/run <parte do nome>`);
  - gerador: `python3 -m pytest avenida/tests -q` e `python3 avenida/builder/build.py`;
  - lint: `selene avenida/src`.

## Review Focus

1. **Jogador sai no meio de uma ação** (segurando o caixa, carregando malote, encaixando decodificador, dono saindo durante a invasão). Esperado: o caixa fica livre, o malote cai onde ele estava, o decodificador é cancelado e, se for o dono com invasão em andamento, 40% do cofre vai para os invasores no terreno ("O dono fugiu!"). Testes: `invasion_spec` (`OwnerLeft`) na Tarefa 4 e os itens 4, 6 e 9 da lista de Studio na Tarefa 18.
2. **Relógio estranho no save** (`LastSeen` no futuro, zero, ou de meses atrás). Esperado: a farm offline nunca dá valor negativo e nunca passa do tamanho do cofre. Teste: `formulas_spec` (`OfflineVault`) na Tarefa 2.
3. **Pedido de compra repetido ou inválido** (clicar 5 vezes rápido, pular nível, ★4 no teste, arma sem Planta, dinheiro a menos). Esperado: só a primeira compra válida acontece e nunca fica dinheiro negativo. Teste: `purchase_spec` na Tarefa 5.
4. **Dois invasores e o dono na mesma porta.** Esperado: os pontos somam, cada invasor pega um malote por abertura, o segundo pega 40% do que sobrou e o dono não recolhe o cofre enquanto há alarme. Teste: `invasion_spec` na Tarefa 4.
5. **Celular deitado (844 × 390).** Esperado: HUD, painéis e botões de atacar e de prompt cabem e dá para tocar. Teste: item 10 da lista de Studio na Tarefa 18 (emulador de aparelho do Studio).

---

## Mapa de arquivos

```
avenida/
  builder/
    common.py      peças, cores com variação de ±6%, afastamento de 0,05 stud, registro de caixas para o teste de cintilação
    world.py       praça, 7 terrenos, avenida, 8 zonas e biomas, obras das zonas 6 a 8
    shops.py       os 5 estabelecimentos (caixa, postos de segurança, câmeras, lasers, porta dos fundos)
    build.py       serviços, iluminação (GDD 13.2), pastas e scripts; escreve o .rbxlx
  place/AvenidaDoAssalto.rbxlx   (gerado, vai para o git como o do Zona Zero)
  src/ReplicatedStorage/Shared/
    Config.luau  Strings.luau  Locale.luau  Format.luau  Rng.luau
    Formulas.luau  Drops.luau  InvasionRules.luau  CarryRules.luau  CombatRules.luau  PurchaseRules.luau
    WeaponBuilder.luau  AssetIds.luau
  src/ServerScriptService/Main.server.luau
  src/ServerScriptService/Game/
    Registry  Remotes  Data  RateLimit  Plots  Economy  Carry  Shops  Combat  Guards  Invasion  Tutorial  Analytics
  src/StarterPlayer/StarterPlayerScripts/
    ClientMain.client.luau  UIKit  Juice  Hud  BasePanel  JunkShop  WorldSigns  Highlights  ZoneLight  FX  Alarm  Cutscenes  TutorialUI
  tests/
    run.luau  *_spec.luau  test_builder.py
  art/icons/*.png   (já existe: 21 ícones do Higgsfield)
  art/blender/      scripts bpy e exportações (Tarefa 19)
  LEIA-ME.md
tools/roblox_assets.py   envio de arte pela Open Cloud (Tarefa 19)
```

## Contratos entre servidor e tela (fixados na Tarefa 1, usados por todas)

`Remotes` cria em `ReplicatedStorage.Remotes`:

| Nome | Tipo | Direção | Argumentos |
|---|---|---|---|
| `State` | RemoteEvent | servidor → jogador | `(snapshot: StateSnapshot)` |
| `Buy` | RemoteFunction | jogador → servidor | `(kind: string, id: string?) -> (ok: boolean, reasonKey: string?)` |
| `Attack` | RemoteEvent | jogador → servidor | `(weaponId: string, aimPoint: Vector3?)` |
| `Effect` | UnreliableRemoteEvent | servidor → jogadores | `(name: string, at: Vector3 \| Instance, extra: { [string]: any }?)` |
| `Event` | RemoteEvent | servidor → jogador | `(kind: string, data: { [string]: any })` |
| `Notify` | RemoteEvent | servidor → jogador(es) | `(key: string, args: { [string]: any }, kind: "info" \| "good" \| "bad")` |
| `Alarm` | RemoteEvent | servidor → dono | `(active: boolean, invaderName: string?, plotIndex: number?)` |
| `TitleDone` | RemoteEvent | jogador → servidor | `()` (saiu da tela de título; libera o personagem) |

`StateSnapshot` (tabela simples, montada por `Economy.Snapshot(player)`):
`Wallet, Vault, VaultCap, Income, House, Fence, Farm, Speed, Stamina, Pistons {Ferro, Aco, Blindado}, Decoders {Comum, Raro, Epico}, Parts, Blueprints {[weaponId]=true}, Weapons {[weaponId]=star}, Security, ProtectedUntil, ShieldLeft, Cooldowns {[shopId]=os.time de reabrir}, Tutorial, PlotIndex`.

`Event.kind` usados: `"Delivered" {amount, drops, origin}`, `"Knocked" {seconds}`, `"Unlocked" {shopId}`, `"FirstDelivery" {}`, `"OwnerFled" {amount}`, `"Bought" {kind, id}`.

Atributos de instância usados pela tela: no personagem `Stamina`, `MaxStamina`, `Knocked` (bool), `Carrying` (número do malote ou 0), `Plot` (índice); no modelo do terreno `Owner` (UserId), `OwnerName`, `Vault`, `Security`, `ProtectedUntil`, `ShieldUntil`, `Alarm` (bool); no segurança `IsGuard`, `Chasing` (bool); no caixa `ShopId`.

---

### Task 1: Esqueleto, ferramentas e o primeiro `.rbxlx`

**Files:**
- Create: `avenida/builder/common.py`, `avenida/builder/build.py`, `avenida/tests/run.luau`, `avenida/tests/strings_spec.luau`, `avenida/tests/test_builder.py`
- Create (copiar e adaptar): `Shared/Locale.luau`, `Shared/Strings.luau` (do Zona Zero); `Shared/Rng.luau`, `Shared/Format.luau` (do Bate a Meta); `Game/Registry.luau`, `Game/Remotes.luau`, `Game/Data.luau`, `Main.server.luau` (do Zona Zero); `Shared/Config.luau` (só `DataStoreName = "AvenidaDoAssalto_v1"` e `Player` por enquanto)
- Create: `Game/RateLimit.luau`

**Interfaces:**
- Produces:
  - `RateLimit.Allow(player: Player, action: string, perSecond: number): boolean` (balde por jogador e ação; limpa em `PlayerRemoving`).
  - `Data.Load/Get/Save/Remove` com a mesma assinatura do Zona Zero. `defaultData()` devolve: `Wallet=0, Vault=0, LastSeen=0, House=1, Fence=0, Farm=1, Speed=0, Stamina=0, Pistons={Ferro=0,Aco=0,Blindado=0}, Decoders={Comum=0,Raro=0,Epico=0}, Parts=0, Blueprints={}, Weapons={Soco=1}, PlayTime=0, Tutorial=0, Stats={Robberies=0,Invasions=0,Delivered=0}, SaveSeq=0`. O `reconcile` também completa as subtabelas.
  - `Remotes` com a tabela de contratos acima, mais `Remotes.NotifyPlayer(player, key, args?, kind?)` e `Remotes.NotifyAll(key, args?, kind?)`.
  - `common.py`: `part(name, size, cframe, color, material="SmoothPlastic", **kw) -> Inst`, `box(name, cx, cy, cz, sx, sy, sz, color, material="SmoothPlastic", ry=0, **kw) -> Inst`, `vary(color, rng) -> tuple` (±6% no brilho), `BOXES` (lista de `(name, center, size, ry)` de toda peça criada).
  - `build.py`: `build(out_path: str | None = None) -> str` (devolve o caminho escrito).

- [ ] **Step 1: Instalar lune e selene**

Baixar os binários Linux x86_64 das releases mais novas no GitHub (`lune-org/lune`, `Kampfkarren/selene`) para `~/.local/bin`.
Run: `lune --version && selene --version`
Expected: as duas versões impressas.

- [ ] **Step 2: Escrever os testes que falham**

`avenida/tests/run.luau`: cópia de `bateameta/tests/run.luau` com `ROOT = "avenida/src"` e `TESTS = "avenida/tests"`.

`strings_spec.luau`:
```lua
return function(t)
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	for key in Strings.pt do t.check(Strings.en[key] ~= nil, "falta en." .. key) end
	for key in Strings.en do t.check(Strings.pt[key] ~= nil, "falta pt." .. key) end
	t.eq(Strings.pt.GAME_NAME, "AVENIDA DO ASSALTO", "nome pt")
	t.eq(Strings.en.GAME_NAME, "HEIST AVENUE", "nome en")
end
```

`test_builder.py`:
```python
def test_place_is_written_and_parses(tmp_path):
    out = build.build(str(tmp_path / "a.rbxlx"))
    root = ET.parse(out).getroot()
    assert root.tag == "roblox"

def test_lighting_matches_gdd_13_2(tmp_path):
    # Lighting: Technology Future(4), Brightness 3, ClockTime 14.5, Ambient (110,120,145), OutdoorAmbient (150,160,190), ShadowSoftness 0.5
    # Atmosphere Density 0.32 Offset 0 Glare 0.3 Haze 1; Bloom 0.8/40/1.6; SunRays 0.05/0.6; ColorCorrection 0.2/0.25/0.02 tint (248,244,255)
    props = lighting_props(build.build(str(tmp_path / "a.rbxlx")))
    assert props["Lighting"]["ClockTime"] == 14.5 and props["Bloom"]["Threshold"] == 1.6
```
(`lighting_props` é um ajudante no próprio teste que lê as propriedades do XML.)

- [ ] **Step 3: Rodar e ver falhar**

Run: `lune run avenida/tests/run strings` e `python3 -m pytest avenida/tests -q`
Expected: FAIL (arquivos não existem).

- [ ] **Step 4: Implementar**

Copiar os módulos listados, trocar nomes de jogo e remover o que é do battle royale. `Strings` começa com `GAME_NAME`, `PLAY`, `SKIP` e as mensagens de erro de save. `build.py` monta `Lighting` com os valores do GDD 13.2, `Terrain` com `Clouds` (cobertura 0,5), `Players.CharacterAutoLoads = false`, `StarterPlayer` com `CharacterWalkSpeed = 16`, uma praça provisória (disco de raio 45) e as pastas `ReplicatedStorage/Shared`, `Models3D`, `VFX`. `Main.server` liga os sistemas pelo laço de `pcall` do Zona Zero (lista vazia por enquanto) e carrega o save ao entrar.

- [ ] **Step 5: Rodar e ver passar**

Run: `lune run avenida/tests/run && python3 -m pytest avenida/tests -q && selene avenida/src && python3 avenida/builder/build.py`
Expected: `1 ok, 0 falharam`, pytest verde, selene sem erros, `wrote avenida/place/AvenidaDoAssalto.rbxlx`.

- [ ] **Step 6: Commit** (`avenida: skeleton, tools and first place file`)

---

### Task 2: `Config` completo e `Formulas`

**Files:**
- Modify: `Shared/Config.luau`
- Create: `Shared/Formulas.luau`, `tests/formulas_spec.luau`, `tests/config_spec.luau`

**Interfaces:**
- Produces (`Config`): `Map` (GDD 4), `House[1..6]` e `Fence[0..5]` (5.1, 5.2, com `Enabled`), `Farm` (`Base=2, Growth=1.6, CostBase=100, CostGrowth=1.9, MaxLevel=10, MaxLevelFull=20`), `Pistons[id]` (5.4), `Decoders[id]` (6.1), `Invasion` (6.2 e 6.3: `HoldDoor=1, SecondsPerPoint=1.5, StayRadius=10, ResetAfter=45, OpenFor=25, StealHold=3, StealCut=0.4, MinVault=10, ProtectAfterSteal=180, NewbieShield=600, NewbieWarnAt=540`), `Shops[id]` (7.1 com `Zone, Start, Hold, Money, Drops, Reopen, Enabled`), `Guards[kind]` (7.3), `Alarm = {Duration=30}`, `Carry` (8: `SpeedMult=0.75, DropTime=20, PickHold=0.5, MaxCarry=180, CheckEvery=0.15`), `Weapons[id]` (9.1 com `Index, Kind, Damage, Range, Cooldown, Price, Blueprint, Enabled` e extras), `Stars` (`MaxTest=3, Max=5, DamagePerStar=0.15, PunchPrice=200`), `Upgrades` (11: `Speed={Base=16, Per=2, Max=6, CostBase=500, CostGrowth=2.2}`, `Stamina={Base=100, Per=20, Max=5, CostBase=800, CostGrowth=2.4}`), `Combat` (10: `Regen=10, RegenDelay=4, KnockTime=3, GetUpProtect=2, MeleeCone=70, OwnerHomeMult=0.5`), `Zones[1..8]` (nome, cores e luz da 13.1), `Lighting` (13.2), `UI.Colors` (as variáveis do Figma), `Animations` (IDs vazios), `Analytics` (nomes dos eventos da 14).
- Produces (`Formulas`, todas puras, dinheiro arredondado com `math.floor(x + 0.5)`):
  - `FarmIncome(level: number): number` (por segundo, sem arredondar)
  - `FarmCost(level: number): number` (custo para chegar ao nível; 0 no nível 1)
  - `VaultCap(houseLevel: number, farmLevel: number): number` (minutos da casa × 60 × renda)
  - `UpgradeCost(kind: "House" | "Fence" | "Farm" | "Speed" | "Stamina", nextLevel: number): number?` (nil acima do máximo do teste)
  - `WalkSpeed(speedLevel: number): number` e `MaxStamina(staminaLevel: number): number`
  - `Security(pistons: {[string]: number}, slots: number): number` (melhores primeiro)
  - `StarCost(weaponId: string, toStar: number): (money: number, parts: number)`
  - `WeaponDamage(weaponId: string, star: number): number`
  - `StealAmount(vault: number): number` (0 abaixo de `MinVault`)
  - `OfflineVault(vault: number, income: number, cap: number, lastSeen: number, now: number): number`

- [ ] **Step 1: Escrever os testes que falham** (`formulas_spec.luau`, valores tirados do GDD):

```lua
local near = function(a, b) return math.abs(a - b) < 0.05 end
t.check(near(F.FarmIncome(1), 2) and near(F.FarmIncome(10), 137.44), "renda")
t.eq(F.FarmCost(5), 686, "farm 5"); t.eq(F.FarmCost(10), 16984, "farm 10"); t.eq(F.FarmCost(1), 0, "farm 1")
t.eq(F.UpgradeCost("House", 2), 2000); t.eq(F.UpgradeCost("House", 4), 250000); t.eq(F.UpgradeCost("House", 5), nil)
t.eq(F.UpgradeCost("Fence", 1), 1000); t.eq(F.UpgradeCost("Fence", 4), nil)
t.eq(F.UpgradeCost("Speed", 1), 500); t.eq(F.UpgradeCost("Speed", 3), 2420); t.eq(F.UpgradeCost("Speed", 7), nil)
t.eq(F.UpgradeCost("Stamina", 4), 11059)
t.eq(F.WalkSpeed(0), 16); t.eq(F.WalkSpeed(6), 28); t.eq(F.MaxStamina(5), 200)
t.eq(F.VaultCap(3, 10), math.floor(15 * 60 * F.FarmIncome(10) + 0.5))
t.eq(F.Security({ Ferro = 5, Aco = 1, Blindado = 1 }, 3), 6, "melhores primeiro")
t.eq(F.Security({ Ferro = 1 }, 4), 1)
local m, p = F.StarCost("TacoMadeira", 3); t.eq(m, 2000); t.eq(p, 12)
local m2 = F.StarCost("Soco", 2); t.eq(m2, 40)
t.check(near(F.WeaponDamage("TacoMadeira", 3), 19.5), "estrela +15%")
t.eq(F.StealAmount(9), 0); t.eq(F.StealAmount(1000), 400)
-- OfflineVault: relógio estranho
t.eq(F.OfflineVault(100, 2, 600, 1000, 900), 100, "LastSeen no futuro não tira nada")
t.eq(F.OfflineVault(100, 2, 600, 0, 5000), 100, "LastSeen 0 = save novo, sem ganho")
t.eq(F.OfflineVault(100, 2, 600, 1000, 1000 + 10^7), 600, "limitado ao cofre")
t.eq(F.OfflineVault(100, 2, 600, 1000, 1100), 300)
```

`config_spec.luau`: todo `Shops[id].Enabled` é `true` só para os 5 do teste; `Weapons` 1 a 7 ligadas e 8 a 10 desligadas; todo `Shops[id].Drops` aponta para decodificadores, pistões ou armas que existem; `#Zones == 8`.

- [ ] **Step 2: Rodar e ver falhar** (`lune run avenida/tests/run formulas`: FAIL, módulo não existe)
- [ ] **Step 3: Implementar `Config` e `Formulas`** com as assinaturas acima. A cerca de nível N custa a tabela 5.2; casa a tabela 5.1. `VaultCap` arredonda para inteiro.
- [ ] **Step 4: Rodar e ver passar** (`lune run avenida/tests/run`: tudo OK)
- [ ] **Step 5: Commit** (`avenida: config from the GDD and pure formulas`)

---

### Task 3: Sorteio de itens (`Drops`)

**Files:** Create `Shared/Drops.luau`, `tests/drops_spec.luau`

**Interfaces:**
- Consumes: `Config.Shops[id].Drops` (lista de `{Kind = "Decoder" | "Piston" | "Parts" | "Blueprint", Id, Chance, Count}`; `Parts` sempre cai), `Rng`.
- Produces: `Drops.Roll(shopId: string, rng: Rng, owned: { Weapons: {[string]: number}, Blueprints: {[string]: boolean} }): { Decoders: {[string]: number}, Pistons: {[string]: number}, Parts: number, Blueprints: {[string]: boolean} }`

- [ ] **Step 1: Teste que falha**
```lua
local r = Rng.new(1)
local out = Drops.Roll("Posto", r, { Weapons = { Soco = 1 }, Blueprints = {} })
t.eq(out.Parts, 2, "Peças ×2 sempre")
-- frequência: 20.000 sorteios, Comum no Posto ≈ 25% (±1,5 pp), Planta do Pé de Cabra ≈ 10%
-- quem já tem a arma ou a Planta nunca recebe a Planta
local seen = 0
for _ = 1, 20000 do if Drops.Roll("Posto", r, { Weapons = { PeDeCabra = 1 }, Blueprints = {} }).Blueprints.PeDeCabra then seen += 1 end end
t.eq(seen, 0, "Planta de arma que já tem")
-- Pastelaria nunca dá Peças; Joalheria pode dar Épico (~3%)
```
- [ ] **Step 2: Ver falhar** · [ ] **Step 3: Implementar** (cada item sorteado sozinho com `rng:Chance`) · [ ] **Step 4: Ver passar** · [ ] **Step 5: Commit** (`avenida: drop rolls`)

---

### Task 4: Regras da invasão (`InvasionRules`)

**Files:** Create `Shared/InvasionRules.luau`, `tests/invasion_spec.luau`

**Interfaces:**
- Produces (estado é uma tabela simples; `now` sempre vem de fora):
  - `InvasionRules.new(): DoorState` (`{Removed=0, Working={}, LastProgress=0, OpenUntil=0, ProtectedUntil=0, StoleThisOpening={}}`)
  - `PickDecoder(owned: {[string]: number}, missing: number): string?` (o menor que sozinho cobre; senão o maior que tiver; nil sem nenhum)
  - `CanStart(s, security, now, isOwner, shieldActive): (boolean, string?)` (motivos: `"OWNER"`, `"PROTECTED"`, `"SHIELD"`, `"OPEN"`, `"NO_SECURITY"`)
  - `Start(s, invaderId, points, now)` · `Cancel(s, invaderId)` (decodificador perdido)
  - `Tick(s, security, now): "opened" | "closed" | "reset" | nil` (completa quem passou de `points × 1,5 s`; `"opened"` quando `Removed ≥ security`; `"closed"` depois de 25 s aberta, zerando o progresso; `"reset"` depois de 45 s sem decodificador completo)
  - `IsOpen(s, security, now): boolean` (segurança 0 = sempre aberta para invasor)
  - `VaultLocked(s, now): boolean` (decodificador trabalhando ou porta aberta)
  - `TrySteal(s, invaderId, vault, now): number` (devolve o valor do malote ou 0; um por invasor por abertura; marca proteção de 180 s ao fechar)
  - `OwnerLeft(s, vault, invadersOnPlot: {any}, now): {[any]: number}` (divide `StealAmount(vault)` igualmente se havia invasão em andamento; senão tabela vazia)

- [ ] **Step 1: Testes que falham**, um bloco por regra do GDD 6.2 e 6.3:
```lua
t.eq(IR.PickDecoder({ Comum = 3, Raro = 1, Epico = 1 }, 2), "Raro")
t.eq(IR.PickDecoder({ Comum = 3, Epico = 1 }, 2), "Epico")
t.eq(IR.PickDecoder({ Comum = 3 }, 5), "Comum")          -- nenhum cobre: o maior que tem
t.eq(IR.PickDecoder({}, 1), nil)
local s = IR.new(); IR.Start(s, "A", 2, 0)
t.eq(IR.Tick(s, 3, 2.9), nil); IR.Tick(s, 3, 3.0); t.eq(s.Removed, 2)
IR.Start(s, "B", 1, 3); t.check(IR.VaultLocked(s, 3.5), "cofre trancado com decodificador")
t.eq(IR.Tick(s, 3, 4.5), "opened"); t.check(IR.IsOpen(s, 3, 20))
t.eq(IR.TrySteal(s, "A", 1000, 21), 400); t.eq(IR.TrySteal(s, "A", 600, 22), 0); t.eq(IR.TrySteal(s, "B", 600, 22), 240)
t.eq(IR.Tick(s, 3, 4.5 + 25), "closed"); t.check(not IR.IsOpen(s, 3, 30))
t.eq(select(2, IR.CanStart(s, 3, 31, false, false)), "PROTECTED")   -- 3 min depois de roubo
-- 45 s sem completar zera; cancelar não conta; segurança 0 sempre aberta; dono não começa
-- OwnerLeft com 2 invasores e cofre 1000 → 200 cada; sem invasão em andamento → {}
```
- [ ] **Step 2: Ver falhar** · [ ] **Step 3: Implementar** · [ ] **Step 4: Ver passar** · [ ] **Step 5: Commit** (`avenida: invasion rules`)

---

### Task 5: Regras do malote, do combate e das compras

**Files:** Create `Shared/CarryRules.luau`, `Shared/CombatRules.luau`, `Shared/PurchaseRules.luau`, `tests/carry_spec.luau`, `tests/combat_spec.luau`, `tests/purchase_spec.luau`

**Interfaces:**
- `CarryRules.TeleportLimit(speed: number, dt: number): number` = `(speed × 2 + 30) × dt + 8`
- `CarryRules.Check(track: {Strikes: number, LastPos: Vector3?, LastT: number?}, pos: Vector3, t: number, speed: number): "ok" | "drop"` (duas passadas seguidas acima do limite = `"drop"`; uma dentro zera as faltas). Usa só `.X/.Y/.Z` e aritmética, para rodar no Lune com uma tabela `{X, Y, Z}`.
- `CarryRules.MinDeliveryTime(distance: number, carrySpeed: number): number` = `distance / (carrySpeed × 1,3)` **(decisão do plano: 30% de folga para lag)**
- `CarryRules.OnPickup(m: {Kind: "shop" | "invasion", VictimId: any?}, pickerId: any): "return_to_vault" | "carry"`
- `CarryRules.OnExpire(m): "return_to_vault" | "vanish"` · `CarryRules.Expired(pickedAt, now): boolean` (180 s)
- `CombatRules.CanHit(a: {Id, Knocked, ProtectedUntil, InPlaza, Carrying}, v: same, now): boolean` (não acerta tonto, protegido ao levantar, nem quem está na praça sem malote; o atacante com malote não ataca)
- `CombatRules.Damage(weaponId, star, victimIsOwnerAtHome: boolean, targetKind: "player" | "guard" | "gate"): number` (metade para dono em casa contra invasor; Pé de Cabra 3x em portão)
- `CombatRules.InCone(origin: {X,Y,Z}, look: {X,Y,Z}, target: {X,Y,Z}, range: number, coneDeg: number): boolean`
- `PurchaseRules.Validate(profile, kind: "House" | "Fence" | "Farm" | "Speed" | "Stamina" | "Piston" | "Decoder" | "Weapon" | "Star", id: string?): (ok: boolean, cost: {Money: number, Parts: number}?, reasonKey: string?)`. Os motivos são conferidos nesta ordem, e o primeiro que falhar é o devolvido: `"DISABLED"`, `"NOT_FOR_SALE"`, `"OWNED"` ou `"NOT_OWNED"`, `"MAX_LEVEL"`, `"NEED_BLUEPRINT"`, `"NO_MONEY"`, `"NO_PARTS"`.
- `PurchaseRules.Apply(profile, kind, id)`: valida de novo e aplica (desconta, sobe nível, gasta Planta). Devolve `(ok, reasonKey?)`. Nunca deixa dinheiro ou Peças negativos.

- [ ] **Step 1: Testes que falham**
  - `carry_spec`: limite em 16 e 0,15 s = 17,3; um salto de 40 studs uma vez = `"ok"`, duas seguidas = `"drop"`; `OnPickup` do dono num malote de invasão = `"return_to_vault"`; `OnExpire` de assalto = `"vanish"`.
  - `combat_spec`: praça sem malote = não acerta; praça com malote = acerta; tonto não leva; `Damage("PeDeCabra", 1, false, "gate") == 66`; dono em casa leva metade; cone de 70° (alvo a 30° acerta, a 40° não); alcance.
  - `purchase_spec` (Review Focus 3):
```lua
local p = { Wallet = 600, Parts = 0, House = 1, Fence = 0, Farm = 1, Speed = 0, Stamina = 0, Pistons = { Ferro = 0, Aco = 0, Blindado = 0 }, Decoders = { Comum = 0, Raro = 0, Epico = 0 }, Blueprints = {}, Weapons = { Soco = 1 } }
t.check(PR.Apply(p, "Weapon", "Chinelo")); t.eq(p.Wallet, 100); t.eq(p.Weapons.Chinelo, 1)
t.eq(select(2, PR.Apply(p, "Weapon", "Chinelo")), "OWNED")
t.eq(select(2, PR.Apply(p, "Weapon", "PeDeCabra")), "NEED_BLUEPRINT")
p.Wallet = 10^9; p.Parts = 999; p.Weapons.TacoMadeira = 3
t.eq(select(2, PR.Apply(p, "Star", "TacoMadeira")), "MAX_LEVEL")        -- ★3 é o teto do teste
t.eq(select(2, PR.Apply(p, "Decoder", "Raro")), "NOT_FOR_SALE")          -- só o Comum se compra
p.Wallet = 10; for _ = 1, 5 do PR.Apply(p, "Speed") end; t.eq(p.Speed, 0); t.check(p.Wallet >= 0)
```
- [ ] **Step 2: Ver falhar** · [ ] **Step 3: Implementar** · [ ] **Step 4: Ver passar** · [ ] **Step 5: Commit** (`avenida: carry, combat and purchase rules`)

---

### Task 6: O mapa no gerador

**Files:** Create `avenida/builder/world.py`, `avenida/builder/shops.py`; Modify `build.py`, `tests/test_builder.py`

**Interfaces:**
- Produces (no `.rbxlx`, nomes que o servidor procura):
  - `Workspace.Map` (chão, praça, avenida, biomas), `Workspace.Map.Plaza` (Part invisível, cilindro raio 45, `CanCollide=false`, atributo `SafeZone=true`), `Workspace.Map.Spawn` (SpawnLocation), `Workspace.Map.JunkShop` (balcão do Ferro-Velho com `Attachment` `PromptPoint`).
  - `Workspace.Plots.Plot1..7`: Model com `Ground` (60 × 70), `Bounds` (Part invisível 60 × 40 × 70 para saber quem está dentro), `Anchors` (Folder com Attachments `House`, `Door`, `Vault`, `Farm`, `Gate`, `Sign`, `Spawn`), atributos `Index`, `AngleDeg`. A frente aponta para a praça.
  - `Workspace.Zones.Zone1..8`: Part invisível 200 × 60 × 240 com atributo `Zone`.
  - `Workspace.Shops.<ShopId>`: Model com `Register` (Part com `ShopId`), `GuardPosts` (Parts, uma por segurança da 7.3), `BackDoor` (Part), `Alarm` (Part com `PointLight` desligada), e mais `Cameras` (Eletrônicos, 3 Parts no teto) e `Lasers` (Joalheria, 4 faixas no chão). Atributos `ShopId`, `Zone`.
  - Zonas 6 a 8: obras com a placa "Em breve" (SurfaceGui com chave de texto `SOON`, preenchida pela tela) e uma `Barrier` sólida no fim da zona 5.
- `common.check_overlaps(boxes) -> list[str]`: acusa duas peças com faces coplanares que se sobrepõem (z-fighting). Só para peças sem giro ou com giro múltiplo de 90°.

- [ ] **Step 1: Testes que falham** (em `test_builder.py`):
  - 7 terrenos com centro a 140 ± 0,5 studs da origem, ângulos 90° a 270° de 30 em 30, cada um com a frente para a praça;
  - avenida de x = 45 até x = 1645, largura 36;
  - zona N cobre x de `45 + 200(N−1)` a `45 + 200N`;
  - 5 lojas ligadas, cada uma com `Register`, tantos `GuardPosts` quanto a 7.3 pede (Pastelaria 1 pasteleiro, Quiosque 1, Posto 2, Eletrônicos 3, Joalheria 3), 3 câmeras nos Eletrônicos e 4 lasers na Joalheria;
  - `check_overlaps(common.BOXES) == []`;
  - variação de cor: duas peças "Grass" seguidas não têm a mesma cor.
- [ ] **Step 2: Ver falhar** (`python3 -m pytest avenida/tests -q`)
- [ ] **Step 3: Implementar** os biomas da seção 4 com as paletas da 13.1, semente fixa `random.Random(20261215)`. Formas e decoração ficam a critério (GDD 17), dentro das medidas. Afastar 0,05 stud as peças encostadas.
- [ ] **Step 4: Ver passar** e gerar o `.rbxlx` (`python3 avenida/builder/build.py`)
- [ ] **Step 5: Commit** (`avenida: map, plots, avenue and shops in the builder`)

---

### Task 7: Servidor base e terrenos (`Plots`)

**Files:** Create `Game/Plots.luau`; Modify `Main.server.luau`

**Interfaces:**
- Consumes: `Data`, `Formulas`, `Config.House/Fence/Farm`, o mapa da Tarefa 6.
- Produces:
  - `Plots.Assign(player): number?` (primeiro terreno livre; nil com servidor cheio) · `Plots.Release(player)`
  - `Plots.Of(player): Model?` · `Plots.OwnerOf(plot: Model): Player?` · `Plots.IsInside(player, plot): boolean` (pela `Bounds`) · `Plots.PlayersInside(plot): {Player}`
  - `Plots.Rebuild(player)`: monta casa, cercado e portão, farm, porta com um pistão por vaga ocupada e cofre conforme os níveis. Usa modelo de `ReplicatedStorage/Models3D/<Nome>` se existir (`Casa1..4`, `Cerca1..3`, `Farm`, `Cofre`, `Porta`, `Pistao<Id>`), senão peças.
  - `Plots.SetSignAttributes(player)` (atributos do modelo do terreno: `Owner`, `OwnerName`, `Vault`, `Security`, `ProtectedUntil`, `ShieldUntil`, `Alarm`).
  - Grupos de colisão: `GatePlot<i>` não colide com `OwnerPlot<i>` (dono) nem com `ExitPlot<i>`. O servidor põe no `ExitPlot<i>` quem não é dono e está dentro da `Bounds`, e tira quando sai. Assim o portão nunca prende ninguém (GDD 5.2).
- `Main.server`: ao entrar, carrega o save, `Plots.Assign`, cria o personagem na `Spawn` do terreno só depois do `TitleDone` (ou 20 s), aplica `WalkSpeed(Speed)`, `MaxStamina`, Humanoid com `MaxHealth = math.huge` e `BreakJointsOnDeath = false`. Quem cair abaixo de y = −50 volta para a própria base. Salva `PlayTime` e `LastSeen = os.time()` em todo save.

- [ ] **Step 1:** `selene avenida/src` e o build passam com o `Plots` ligado no `Main`.
- [ ] **Step 2:** acrescentar à lista de Studio da Tarefa 18: "entrar com 2 jogadores (Test > 2 Players): cada um nasce no seu terreno; o outro não entra pelo portão; quem é empurrado para dentro sai pelo portão".
- [ ] **Step 3: Commit** (`avenida: server bootstrap and plots`)

---

### Task 8: Economia (`Economy`)

**Files:** Create `Game/Economy.luau`

**Interfaces:**
- Consumes: `Formulas`, `PurchaseRules`, `Data`, `Plots`, `Remotes`.
- Produces:
  - `Economy.Snapshot(player): StateSnapshot` · `Economy.Push(player)` (manda `State`, no máximo 4 vezes por segundo)
  - `Economy.AddWallet(player, amount: number, reasonKey: string?)` · `Economy.AddVault(player, amount: number)` (limitado ao `VaultCap`)
  - `Economy.Collect(player)` (cofre → carteira; recusa com `VAULT_LOCKED` se `Invasion.VaultLocked(player)`)
  - farm: a cada 1 s soma `FarmIncome` no cofre de cada jogador online; ao carregar aplica `OfflineVault`.
  - `Buy` (RemoteFunction): `RateLimit.Allow(player, "Buy", 5)`, depois `PurchaseRules.Apply`, depois `Plots.Rebuild`, `Effect("CashRain")` e `Event("Bought")`. Comprar decodificador ou pistão, arma ou estrela só funciona perto do balcão do Ferro-Velho (até 20 studs). Melhorias da base só dentro do próprio terreno. Comprar a arma recomendada de uma zona (`Config.Shops[id].Weapon`, a mesma da placa da zona) manda `Event("Unlocked", {shopId})`, que a Tarefa 16 usa na cutscene.
  - ProximityPrompt no cofre (só o dono vê; `HoldDuration = 0.5`) chama `Collect`.

- [ ] **Step 1:** selene e build passam.
- [ ] **Step 2:** lista de Studio: "o cofre enche sozinho; segurar E recolhe; comprar Farm 2 tira $100 da carteira e aumenta a renda".
- [ ] **Step 3: Commit** (`avenida: economy, vault and purchases`)

---

### Task 9: Malote (`Carry`)

**Files:** Create `Game/Carry.luau`

**Interfaces:**
- Consumes: `CarryRules`, `Drops`, `Economy`, `Plots`.
- Produces:
  - `Carry.Give(player, m: {Kind: "shop" | "invasion", Amount: number, ShopId: string?, VictimId: number?}): boolean` (falha se já carrega)
  - `Carry.Drop(player, reason: "knocked" | "teleport" | "timeout" | "left")` (cria o malote no chão com prompt de 0,5 s e 20 s de vida)
  - `Carry.IsCarrying(player): boolean`
  - Efeitos no personagem: modelo do malote nas costas (`Models3D/Malote` ou peças), atributo `Carrying`, velocidade × 0,75, ferramenta desequipada, pulo normal.
  - Laço de 0,15 s: `CarryRules.Check` (dropa no lugar), `Expired` (3 min) e entrega ao entrar na `Bounds` do próprio terreno, conferindo `MinDeliveryTime`. Entrega de assalto: carteira + `Drops.Roll` com `Random` do servidor via `Rng.new(os.clock()*1e6 // 1)`, mais `Event("Delivered")` e, na primeira vez, `Event("FirstDelivery")`. Entrega de invasão: carteira.
  - `PlayerRemoving`: `Drop(player, "left")`.

- [ ] **Step 1:** selene e build passam.
- [ ] **Step 2:** lista de Studio (itens 4 e 6 da Tarefa 18).
- [ ] **Step 3: Commit** (`avenida: loot bag carry, drop, delivery and anti-teleport`)

---

### Task 10: Assaltos (`Shops`) e HUD mínimo jogável

**Files:** Create `Game/Shops.luau`, `StarterPlayerScripts/UIKit.luau`, `Juice.luau`, `Hud.luau`, `ClientMain.client.luau`

**Interfaces:**
- `Shops`: cria o ProximityPrompt no `Register` (`HoldDuration = Config.Shops[id].Hold`, `RequiresLineOfSight = false`). `PromptButtonHoldBegan` liga o alarme por 30 s (`Shops.AlarmOn(shopId): boolean` para os seguranças lerem) e marca o caixa como ocupado; outro jogador vê o prompt desligado. `Triggered` confere de novo a distância, se a loja está fechada para ele e se ele carrega malote, e então `Carry.Give({Kind = "shop", Amount = Money, ShopId})`, guardando o horário de reabrir no `Cooldowns`. Soltar o botão, ser nocauteado ou sair libera o caixa.
- `UIKit` e `Juice`: copiar do Steal a Critter. No `textStroke`, usar `LineJoinMode = Enum.LineJoinMode.Miter`. Trocar a paleta por `Config.UI.Colors`.
- `Hud`: `Hud.Mount(screenGui)`, `Hud.Update(snapshot)`. Mostra carteira com renda, barra de fôlego dentro de `CanvasGroup`, decodificadores, Peças e botão Base. Respeita `TOP_INSET = max(58, GuiInset)` e o `UIScale` automático do Steal a Critter (0,55 a 1,25 em relação a 1280 × 720). Ícones por `AssetIds[nome]`, com rótulo de texto se não houver ID.
- `ClientMain`: liga `Hud`, recebe `State`, `Notify` (avisos no meio da tela) e `Event("Delivered")` (`Juice.MoneyPop` e confete).

- [ ] **Step 1:** selene e build passam.
- Caixa fechado só para um jogador: a tela esconde o prompt localmente (`prompt.Enabled` no cliente) enquanto `Cooldowns[shopId]` não passou. Se o pedido chegar mesmo assim, o servidor recusa com `Notify("SHOP_CLOSED", {time})`.

- [ ] **Step 2:** **marco jogável 1.** Lista de Studio: "correr até a Pastelaria, segurar E por 3 s, levar o malote para casa e ver +$60 na carteira; a Pastelaria fica fechada 20 s só para você".
- [ ] **Step 3: Commit** (`avenida: robberies and minimal HUD (first playable)`)

---

### Task 11: Combate, fôlego e armas

**Files:** Create `Game/Combat.luau`; Copy and adapt `Shared/WeaponBuilder.luau` (Zona Zero)

**Interfaces:**
- Consumes: `CombatRules`, `Formulas.WeaponDamage`, `Carry`, `Plots`, `Remotes.Attack`.
- Produces:
  - `Combat.DamagePlayer(victim: Player, amount: number, attacker: Player?)` · `Combat.DamageGuard(model, amount, attacker)` (chamado pelo `Guards`) · `Combat.Knock(player)`
  - Fôlego nos atributos do personagem; volta 10/s depois de 4 s sem dano; nocaute de 3 s (`Knocked`, `Anchored` na raiz, `Effect("Dizzy")`, `Carry.Drop(player, "knocked")`, `Event("Knocked")`); 2 s de proteção ao levantar.
  - `Attack(weaponId, aimPoint?)`: `RateLimit.Allow(player, "Attack", 8)`, confere se tem a arma (`Soco` sempre), o intervalo da arma e se não está carregando malote. Corpo a corpo usa `CombatRules.InCone` com alcance da arma e raycast de linha de visão. Distância faz raycast a partir da cabeça. Alvos: jogadores, seguranças (`IsGuard`) e portões (`GateOf`).
  - Especiais: Chinelo volta para a mão (projétil só visual, dano no raycast); Taco de Madeira empurra 10 studs (`AssemblyLinearVelocity` na raiz do alvo); Pé de Cabra dá 3x em portão; Taco de Alumínio acerta todos num raio de 7; Pistola tem 8 tiros e 1,5 s de recarga.
  - `WeaponBuilder.Weapon(id): (Model, BasePart, Attachment)` para os 7 IDs. Troca por `Models3D/<id>` se existir. As ferramentas ficam na `Backpack` de quem comprou; clicar sem ferramenta manda `Attack("Soco")`.
  - Animações: `Config.Animations[nome]` (pegar o caixa, carregar o malote, um golpe por tipo de arma, tonto). Sem ID, usa a animação padrão do Roblox mais um balanço da arma por tween.
- Tela (em `ClientMain`): clique/toque manda `Attack`; no celular, botão ATACAR grande.

- [ ] **Step 1:** selene e build passam.
- [ ] **Step 2:** lista de Studio (item 5).
- [ ] **Step 3: Commit** (`avenida: stamina, knockout and weapons 1-7`)

---

### Task 12: Seguranças, câmeras e lasers (`Guards`)

**Files:** Create `Game/Guards.luau`

**Interfaces:**
- Consumes: `Shops.AlarmOn(shopId)`, `Combat.DamagePlayer`, `Config.Guards`, os postos da Tarefa 6. Ponto de partida: `buildBody`, `canSee` e `computePath` do `Bots` do Zona Zero.
- Produces: `Guards.OnHit(model, attacker)` (passa a perseguir quem bateu). Por posto, um segurança com a vida, o dano, o intervalo e a velocidade da 7.3, o atributo `IsGuard` e `Chasing`. Patrulha em volta do posto. Com alarme ou depois de apanhar, persegue o jogador mais perto num raio de 40, sem passar de 60 do posto. Nocauteado fica 20 s fora e volta cheio. O pasteleiro só dá `Notify("PEGA_LADRAO")` aos jogadores perto e `Effect("Shout")`.
- Câmeras: com alarme, um jogador no cone de uma câmera por 2 s traz 1 segurança extra pela `BackDoor` (no máximo 2). Os extras somem quando o alarme acaba.
- Lasers: ligam e desligam a cada 2 s. Pisar num ligado tira 15 de fôlego e liga o alarme.

- [ ] **Step 1:** selene e build passam. · [ ] **Step 2:** lista de Studio (item 7). · [ ] **Step 3: Commit** (`avenida: guards, cameras and lasers`)

---

### Task 13: Invasão (`Invasion`)

**Files:** Create `Game/Invasion.luau`

**Interfaces:**
- Consumes: `InvasionRules`, `Plots`, `Carry.Give`, `Economy`, `Combat` (portão como alvo), `Data.PlayTime`.
- Produces:
  - `Invasion.VaultLocked(owner: Player): boolean` (usado pelo `Economy.Collect`)
  - `Invasion.ShieldLeft(player): number` (10 min de jogo somados; aviso `SHIELD_ENDING` a 1 min do fim)
  - Portão: vida da 5.2; abre 30 s quando zera; volta 5%/s depois de 10 s sem golpe; alarme ao dono no primeiro golpe (no máximo um a cada 20 s). A Cerca de Madeira (nível 1) tem 3 studs e dá para pular.
  - Porta: prompt de 1 s para quem não é dono. Escolhe com `PickDecoder`, gasta o decodificador e roda `Start`. Um laço de 0,25 s chama `Tick` e `Cancel` (quem passou de 10 studs ou foi nocauteado). Abre a porta (25 s) com `Effect("Pistons")`. O alarme vai ao dono no primeiro decodificador (`Remotes.Alarm`).
  - Cofre: prompt de 3 s para invasor com a porta aberta → `TrySteal` → `Carry.Give({Kind = "invasion", VictimId})`.
  - Saída do dono: no `PlayerRemoving`, antes do save final, `OwnerLeft` paga os invasores no terreno com `Event("OwnerFled")`.

- [ ] **Step 1:** selene e build passam. · [ ] **Step 2:** lista de Studio (itens 8 e 9). · [ ] **Step 3: Commit** (`avenida: gates, doors, decoders and vault theft`)

---

### Task 14: Painel da Base e Ferro-Velho

**Files:** Create `StarterPlayerScripts/BasePanel.luau`, `StarterPlayerScripts/JunkShop.luau`

**Interfaces:**
- `BasePanel.Open(snapshot)`: só abre dentro do próprio terreno. Tem 5 linhas (Casa, Cercado, Farm, Velocidade, Fôlego), cada uma com nível, o que o próximo nível dá, o preço e um botão verde (tem dinheiro), cinza (falta dinheiro) ou "MÁX". Mostra cofre/tamanho, renda e segurança. Layout do Figma, Tela 3.
- `JunkShop.Open(snapshot)`: abre pelo prompt do balcão. Abas Armas, Pistões e Decodificadores com `UIPageLayout`; cards da Tela 4 do Figma (comprar, subir estrela, "$25K + Planta" travado). Listas com `AutomaticCanvasSize = Y`.
- Os dois usam `UIAspectRatioConstraint`, chamam `Buy:InvokeServer(kind, id)` e mostram o `reasonKey` no aviso se falhar.

- [ ] **Step 1:** selene passa. · [ ] **Step 2:** lista de Studio (item 10, celular). · [ ] **Step 3: Commit** (`avenida: base panel and junk shop UI`)

---

### Task 15: Mundo na tela: placas, contornos, luz por zona e efeitos

**Files:** Create `WorldSigns.luau`, `Highlights.luau`, `ZoneLight.luau`, `FX.luau`, `Alarm.luau`

**Interfaces:**
- `WorldSigns`: BillboardGui local por terreno (nome do dono com `MaxDistance` 300; cofre, segurança e proteção com 90), por zona (nome, perigo em estrelas, arma recomendada, `MaxDistance` 90) e por caixa (tempo para reabrir, só para você, pelo `Cooldowns`).
- `Highlights`: contorno preto nos personagens; dourado em quem tem `Carrying > 0`; vermelho em segurança com `Chasing`. No máximo 24 ao mesmo tempo (os 7 jogadores e os seguranças mais perto).
- `ZoneLight`: ao entrar numa `Zone`, transição de 1,5 s para a luz daquela zona (`Config.Zones[i].Light`), no esquema do `applyWorldSky` do Steal a Critter.
- `FX.Play(name: string, at: Vector3 | Instance, extra?)`: se existir `ReplicatedStorage/VFX/<name>`, clona, chama `:Emit(emitter:GetAttribute("EmitCount") or 20)` e apaga depois. Senão usa a versão em código. Nomes do GDD 13.4: `Hit_<Kind>`, `Tracer`, `Dizzy`, `CashRain`, `Siren`, `Decoder`, `Pistons`, `BagGlow`, `Laser`, mais `Shout` (só em código). Cada um toca também `Config.Sounds[name]` se tiver ID (sem ID, fica mudo) e uma tremida pequena com `Juice.Shake`.
- Gráficos baixos: o botão Ajustes do HUD abre um painel pequeno com "Gráficos baixos" (liga e desliga, só na tela, como nos SETTINGS do Steal a Critter). Ligado, o `FX` não cria partículas nem luzes.
- `Alarm`: faixa vermelha no topo com `INVADING` e uma seta no mundo (Beam) até a base. Tremida pequena e "soco" de FOV, sem tirar o controle.

- [ ] **Step 1:** selene passa. · [ ] **Step 2:** lista de Studio (item 3). · [ ] **Step 3: Commit** (`avenida: world signs, highlights, zone light and FX`)

---

### Task 16: Tela de título, cutscenes e tutorial

**Files:** Create `Cutscenes.luau`, `TutorialUI.luau`, `Game/Tutorial.luau`

**Interfaces:**
- `Cutscenes.Title(onPlay: () -> ())`: câmera `Scriptable` voando pela avenida, logo, botão JOGAR, faixas pretas e PULAR. O voo longo (8 a 10 s, praça → zona 5 → base) só na primeira vez (`Tutorial == 0`); depois o voo curto.
- `Cutscenes.Orbit(plot, seconds)` (primeira entrega, 2 s) · `Cutscenes.Show(shopId, seconds)` (estabelecimento novo, 2 s, só se o jogador estiver na praça). Nenhuma roda com o jogador nocauteado, carregando malote ou com alarme.
- `Tutorial` (servidor): `Tutorial.Step(player): number` e `Tutorial.Advance(player, fromStep)`. Avança sozinho com os eventos: chegou na zona 1 → caixa começado → `FirstDelivery` → comprou Farm → comprou Chinelo. Fica salvo em `Data.Tutorial`.
- `TutorialUI`: pílula com "n/5" e o texto (`TUT_1..5`, no máximo 4 palavras), mais um Beam do jogador até o alvo. O passo 5 mostra "$320 / $500".

- [ ] **Step 1:** selene passa. · [ ] **Step 2:** lista de Studio (item 2). · [ ] **Step 3: Commit** (`avenida: title flyover, cutscenes and tutorial`)

---

### Task 17: Analytics

**Files:** Create `Game/Analytics.luau`

**Interfaces:**
- Produces: `Analytics.Log(player, eventName: string, value: number?, fields: {[string]: string}?)`, envolvendo `AnalyticsService:LogCustomEvent` em `pcall`. É chamado em: primeiro assalto (segundos desde a entrada), primeira invasão tentada (minutos), malote de invasão entregue ou perdido, fim de sessão (minutos), assalto por loja (`ShopId`).

- [ ] **Step 1:** selene passa. · [ ] **Step 2: Commit** (`avenida: analytics events for the first test goals`)

---

### Task 18: LEIA-ME e lista de teste no Studio

**Files:** Create `avenida/LEIA-ME.md`

- [ ] **Step 1:** escrever o LEIA-ME no formato do Zona Zero: como abrir, publicar, configurar o Creator Hub (servidor de 7, API Services, maturidade Leve), onde ficam `Models3D`, `VFX` e os IDs de animação, e como ajustar o `Config`.
- [ ] **Step 2:** incluir a lista de teste no Studio (Test > Start com 2 ou 3 jogadores):
  1. Cada jogador nasce no próprio terreno; o portão não deixa os outros entrarem, e quem está dentro sai.
  2. Tela de título aparece; JOGAR solta o personagem; o tutorial começa no passo 1.
  3. A luz muda ao passar de zona; as placas só aparecem de perto; o nome do dono aparece de longe.
  4. Assalto completo na Pastelaria; sair do jogo segurando o caixa libera o caixa para o outro.
  5. Soco e Chinelo acertam; na praça só quem carrega malote leva dano; o nocaute dura 3 s e solta o malote.
  6. Malote no chão some em 20 s; o dono de um malote de invasão que pega ele de volta devolve o dinheiro ao cofre; sair com malote deixa o malote no chão.
  7. Seguranças do Posto perseguem e voltam ao posto; câmera dos Eletrônicos chama reforço; laser da Joalheria tira fôlego.
  8. Invasão com 2 decodificadores Comuns numa casa com segurança 2; o dono não recolhe o cofre durante o alarme; o segundo invasor pega 40% do que sobrou.
  9. O dono sai durante a invasão: os invasores recebem "O dono fugiu!" e o dinheiro.
  10. Emulador de celular deitado (844 × 390): HUD, painéis e botões cabem e respondem ao toque.
- [ ] **Step 3:** rodar tudo: `lune run avenida/tests/run && python3 -m pytest avenida/tests -q && selene avenida/src && python3 avenida/builder/build.py`. Esperado: tudo verde e o `.rbxlx` escrito.
- [ ] **Step 4: Commit e push** (`avenida: readme and Studio test checklist`)

---

### Task 19: Arte no Roblox (Open Cloud) e modelos do Blender

**Depende de:** o dono dizer se a chave é da conta dele (número do usuário) ou do grupo `869887016`.

**Files:** Create `tools/roblox_assets.py`, `avenida/tests/test_roblox_assets.py`, `avenida/art/blender/*.py`; Modify `Shared/AssetIds.luau` (gerado)

**Interfaces:**
- `roblox_assets.py upload <pasta> --creator user:<id> | group:<id> --kind image|model --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau`. Envia cada arquivo para `POST https://apis.roblox.com/assets/v1/assets` (multipart `request` + `fileContent`; a chave entra pelo proxy, então o script manda `x-api-key: proxy-injected`). Acompanha `GET /assets/v1/operations/{id}` até ficar pronto e grava `{ [nomeDoArquivo] = "rbxassetid://<id>" }`. Pula o que já tem ID no arquivo de saída, para poder rodar de novo.
- Teste (pytest, sem rede): monta o pedido multipart certo e escreve o `AssetIds.luau` em ordem alfabética a partir de respostas falsas.
- Primeiro envio de verdade: um ícone só, para confirmar o tipo `Image` ou `Decal` aceito pela API. Depois os 21.
- Blender: `pip install bpy` (5.x). Um script por arma 1 a 7 (até 1.500 triângulos), depois malote, decodificadores, pistões, cofre e caixa registradora (até 3.000). Fachadas e casas só se sobrar tempo (até 8.000). Exporta FBX, renderiza a prévia em PNG para conferir e envia como `Model`. O `WeaponBuilder` e o `Plots` carregam por ID com `InsertService:LoadAsset` quando `Config.Models[id]` tiver número, e por `Models3D` quando não tiver.

- [ ] **Step 1: Teste que falha** (`python3 -m pytest avenida/tests/test_roblox_assets.py -q`) · [ ] **Step 2: Implementar** · [ ] **Step 3: Ver passar** · [ ] **Step 4:** enviar um ícone e conferir o ID · [ ] **Step 5:** enviar todos e gerar `AssetIds.luau` · [ ] **Step 6:** modelos das armas no Blender · [ ] **Step 7: Commit e push** (`avenida: upload art to Roblox and weapon models`)

---

### Task 20: Mapa mais bonito (seção própria de polimento visual)

**Pedido do dono (16/12):** uma seção só para deixar o mapa mais bonito. Roda logo depois da Task 11, antes da Task 12, porque mexe só no gerador.

**Referências:** `avenida/art/concept/rascunho_0.jpg` (mapa inteiro: praça, avenida e biomas) e `rascunho_1.jpg` (base com casa, cerca e pistões), além do GDD 13.1 e 13.9. O alvo é o visual dessas artes: low poly de desenho animado, cores saturadas, cantos chanfrados, nada de chão chapado.

**Files:**
- Create: `avenida/tools/preview/export.py` (lê o `.rbxlx` gerado e escreve um JSON com as peças visíveis: forma, posição, rotação, tamanho, cor, material, transparência, luzes), `avenida/tools/preview/index.html` + `render.mjs` (three.js; câmeras fixas; tira screenshots com o Playwright que já está instalado), `avenida/tools/preview/package.json` (só `three`), `avenida/tools/preview/README.md`
- Create: `avenida/builder/decor.py` (props reaproveitáveis: poste, banco, árvore, palmeira, cacto, arbusto, canteiro, faixa de pedestre, placa de zona, fachada com toldo), `avenida/builder/skyline.py` (fundo além das paredes da borda)
- Modify: `avenida/builder/world.py`, `avenida/builder/shops.py`, `avenida/builder/build.py`, `avenida/tests/test_builder.py`
- Ignore: `avenida/tools/preview/node_modules/`, `avenida/tools/preview/out/`

**Interfaces:**
- Consumes: tudo que as Tasks 6 e 7 fixaram (nomes, atributos e posições de `Plots`, `Zones`, `Shops`, `Map`, âncoras). Nada disso muda de nome nem de lugar; os testes de sincronia com o `Config` continuam passando.
- Produces: `python3 avenida/tools/preview/export.py <place> <out.json>` e `node avenida/tools/preview/render.mjs <out.json> <pasta>`, que gravam `spawn.png`, `praca.png`, `bases.png`, `base_perto.png`, `zona1.png` … `zona5.png`, `obras.png`, `aereo.png` (1280 × 720). Uma câmera por arquivo, na altura do jogador (5 studs), menos `aereo`. A luz da cena imita o `Config.Lighting` (sol, ambiente, névoa); cada `zonaN` usa a luz daquela zona.

**O que muda no mapa (a critério do construtor, dentro das medidas do GDD 4 e 17):**
1. **Chão sem chapa:** manchas de grama em 2 ou 3 tons, canteiros de flor, caminhos de pedra entre a praça e as bases, calçada com meio-fio dos dois lados da avenida, faixas de pedestre na porta de cada estabelecimento, bueiros e faixas pintadas.
2. **Praça:** piso em anéis, chafariz com água (peça azul translúcida, Glass) e borda de pedra, bancos, canteiros com árvores, postes, arco grande com o nome do jogo legível de quem nasce, e o Ferro-Velho com toldo e pilhas de sucata.
3. **Bases:** cerca viva e árvores atrás da meia-lua. Na frente de cada terreno, fora dos 60 × 70, caixa de correio e canteiro.
4. **Avenida:** um poste a cada 40 studs, com luz quente (`PointLight`); na Cidade Neon o poste é de neon. Na entrada de cada zona, um arco "N · NOME" sobre a pista, que também serve de apoio para a placa da zona.
5. **Biomas, com 2 ou 3 marcos visíveis da pista em cada um:**
   - Bairro: casinhas com chaminé.
   - Praia: faixa de água com ondas, palmeiras, guarda-sóis e torre de salva-vidas.
   - Deserto: mesas de pedra, arco de rocha, cactos e caixa-d'água.
   - Cidade Neon: prédios altos com faixas de janela em Neon, letreiros e outdoor.
   - Bairro Nobre: mansões com colunas, cercas vivas, chafariz e portão dourado.
6. **Fachadas dos 5 estabelecimentos:** cada uma diferente, com toldo, vitrine, letreiro (SurfaceGui com `TextKey`) e o caixa visível da porta.
7. **Horizonte:** fora das paredes da borda, montanhas low poly, prédios distantes e linhas de árvores, para o fundo não ficar vazio. Peças grandes, sem colisão e sem sombra.
8. **Zonas 6 a 8:** gruas e andaimes que aparecem de longe.

**Regras:**
- Decoração com `CanCollide`, `CanQuery` e `CanTouch` desligados, exceto o que precisa bloquear: postes, prédios e árvores grossas colidem. Prop pequeno sem sombra (`CastShadow = false`).
- Até **6.000 peças** no total. O teste confere o número.
- Neon só onde brilha; variação de ±6% e semente fixa, como hoje.
- Sem z-fighting: o `check_overlaps` continua limpo e conferindo no mínimo o número de peças atual (o teste sobe o piso para o novo total, menos 5%).
- Sem modelo da Toolbox, sem marca de verdade.
- Nada pode bloquear um caminho de jogo: da praça a cada base, e pela pista até a barreira. Teste: nenhuma peça que colide fica dentro da faixa da pista (|z| < 18, x de 45 até a barreira), nem nos caminhos das bases.

- [ ] **Step 1: Ferramenta de prévia.** Montar o export e o render, gerar as 11 imagens do mapa atual em `avenida/tools/preview/out/antes/` e conferir que abrem e mostram o mapa. Run: `python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json && node avenida/tools/preview/render.mjs /tmp/m.json avenida/tools/preview/out/antes`
- [ ] **Step 2: Testes que falham.** Limite de 6.000 peças, pista e caminhos sem peças que colidem, arco de entrada nas zonas 1 a 5, poste a cada 40 studs na avenida, horizonte além das paredes. Run: `python3 -m pytest avenida/tests -q` (FAIL)
- [ ] **Step 3: Implementar** os itens 1 a 8 em `decor.py`, `skyline.py`, `world.py` e `shops.py`.
- [ ] **Step 4: Ver passar e gerar** (`python3 -m pytest avenida/tests -q && python3 avenida/builder/build.py`); gerar as imagens em `out/depois/` e comparar lado a lado com `out/antes/` e com os rascunhos. Corrigir o que estiver feio (cor brigando, vazio, peça flutuando) e gerar de novo.
- [ ] **Step 5: Commit** (`avenida: map beauty pass and preview tool`), com uma folha de contato `avenida/art/preview_depois.jpg` (11 imagens reduzidas) no commit, para o dono ver.

---

## Fase 2: polimento (pedido do dono em 16/12)

**Pedido:** "arruma todos os bugs, passa o fino do limpo, deixa o mapa bonito e bem feito, usa tudo que foi pesquisado nos vídeos; é com você." O jogo já tem experiência criada no grupo (universo `10788648688`, lugar `106982818972766`); publicar e testar em servidor do Roblox depende das permissões da chave (universe-places, luau-execution-sessions, universe, assets).

**Regra visual (GDD 13.1, 13.9 e a pesquisa da 13.10):** terreno com textura em vez de chão de peça lisa, luz e pós-efeitos da 13.2, contorno (Highlight), variação de cor ±6%, nada tremendo, brilho só com partícula/Beam/Neon de verdade, estilo low poly colorido das artes `avenida/art/concept/`. Toda mudança visual é julgada nas fotos da ferramenta de prévia (`avenida/tools/preview`), antes e depois.

### Task 21: Terreno do Roblox no lugar do chão de peças

**Files:** Create `avenida/src/ReplicatedStorage/Shared/TerrainPlan.luau` (puro), `avenida/src/ServerScriptService/Game/TerrainBuilder.luau`, `avenida/tests/terrain_spec.luau`; Modify `avenida/builder/world.py` (tirar o chão de peças que vira terreno), `avenida/builder/build.py`, `avenida/tests/test_builder.py`, `avenida/tools/preview/*` (desenhar o terreno a partir do mesmo plano)

**Interfaces:**
- `TerrainPlan.Build(Config): { {Kind = "Fill", CFrame/Center = {x,y,z}, Size = {x,y,z}, Material = string} }` — lista determinística de blocos: grama geral (Grass), praça (Pavement ou Slate claro), terrenos das bases (Grass), cada zona com o chão do bioma (1 Grass, 2 Sand + faixa de Water com ondas, 3 Sandstone/Ground laranja, 4 Asphalt escuro, 5 Grass aparada, 6 Concrete, 7 Snow + Rock, 8 Basalt + CrackedLava), mais morros suaves fora da área de jogo.
- `TerrainBuilder.Init()`: na partida do servidor aplica o plano com `Terrain:FillBlock`, define `Terrain:SetMaterialColor` pelas paletas do `Config.Zones`, `Terrain.Decoration = true` (grama animada), cor e ondas da água (`WaterColor`, `WaterWaveSize`, `WaterWaveSpeed`, `WaterReflectance`, `WaterTransparency` no Config). Roda antes de qualquer jogador nascer (é o primeiro do `SYSTEMS` depois do Analytics) e em `pcall`.
- A avenida, calçadas, faixas e o piso da praça perto da fonte continuam peças (precisam ser lisos e retos).

- [ ] Teste (Lune): o plano cobre toda a área jogável sem buracos (amostra uma grade de pontos de 8 em 8 studs dentro das bordas e confere que cada ponto cai em um bloco), a pista não fica coberta por terreno acima do asfalto, a praia tem água, nenhuma base fica dentro de água.
- [ ] Teste (pytest): o mapa não tem mais `BaseGround`, `WestFloor` nem os pisos de zona que viraram terreno; continua sem z-fighting; contagem de peças cai.
- [ ] Prévia: a ferramenta desenha o terreno do plano (cor do material, textura simples) e gera fotos antes/depois.
- [ ] Commit.

### Task 22: Bases bonitas (casas, cercas, farm, cofre, porta)

**Files:** Modify `avenida/src/ServerScriptService/Game/PlotBuilder.luau`, `Config.PlotLook`; Create `avenida/tools/preview/plots.luau` (roda o `PlotBuilder` no Lune com `@lune/roblox` e exporta as peças dos 7 terrenos em níveis diferentes para a prévia)

- Referência: `avenida/art/concept/rascunho_1.jpg`. Casa de nível 1 a 4 com telhado de duas águas (cunhas), beiral, janelas com moldura e vidro, porta com batente, chaminé, varanda; Sobrado com segundo andar de verdade e sacada. Materiais: madeira (`WoodPlanks`), tijolo (`Brick`), telha (`Slate`/`Wood`), concreto. Cercas: estacas com ripas (1), alambrado com postes e tela (`DiamondPlate` translúcido ou `ForceField` não; usar peças finas) (2), muro de tijolo com capa (3). Farm como "máquina de grana" com luz verde Neon e notas. Cofre redondo de desenho. Pistões grossos e brilhantes ao lado da porta (como no rascunho).
- Mantém todos os nomes e atributos (`Built`, `Door`, `Piston1..N`, `Vault`, `Gate` com `GatePlot`, grupos de colisão, âncoras) — o resto do jogo depende deles.
- Até 400 peças por base no nível 4.
- [ ] Ferramenta de prévia com as bases montadas (nível 1 a 4 lado a lado + vista do terreno 4 de perto), fotos antes/depois.
- [ ] Testes que já existem continuam verdes; selene; um teste Lune que roda o `PlotBuilder` no Lune e confere: peças dentro do terreno de 60 × 70, nenhuma peça visível sobreposta com face coplanar, nomes obrigatórios presentes em cada nível.
- [ ] Commit.

### Task 23: Seguranças e jogadores com cara de Roblox

**Files:** Modify `avenida/src/ServerScriptService/Game/Guards.luau`, `Config.Guards`/`Config.GuardLook`

- Seguranças passam a ser personagens R15 de verdade, criados com `Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)`, cores do corpo e roupas por tipo via `HumanoidDescription` (cores) mais peças soldadas de chapéu/boné/colete (o pasteleiro de chapéu de cozinheiro branco, salva-vidas vermelho e amarelo), e animação de andar/parado/correr tocando as animações padrão R15 do Roblox pelo `Animator` (IDs públicos no Config). Mesmos atributos e regras da Task 12.
- [ ] selene + testes verdes; item do LEIA-ME atualizado.
- [ ] Commit.

### Task 24: Caça aos bugs

**Files:** vários (os que os achados apontarem); Create `avenida/tools/smoke/` (script de teste em servidor do Roblox pela Open Cloud Luau Execution, quando a permissão existir)

- Corrigir os itens de `avenida/docs/decisoes-e-pendencias.md` que são bug de verdade (não estilo): por exemplo dois `UIScale` no mesmo botão (Skip, JOGAR, ATACAR), laços do `Plots` sem `pcall`, corrida do `BagGlow`, estrelinhas do segurança durando 3 s em vez de 20, `CameraSpot`/`Laser` presos ligados sem tempo limite, alavanca de tempo do "primeiro assalto", `castSolid` 6ª peça, `spendAmmo` antes de validar, tiro da pistola sem contador na tela, e o que mais a lista tiver que afete o jogador.
- Quando a chave tiver `luau-execution-sessions`: publicar como versão salva e rodar um script de fumaça num servidor do Roblox que confere que todos os sistemas ligaram (sem erro no Output), que o mapa tem os nomes que o código procura e que as funções puras rodam lá também. Guardar o log.
- [ ] Commit por grupo de correções.

### Task 25: Segunda passada de beleza no mapa

**Files:** `avenida/builder/*.py`, `avenida/src/ReplicatedStorage/Shared/Config.luau` (luz por zona), `avenida/tools/preview/*`

- Com o terreno (Task 21) e as bases (Task 22) prontos, olhar as 11 fotos e as fotos novas das bases e corrigir o que estiver feio: vazios, cores brigando, repetição, escala errada, peças flutuando, fachadas pobres. Mais vida perto da pista (pessoas paradas não, só objetos: bancas, carros parados, placas, lixeiras, hidrantes), árvores com copa em vários volumes, sombra e luz por zona ajustadas (13.2), mais neon na Cidade Neon, mais dourado no Bairro Nobre.
- Até 7.000 peças no total.
- [ ] Fotos antes/depois em `avenida/art/preview_*.jpg`, testes verdes, commit.
