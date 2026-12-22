# Museu do Sol Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** um golpe novo no Deserto: segurar E no pedestal, acertar quatro símbolos em até 16 s, levar a máscara do sol para a base e receber $1.100.

**Architecture:** o servidor (`Game/Museum`) sorteia um símbolo por vez, conta o tempo e a distância e paga pelo mesmo caminho das lojas (`Carry.Give` com `Kind = "shop"`). As contas ficam num módulo puro (`Shared/MuseumRules`). O prédio é uma pasta nova, `Workspace.BigHeists`, fora de `Workspace.Shops`, para nenhum sistema de loja (estoque, porta, seguranças, vitrines) mexer nele. A tela só desenha e manda a resposta.

**Tech Stack:** Luau (Roblox), Python (gerador do mapa), Blender (`bpy`), Lune e pytest.

**Spec:** desenho aprovado pelo dono em 22/12 (o texto está abaixo, em Global Constraints).

## Global Constraints

- Lugar: Deserto, X 560, lado norte, em frente ao Posto. Prêmio $1.100.
- Segurar no pedestal → acertar quatro símbolos em até 16 s (disco, pirâmide, bloco, estrela, que se distinguem sem cor) → pegar o malote → levar para a base.
- Errar ou se afastar encerra e toca o alarme. Acertar não toca: o golpe limpo é o prêmio de quem joga bem.
- O servidor sorteia os símbolos, conta o tempo, confere a distância e paga uma vez só. O cliente não decide prêmio, tempo nem pagamento.
- Saves antigos continuam iguais: nenhum campo muda de sentido; `Stats.ShopsRobbed` só ganha a chave `MuseuSol`.
- Cena em quadrinhos: três quadros e uma fala, até 3,5 s, com "Pular", só na primeira vez; depois, só o "ASSALTO!" de hoje. Nunca com polícia atrás, alarme de invasão ou nocaute.
- O id é `MuseuSol`: `Config.Shops.Museu` já existe (zona 7, desligado) e é outro museu.
- Tetos: 10.000 peças; 600.000 triângulos por vista; 1.200.000 dentro dos muros; 400.000 de malha guardada.
- Texto novo em `Strings.luau` existe em pt e en. `Config.luau` e `Strings.luau` só ganham blocos novos (o Codex mexe nos mesmos arquivos). Não mexer em UIKit, PanelKit, JunkShop, SettingsPanel e Juice.
- Nenhum crédito, nenhuma biblioteca nova, nenhum ID inventado.

## Review Focus

- Dois toques seguidos no botão certo: o segundo chega com o passo antigo e não pode contar como erro.
- Resposta de quem não está no desafio, número fora de 1 a 4, texto ou tabela no remote: ignorada, sem erro e sem alarme.
- Sair do jogo, ser nocauteado ou renascer no meio: o pedestal fica livre para o próximo.
- Acertar os quatro já com malote na mão (pegou outro no meio): não paga, não gasta a espera e avisa.
- Tela pequena e controle: os quatro botões cabem num celular de 640 x 360 e respondem no controle; o jogador nunca fica com a mochila escondida depois do desafio.

---

### Task 1: os dois modelos

**Files:** Create `avenida/art/blender/Museu.py`; Modify `avenida/art/blender/build_all.py`, `out/models.json`, `Config.luau` (Config.Models); Test `avenida/tests/test_museu.py`.

**Interfaces:** Produces modelos `MuseuPredio` (Pivot no chão da calçada, +Z para a rua, letras `Letra_…`) e `MuseuReliquia` (Pivot no centro, todas as peças `Sol_…` para girar juntas).

- [x] Teste `test_museum_models`: os dois em `models.json` com `script == "Museu.py"`, `pivot`, triângulos ≤ 20.000 e ≤ 4.000, `Letra` presente e não Neon, toda peça da relíquia começa com `Sol_`, IDs > 0 em `Config.Models`.
- [x] Rodar (falha), ajustar os rótulos, exportar, enviar a versão nova da relíquia com a mesma ID, rodar (passa), commit.

### Task 2: o prédio no mapa

**Files:** Create `avenida/builder/museum.py`; Modify `builder/world.py` (build_world); Test `avenida/tests/test_museu.py`.

**Interfaces:** Produces `Workspace.BigHeists.MuseuSol` (Model, atributos `ShopId = "MuseuSol"`, `Zone = 3`) com `Register` (o pedestal, onde fica o prompt), `Alarm` (com `Light` apagada), `FrontDoor/Center` (para onde a polícia corre), `Shell` (âncora do prédio, `NightGlow = "Letra"`) e `Relic` (âncora da relíquia, `Spin = "Sol:<rpm>"`).

- [x] Testes: nada do mapa entra na pegada do prédio (âncoras, peças que colidem, postos da polícia, pistas dos pedestres); vão da porta ≥ 8 studs e caminho livre até o pedestal; do lado de fora não se alcança o prompt (distância da parede > `PromptDistance`); piso, paredes e forro fecham o salão; `Workspace.Shops` continua com cinco lojas.
- [x] Rodar (falha), escrever, rodar com `test_swap_triangle_budget` e `test_part_budget` (passa), fotos de dia, de noite e por dentro, commit.

### Task 3: regras e prêmio

**Files:** Create `Shared/MuseumRules.luau`; Modify `Config.luau` (`Config.BigHeists`), `Shared/Drops.luau`, `Shared/Strings.luau`; Test `avenida/tests/museum_spec.luau`.

**Interfaces:** Produces
`MuseumRules.New(rng, keys: number, now: number, seconds: number): Session` (`{ Keys, Step, Stop, Done }`; nunca o mesmo símbolo duas vezes seguidas),
`MuseumRules.Answer(s, step: any, key: any, now: number): "next" | "won" | "wrong" | "late" | "stale" | "bad"`,
`MuseumRules.Broken(s, now, distance: number?, leave: number, knocked: boolean): "late" | "away" | "knocked" | nil`,
`Config.BigHeists.MuseuSol = { Zone, Money = 1100, Hold = 1, Keys = 4, Seconds = 16, Reopen = 125, Retry = 6, PromptDistance, Leave, AnswerRate, BackModel, Drops }`,
`Drops.Roll("MuseuSol", …)`.

- [x] Testes: sorteio com 400 sementes (4 símbolos de 1 a 4, sem repetir em seguida, todos aparecem); cada resultado de `Answer`, com o toque duplo = "stale" e o texto = "bad"; o limite exato de 16 s; `Broken` na borda da distância; `Money` 1.100 e tempo 16; prêmio melhor que o do Posto em planta e peças; textos em pt e en.
- [x] Rodar (falha), escrever, rodar (passa), commit.

### Task 4: o servidor

**Files:** Create `Game/Museum.luau`; Modify `Game/Shops.luau` (`AddAlarm(id, alarm)`, `ClosedFor(player, id)`, `Close(player, id, seconds)`), `Game/Carry.luau` (modelo nas costas por `m.BackModel`; zona do golpe na estatística), `Game/Police.luau` (o alarme do museu também chama reforço), `Game/Remotes.luau` (`HeistKey`), `Main.server.luau` (SYSTEMS); Test `museum_spec.luau` e `tools/smoke/museum_check.py` (no servidor de verdade).

**Interfaces:** Consumes Task 3. Produces remotes: servidor → jogador `Event("MuseumStep", { step, total, key, left })` e `Event("MuseumEnd", { reason })` (`"won"`, `"wrong"`, `"late"`, `"away"`, `"knocked"`, `"carrying"`); jogador → servidor `HeistKey(step, key)`.

- [x] Conferência no servidor de verdade, com jogador falso: prompt certo; golpe inteiro paga $1.100 uma vez (a quinta resposta não faz nada); errar, demorar e se afastar tocam o alarme e não dão malote; toque duplo não derruba; lixo no remote não derruba; quem não está no desafio não interfere; nocaute e saída liberam o pedestal; espera de 125 s ao vencer e 6 s ao falhar; a polícia enxerga o alarme.
- [x] Rodar (falha), escrever, rodar (passa), commit.

### Task 5: a tela

**Files:** Create `StarterPlayerScripts/MuseumGame.luau`, `StarterPlayerScripts/Comic.luau`; Modify `ClientMain.client.luau` (carregar os dois e escolher a cena no `Robbed`); Test `museum_spec.luau`, `tools/smoke/museum_check.py`.

**Interfaces:** Consumes Task 4. Produces `MuseumGame.Start()`, `MuseumGame.Build(parent, onKey) -> view` e `Comic.Play(shopId, onEnd): boolean`, `Comic.Build(parent, models) -> view`.

- [x] Painel: o símbolo pedido grande, quatro botões com símbolo e tecla (1 a 4; X, Y, B, A no controle), barra do tempo e quatro marcas. A mochila some durante o desafio e volta sempre. A relíquia some só para quem a levou e volta quando o museu reabre.
- [x] Quadrinhos: museu, máscara e fuga, montados com os modelos 3D do jogo (sem imagem enviada). Com "menos movimento" ligado, os quadros aparecem parados.
- [x] Conferir a montagem no servidor de verdade (os botões existem, cabem em 640 x 360, texto nos dois idiomas), desenhar uma imagem da tela a partir dela, commit.

### Task 6: fechamento

- [ ] Suíte inteira (lune, pytest em grupos, selene), conferências ao vivo de antes e a do museu.
- [ ] Revisão da branch por um agente novo; corrigir o que for real.
- [ ] LEIA-ME, notas da versão e fotos para o dono.
- [ ] Com tudo passando: publicar a versão 13 (o dono autorizou em 22/12: "pode publicar depois quando tiver tudo pronto"). Com qualquer falha: não publicar e contar.
