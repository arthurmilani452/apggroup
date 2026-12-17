# Avenida do Assalto, fase 3, parte A: mapa em 3D de verdade — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aumentar as lojas 1,5 vez, trocar os objetos quadrados (inclusive montanhas, casas, prédios, casas das bases e fachadas) do mapa por modelos arredondados do Blender (vulcão, árvores, carros, objetos de rua,
placas, interior das lojas), pôr o chão em xadrez, cortar e consertar as árvores e colocar pedestres nas calçadas, mandando
fotos ao dono a cada passo.

**Architecture:**
- O gerador em Python continua montando a versão em blocos. Cada objeto trocável vira uma **âncora**: um Model com o atributo
  `Model3D`, uma peça fantasma `Anchor` (o ponto e o giro no chão) e, se colide, uma `Hitbox` lisa e invisível.
- Os modelos do Blender sobem ao grupo pela Open Cloud e entram em `ReplicatedStorage/Models3D` pelo `Models`, que já existe.
- Um sistema novo do servidor, o `Swaps`, troca cada âncora pelo clone do modelo. O xadrez é uma camada visual por cima do
  Terreno. Os pedestres vivem só na tela de cada jogador.

**Tech Stack:** Luau (Roblox), Python 3 (gerador e `tools/rbxlx.py`), Blender 5.x como módulo Python (`bpy`), Pillow,
three.js + Playwright (prévia), Lune (testes puros), pytest, selene, Open Cloud (Assets e Luau Execution).

**Spec:** `docs/superpowers/specs/2026-12-16-avenida-fase3-design.md` (parte A; as partes B e C ganham planos próprios).
As fachadas das lojas e as casas das bases (prioridade 4 da spec, "se der tempo") ficam para um plano seguinte.

## Global Constraints

- **Sem modelo, nada quebra:** a versão em blocos aparece e a colisão é a mesma, porque só a `Hitbox` colide.
- **Peça de modelo nunca colide nem entra em consulta** (`CanCollide`, `CanTouch` e `CanQuery` desligados). Quem colide é
  só a `Hitbox`: bloco ou cilindro em pé, liso, invisível, com `CanQuery` ligado (para a linha de visão).
- **Limite de triângulos por modelo:** rua e placa 1.500; árvore 800; carro 2.500; interior de loja 6.000; vulcão 20.000.
- **Estilo:**
  - cor chapada por peça, sem textura, canto chanfrado, formas arredondadas, cor saturada;
  - cada cor vira uma MeshPart chamada `<Rótulo>_<RRGGBB>` ou `<Rótulo>_<RRGGBB>_<Material>` (o `Models` pinta pelo nome).
- **Desenho do modelo de mapa:** em studs, no **mesmo sistema local da versão em blocos** (o frame da `Anchor`: chão em
  y = 0), com uma peça chamada exatamente `Pivot` na origem.
- **Envio:**
  - ao grupo 869887016 pelo `tools/roblox_assets.py`;
  - IDs dos modelos em `Config.Models` e das imagens no `Shared/AssetIds.luau`;
  - a chave nunca aparece em comando, log ou arquivo (o proxy de rede põe o cabeçalho).
- **Não mudam:** a água, a luz por zona e as regras de assalto, malote, invasão e combate.
- **Peças do mapa gerado:** no máximo 10.000 (o `test_part_budget` passa a valer isso).
- **Testes que têm de passar ao fim de cada tarefa:**
  - `~/.local/bin/lune run avenida/tests/run`
  - `python3 -m pytest -q avenida`
  - `selene avenida/src`, rodado da raiz do repositório
  - `python3 avenida/builder/build.py`
- **Commits:** na branch `claude/awesome-tesla-ey147e`, terminando com:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Pqt9fzfRJgc5dxSdMgNt2X
  ```
- **Fotos para o dono:** toda tarefa com resultado visível termina com imagens em `avenida/art/fase3/` (JPG, nome dito na
  tarefa). Quem coordena manda essas imagens ao dono.

## Review Focus

1. Modelo que chega **depois** do `Swaps.Init` (LoadAsset lento) tem de trocar quando chegar, e não ficar em blocos para
   sempre. Teste: Task 1, `swaps_check` "chega atrasado".
2. Camada do xadrez **coplanar** com o topo de um piso de peça (praça, bases, pista, lojas) cintila. Teste: Task 5,
   `test_checker_layer_not_coplanar`.
3. Modelo **maior que a sua Hitbox** no chão (carro, banco, ponto de ônibus, banca, lixeira, hidrante) deixa o jogador
   atravessar o que vê. Teste: Task 8, `test_street_models_fit_hitbox`.
4. **Celular:** a soma de triângulos de todas as trocas do mapa explode. Teste: Task 8 e Task 9,
   `test_swap_triangle_budget` (≤ 350.000).
5. **Pedestre** andando na pista, dentro de loja ou na água. Teste: Task 34, `walkplan_spec` "pista do pedestre só na
   calçada".

---

### Task 1: Troca por modelo (âncora, Hitbox e o sistema `Swaps`)

**Files:**
- Create: `avenida/builder/swap.py`
- Modify: `avenida/builder/common.py` (registro `ANCHORS`, zerado no `reset()`)
- Create: `avenida/src/ServerScriptService/Game/Swaps.luau`
- Modify: `avenida/src/ServerScriptService/Main.server.luau` (`"Swaps"` logo depois de `"Models"` na `SYSTEMS`)
- Create: `avenida/tools/smoke/swaps_check.py`
- Test: `avenida/tests/test_builder.py`, `avenida/tests/test_swap.py` (novo)

**Interfaces:**
- Produces (Python, `swap.py`):
  - `anchor(model: Inst, name: str, x: float, y0: float, z: float, ry: float = 0.0, scale: float = 1.0) -> Inst`
    - põe `model.attributes["Model3D"] = name` e, se `scale != 1`, `model.attributes["Model3DScale"] = scale`;
    - adiciona a peça fantasma `Anchor` (0,2 × 0,2 × 0,2) em `(x, y0, z)` com giro `ry` graus em Y, sem colisão, toque nem
      consulta;
    - registra `(name, (x, y0, z), ry, scale)` em `common.ANCHORS` e devolve a `Anchor`.
  - `hitbox(parent: Inst, cx, cy, cz, sx, sy, sz, ry: float = 0.0, round_: bool = False) -> Inst`
    - peça `Hitbox` invisível que colide, `CanTouch=False`, `CanQuery=True`;
    - `round_=True` faz um cilindro em pé (diâmetro `sx`, altura `sy`), como o `cyl()`.
- Produces (Luau, `Swaps.luau`):
  - `Swaps.Init()`
    - troca toda âncora (Model com atributo `Model3D` em `Workspace`) cujo modelo já está em `ReplicatedStorage/Models3D`;
    - as outras trocam quando o modelo chegar (`Models3D.ChildAdded`);
    - não bloqueia (sem `wait` no Init).
  - `Swaps.Apply(anchor: Model, template: Instance): Model?`
    - clona e apaga scripts do clone;
    - origem: a peça `Pivot` do clone (que é apagada depois). Sem `Pivot`, o centro de baixo da caixa;
    - `ScaleTo(Model3DScale ou 1)` e `PivotTo(anchor.Anchor.CFrame)`;
    - todas as peças do clone ancoradas, sem colisão, toque nem consulta;
    - clone com o nome `Model3D` dentro da âncora;
    - toda BasePart da âncora que não se chama `Hitbox` nem `Anchor` fica com `Transparency = 1` e `CastShadow = false`
      (`SurfaceGui` continua aparecendo);
    - marca o atributo `Swapped = true`;
    - devolve o clone, ou `nil` se a âncora não tem `Anchor`.

- [ ] **Step 1: Testes do gerador** em `avenida/tests/test_swap.py`:
  - `test_anchor_sets_attributes_and_ghost`: `anchor(m, "Banco", 10, 0.05, -30, ry=90, scale=1.5)` dá
    `m.attributes == {"Model3D": "Banco", "Model3DScale": 1.5}` e um filho `Anchor` com `Transparency 1`,
    `CanCollide False`, `CanQuery False` e `CanTouch False`. `common.ANCHORS[-1] == ("Banco", (10, 0.05, -30), 90, 1.5)`.
  - `test_hitbox_is_invisible_solid_and_queryable`: `Transparency 1`, sem `CanCollide=False`, com `CanTouch False`; e
    `round_=True` dá `Shape` cilindro.
  - `test_reset_clears_anchors`.
- [ ] **Step 2:** `python3 -m pytest -q avenida/tests/test_swap.py`. Esperado: FALHA (`No module named 'swap'`).
- [ ] **Step 3: Implementar `swap.py` e o `ANCHORS` no `common.py`.** As peças entram no `BOXES` com o motivo `"invisible"`.
- [ ] **Step 4:** `python3 -m pytest -q avenida/tests/test_swap.py`. Esperado: PASSA.
- [ ] **Step 5: Escrever `avenida/tools/smoke/swaps_check.py`** no molde do `models_check.py`: monta Shared e Game do
  repositório na sessão, como o `game_check`, e cria em `Models3D` um modelo `TesteSwap` com `Body_FF0000` (caixa 2 × 2 × 2
  com centro em (0, 1, 0)) e um `Pivot` em (0, 0, 0). Confere:
  - âncora A (`Model3D="TesteSwap"`, `Model3DScale=2`, `Anchor` em (10, 0, 20) girada 90° em Y, peça `Block` visível,
    `Hitbox` que colide):
    - depois do `Swaps.Init()`, `A.Model3D.Body_FF0000` está em (10, 2, 20) com 4 × 4 × 4 e sem colisão nem consulta;
    - `Block.Transparency == 1`;
    - a `Hitbox` continua colidindo;
    - `Swapped == true`.
  - **chega atrasado:** âncora B com `Model3D="TesteTarde"`; o modelo é posto em `Models3D` 0,5 s depois do Init e B troca
    em até 2 s.
  - **sem modelo:** âncora C com `Model3D="NaoExiste"` fica igual (`Block` visível, sem `Swapped`).
  - **sem Pivot:** modelo `SemPivot` (caixa com centro em (0, 3, 0) e altura 2) põe o fundo da caixa no chão da âncora.
  - nenhum erro nem aviso no `LogService`.
- [ ] **Step 6:** `python3 avenida/tools/smoke/swaps_check.py`. Esperado: FALHA (`Swaps` não existe).
- [ ] **Step 7: Implementar `Swaps.luau` e pôr `"Swaps"` na `SYSTEMS` do `Main`** depois de `"Models"`. O `game_check.py`
  lê a lista sozinho.
- [ ] **Step 8:** `python3 avenida/tools/smoke/swaps_check.py` (0 falhas) e `python3 avenida/tools/smoke/game_check.py`
  (38/0 ou mais), mais os testes da seção Global Constraints.
- [ ] **Step 9: Commit:** "avenida: swap anchors and the Swaps system (3D models replace block props, hitbox keeps the collision)".

### Task 2: A prévia desenha os modelos FBX (as fotos do dono)

**Files:**
- Modify: `avenida/tools/preview/export.py` (lista `swaps` no JSON)
- Modify: `avenida/tools/preview/main.js` (carrega FBX, pinta pelo nome, esconde a versão em blocos)
- Modify: `avenida/tools/preview/render.mjs` (serve `avenida/art/blender/out` em `/models/`; opção `--check-models`)
- Modify: `avenida/tools/preview/README.md`
- Test: `avenida/tests/test_preview_swaps.py` (novo)

**Interfaces:**
- Consumes: as âncoras da Task 1 no `.rbxlx` (Model com `Model3D`, `Model3DScale` e o filho `Anchor`).
- Produces:
  - JSON do `export.py` com `swaps: [{ "name", "model", "pos": [x, y, z], "yaw": graus, "scale" }]`, onde `model` é o
    caminho do Model da âncora (o mesmo que as peças levam em `model`, para esconder);
  - `node render.mjs <json> <pasta> --check-models` imprime, para cada FBX usado, a caixa carregada contra a de
    `avenida/art/blender/out/models.json`, e sai com 1 se algum eixo diferir mais de 5%.

- [ ] **Step 1: Teste** `test_export_lists_swaps`: um `.rbxlx` mínimo com uma âncora (feito com `swap.anchor` e
  `rbxlx.write_place` num `tmp_path`) gera `swaps` com `name`, `pos`, `yaw` e `scale` certos.
- [ ] **Step 2:** rodar. Esperado: FALHA (`KeyError: 'swaps'`).
- [ ] **Step 3: Implementar no `export.py`.**
- [ ] **Step 4:** rodar. Esperado: PASSA.
- [ ] **Step 5: Implementar no `main.js`.**
  - `FBXLoader` de `three/addons/loaders/FBXLoader.js`.
  - Cada malha é pintada pelo nome: regex `_([0-9A-Fa-f]{6})(?:_(\w+))?$`; `Neon` vira material emissivo, `Glass`
    translúcido, o resto o material do projeto para aquele nome.
  - A origem é a malha `Pivot` (que não aparece); pôr no `pos` e `yaw` da âncora, com a escala.
  - Esconder as peças da âncora (menos nada: `Hitbox` e `Anchor` já são invisíveis).
  - FBX que não existe: a versão em blocos fica.
- [ ] **Step 6:** `node avenida/tools/preview/render.mjs /tmp/m.json /tmp/chk --check-models` com o `Chinelo.fbx` numa
  âncora de teste. Esperado: caixa igual à do `models.json` (a unidade do FBX acertada no carregamento).
- [ ] **Step 7: Commit:** "avenida: map preview draws the Blender FBX models in place of the block props".

### Task 3: Blender, leva 1 (vulcão e árvores) e envio

**Files:**
- Modify: `avenida/art/blender/lowpoly.py`
  - constantes `TREE_TRIS = 800`, `STREET_TRIS = 1500`, `CAR_TRIS = 2500`, `INTERIOR_TRIS = 6000`, `VOLCANO_TRIS = 20000`;
  - `Model.pivot()`, que põe a peça `Pivot` (cubo de 0,1) na origem;
  - `models.json` ganha `"pivot": true` nesses modelos.
- Create: `avenida/art/blender/Vulcao.py`, `avenida/art/blender/Arvores.py`. `Arvores.py` gera 4 modelos: `ArvoreRedonda`,
  `Pinheiro`, `Coqueiro` e `Cacto`.
- Modify: `avenida/art/blender/build_all.py` (`SCRIPTS`)
- Modify: `avenida/src/ReplicatedStorage/Shared/Config.luau` (`Config.Models` com os 5 IDs, gravados pelo upload)
- Modify: `avenida/tools/smoke/models_check.py` (modelo com `"pivot": true` precisa ter a peça `Pivot` no asset cru)
- Test: `avenida/tests/test_blender_models.py` (novo)

**Interfaces:**
- Produces: modelos `Vulcao`, `ArvoreRedonda`, `Pinheiro`, `Coqueiro` e `Cacto` em `Config.Models`, todos com `Pivot`
  na origem, no chão.

**Tamanhos em escala 1:**
- `ArvoreRedonda`: tronco 5 de altura, copa de uns 8 de largura (a árvore `s = 1` de hoje).
- `Pinheiro`: 11 de altura.
- `Coqueiro`: 14 de altura.
- `Cacto`: 6 de altura.
- `Vulcao`: 620 de diâmetro na base e 330 de altura, com cratera, rios de lava (`_Neon`) e pedras na base.

A Task 4 escala as árvores pelo `s` de cada uma.

- [ ] **Step 1: Teste `test_map_models_stats`**, que lê `out/models.json`:
  - os 5 nomes existem, com `"pivot": true`;
  - triângulos dentro dos limites (`Vulcao` ≤ 20.000, árvores ≤ 800);
  - caixa com o fundo em y ≈ 0 (|min y| ≤ 0,05);
  - centro em x e z perto da origem (≤ 5% do lado);
  - a altura de cada um igual à da lista acima, com 10% de folga.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Escrever os scripts** com as formas do `lowpoly` (`lathe` para o cone do vulcão e os troncos, `sphere`
  achatada e torta para as copas, `prism` e `sweep` para folhas de coqueiro e braços do cacto). Depois rodar
  `python3 avenida/art/blender/build_all.py Vulcao Arvores`.
- [ ] **Step 4:** rodar o teste. Esperado: PASSA.
- [ ] **Step 5: Enviar e gravar os IDs:**
  ```bash
  python3 tools/roblox_assets.py upload avenida/art/blender/out --creator group:869887016 --kind model --out avenida/src/ReplicatedStorage/Shared/Config.luau --only Vulcao,ArvoreRedonda,Pinheiro,Coqueiro,Cacto
  ```
- [ ] **Step 6:** `python3 avenida/tools/smoke/models_check.py`. Esperado: 0 falhas, com os 5 novos e o `Pivot` presente.
- [ ] **Step 7: Foto** `avenida/art/fase3/01_modelos_vulcao_arvores.jpg`: a folha `avenida/art/blender/preview.jpg`
  recortada nos 5.
- [ ] **Step 8: Commit:** "avenida: Blender volcano and trees (round, pine, palm, cactus) uploaded to the group".

### Task 4: Árvores no mapa (máx. 80, longe de onde se corre, só o tronco colide) e o vulcão

**Files:**
- Modify: `avenida/builder/decor.py`
  - `tree()`, `palm()` e `cactus()` viram âncoras:
    - `round` e `block` → `ArvoreRedonda`; `pine` → `Pinheiro`; palmeira → `Coqueiro`; cacto → `Cacto`;
    - `scale = s`;
    - a versão em blocos fica e não colide;
    - `hitbox(..., round_=True)` do tronco: diâmetro `1.3*s`, altura `5*s`;
    - longe do muro (`far=True`) não tem Hitbox.
- Modify: `avenida/builder/world.py` e `avenida/builder/skyline.py` (onde as árvores são postas; o `volcano()` vira uma
  âncora `Vulcao` que embrulha o cone, a borda, a lava, os rios e os 6 morros de pé)
- Modify: `avenida/builder/skyline.py`: uma peça fantasma `VolcanoSmoke` na cratera com dois `ParticleEmitter`
  (`rbxlx.NumberSeq` e `ColorSeq`):
  - **fumaça:** cinza, `Rate` 6, `Lifetime` 8 a 12, `Size` 30→80, `Speed` 10 a 18, para cima;
  - **faíscas:** laranja, `LightEmission` 1, `Rate` 20, `Lifetime` 1,5 a 2,5, `Size` 2→0.
- Test: `avenida/tests/test_builder.py`

- [ ] **Step 1: Testes:**
  - `test_trees_at_most_80_inside_walls`: âncoras `ArvoreRedonda`, `Pinheiro`, `Coqueiro` e `Cacto` com |x| e |z| dentro de
    `TERRAIN.Extent` e dos muros (`Config.Terrain.Edge`): no máximo 80.
  - `test_trees_clear_of_running_paths`: nenhuma âncora de árvore dentro dos muros a menos de 6 studs:
    - da faixa da pista mais calçada (|z| < 24, de x = 45 ao fim da avenida);
    - da praça (raio 45);
    - dos caminhos das bases (a mesma geometria do `test_road_and_base_paths_are_clear`);
    - dos retângulos das lojas (`shops.footprint`);
    - dos lagos.
  - `test_tree_blocks_do_not_collide`: dentro de toda âncora de árvore, só a `Hitbox` colide.
  - `test_volcano_is_anchor_with_smoke`: uma âncora `Vulcao` e `VolcanoSmoke` com 2 `ParticleEmitter`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar.** Cortar as árvores escolhendo as de canteiro, beirada e fundo; não espalhar mais. Atualizar o
  `test_part_budget` para 10.000 se o número subir.
- [ ] **Step 4:** rodar todos os testes. Esperado: PASSA. `python3 avenida/tools/smoke/game_check.py`: 0 falhas.
- [ ] **Step 5: Fotos:**
  ```bash
  python3 avenida/builder/build.py
  python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json
  node avenida/tools/preview/render.mjs /tmp/m.json avenida/tools/preview/out/fase3 zona1 zona3 obras aereo "cam:1500,60,0:2150,160,0:8"
  ```
  Juntar com o `sheet.py` em `avenida/art/fase3/02_arvores_vulcao.jpg`.
- [ ] **Step 6: Commit:** "avenida: fewer trees, away from running paths, trunk-only collision; volcano model with smoke".

### Task 5: Chão em xadrez (camada visual por cima do Terreno)

**Files:**
- Create: `avenida/builder/ground.py`
- Create: `avenida/art/checker/make.py` e as imagens `avenida/art/checker/xadrez_<bioma>.png`
- Modify: `avenida/builder/build.py` (camada em `Workspace.Map.Checker`)
- Modify: `avenida/src/ReplicatedStorage/Shared/AssetIds.luau` (8 IDs, gravados pelo upload)
- Modify: `avenida/src/ReplicatedStorage/Shared/Config.luau` (`Config.Terrain.Decoration = false`: a grama animada furava a camada)
- Modify: `avenida/tools/preview/main.js` (desenha a `Texture` repetida, com o PNG local de `avenida/art/checker`)
- Test: `avenida/tests/test_ground.py` (novo)

**Interfaces:**
- `ground.TONES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]]`. Valores de partida (claro, escuro):

  | Chave | Claro | Escuro |
  |---|---|---|
  | `bairro` | (118, 196, 86) | (98, 172, 72) |
  | `praia` | (244, 226, 170) | (232, 210, 150) |
  | `deserto` | (236, 160, 84) | (222, 142, 70) |
  | `neon` | (34, 34, 46) | (44, 36, 64) |
  | `nobre` | (70, 140, 70) | (56, 120, 60) |
  | `financeiro` | (150, 156, 170) | (132, 138, 152) |
  | `montanha` | (244, 248, 255) | (222, 232, 246) |
  | `vulcao` | (64, 46, 44) | (52, 38, 36) |

- `ground.regions() -> list[tuple[str, float, float, float, float]]` devolve `(chave, x0, x1, z0, z1)`:
  - o lado oeste (`bairro`, de x −260 até 45, todo o |z| até 260);
  - cada zona i (x de 45 + 200·(i−1) até 45 + 200·i, |z| até 260), com a chave do bioma;
  - na Praia, só a areia seca (até `Config.Terrain.Beach.Shore` do lado do mar);
  - retângulos sem os lagos;
  - nenhum lado maior que 2.048.
- `ground.layer(asset_ids: dict[str, str]) -> Inst`: Folder `Checker` com uma peça fina por região:
  - 0,1 de espessura, topo em `TERRAIN["Top"] + 0.05`;
  - `CanCollide`, `CanTouch` e `CanQuery` desligados, `CastShadow` desligado;
  - uma `Texture` na face de cima com o ID `xadrez_<chave>`, `StudsPerTileU = StudsPerTileV = 16`;
  - região sem ID não ganha peça.
- `make.py` grava PNG de 256 × 256: 2 × 2 quadrados de 128 px nas duas cores do `TONES`, cada quadrado com borda de 6 px
  num tom 8% mais escuro (cara de ladrilho).

- [ ] **Step 1: Testes em `test_ground.py`:**
  - `test_regions_cover_floor_without_water`: nenhuma região cobre lago nem mar (centro de cada lago e um ponto no mar fora
    de todas).
  - `test_layer_is_visual_only`.
  - `test_layer_reads_asset_ids` (sem ID, sem peça).
  - `test_checker_layer_not_coplanar`: para toda peça do `BOXES` com a face de cima dentro de alguma região, |topo − topo
    da camada| ≥ 0,05.
  - `test_make_png_two_tones`: pixel (64, 64) = claro, (192, 64) = escuro, (2, 2) = borda.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar.** Gerar as imagens e enviar:
  ```bash
  python3 avenida/art/checker/make.py
  python3 tools/roblox_assets.py upload avenida/art/checker --creator group:869887016 --kind image --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
  ```
  O `build.py` lê o `AssetIds.luau` (regex `(\w+) = "rbxassetid://(\d+)"`) e passa ao `ground.layer`.
- [ ] **Step 4:** rodar todos os testes. Esperado: PASSA. Rodar `python3 avenida/tools/smoke/terrain_check.py` e o
  `game_check.py`: 0 falhas. A camada não colide, e o chão medido por raycast é o do Terreno.
- [ ] **Step 5: Fotos** `avenida/art/fase3/03_xadrez.jpg`: `praca`, `bases`, `zona1`, `zona2`, `zona3` e `neon_rua`.
- [ ] **Step 6: Commit:** "avenida: two-tone checker ground per biome (visual layer over the terrain)".

### Task 6: Lojas 1,5 vez maiores

**Files:**
- Modify: `avenida/builder/shops.py`
  - `W, D, H = 66, 54, 14` (eram 44, 36, 9);
  - meia largura da porta 6 (era 4);
  - toda medida local de hoje (u, d e tamanhos no chão) vezes `S = 1.5`, e as alturas na proporção das paredes:
    caixa e balcão, `GuardPosts`, `Cameras` (no teto novo), `Lasers` (faixas nos `d` vezes 1,5, largura 45), `BackDoor`,
    `Alarm`, `Pendant`, `Sign` e `SignLeg`, `Window`, `Skirt`, os `_front_*` e os enfeites de dentro (`_pastelaria`...);
  - `EXTRA_W` do Posto vezes 1,5.
- Modify: `avenida/src/ReplicatedStorage/Shared/Config.luau` (o `Offset` da câmera de apresentação da loja vezes 1,5, para ver
  o caixa pela porta)
- Modify: `avenida/tools/preview/main.js` se as câmeras `loja_<Id>` e `topo_<Id>` usarem medidas fixas da loja
- Test: `avenida/tests/test_builder.py`

- [ ] **Step 1: Teste** `test_shops_are_bigger`: o `Floor` de cada loja mede 66 × 54 (com a folga de hoje), as paredes 14 de
  altura, o vão da porta 12, o `Register` a d = 21 (era 14). Os testes que já existem continuam:
  - `test_guard_posts_are_clear_of_solid_parts`;
  - `test_shop_reveal_camera_sees_register_from_road_side`;
  - `test_no_coplanar_overlaps`;
  - `test_road_and_base_paths_are_clear`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar** com a escala num lugar só (constante `S`), sem número solto repetido.
- [ ] **Step 4:** rodar todos os testes, o `game_check.py` (seguranças, câmeras, lasers, alarme) e o `guards_check.py`. Esperado:
  0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/04_lojas_maiores.jpg`: `loja_<Id>` das 5 lojas, mais `zona1` e `zona4`.
- [ ] **Step 6: Commit:** "avenida: shops 1.5x bigger (floor 66x54, walls 14, door 12) with everything inside scaled".

### Task 7: Blender, leva 2 (carros, objetos de rua, arcos e placas) e envio

**Files:**
- Create: `avenida/art/blender/Carros.py`, `avenida/art/blender/Rua.py`, `avenida/art/blender/Placas.py`
- Modify: `avenida/art/blender/build_all.py`, `Config.Models` (IDs gravados pelo upload)
- Test: `avenida/tests/test_blender_models.py`

**Interfaces:**
- Produces, todos com `Pivot`, no mesmo frame local da versão em blocos de hoje:
  - **Carros** (≤ 2.500): `CarroHatch`, `CarroSeda`, `CarroPicape` e `CarroVelho` (carcaça enferrujada do Deserto). Frente
    para +Z local, como o `props.car`; 4,4 × 8,6 na escala do `s = 1`.
  - **Rua** (≤ 1.500): `PosteRua` (o braço aponta para onde o `decor.street_lamp` aponta), `PosteJardim`, `Banco`,
    `Lixeira`, `Hidrante`, `PontoOnibus` e `Banca`.
  - **Arcos e placas** (≤ 1.500): `ArcoZona1` a `ArcoZona5`, com as cores do `decor.zone_arch` de cada zona; e
    `PlacaPastelaria`, `PlacaQuiosque`, `PlacaPosto`, `PlacaEletronicos` e `PlacaJoalheria`, com a cor do `PALETTE` de cada
    loja.
  - A face onde o texto do jogo aparece fica **0,1 stud atrás** da face da frente da placa em blocos de hoje, para o
    `SurfaceGui` aparecer na frente.

- [ ] **Step 1: Teste `test_street_models_stats`** (como o da Task 3): os 21 nomes, `pivot`, triângulos e, para cada nome,
  a caixa do modelo contra a medida da versão em blocos de hoje, com 15% de folga.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Escrever os scripts e rodar** `python3 avenida/art/blender/build_all.py Carros Rua Placas`.
- [ ] **Step 4:** rodar. Esperado: PASSA.
- [ ] **Step 5: Enviar** (o comando da Task 3, sem `--only`: só sobe o que está com 0) e rodar o `models_check.py` (0 falhas).
- [ ] **Step 6: Foto** `avenida/art/fase3/05_modelos_rua.jpg` (folha dos 21).
- [ ] **Step 7: Commit:** "avenida: Blender cars, street props, zone arches and shop signs uploaded to the group".

### Task 8: Carros, objetos de rua, arcos e placas no mapa

**Files:**
- Modify: `avenida/builder/props.py` (`car`, `bin_`, `hydrant`, `street_bench`, `bus_stop`, `newsstand`)
- Modify: `avenida/builder/decor.py` (`street_lamp`, `garden_lamp`, `bench`, `zone_arch`)
- Modify: `avenida/builder/shops.py` (`_sign` do nome da loja vira âncora `Placa<ShopId>`; o `SurfaceGui` continua na peça
  em blocos, que o `Swaps` deixa transparente)
- Test: `avenida/tests/test_builder.py`

**Interfaces:**
- Consumes: `swap.anchor`, `swap.hitbox` (Task 1) e os modelos da Task 7.
- **Cada objeto vira âncora com Hitbox:**

  | Objeto | Hitbox |
  |---|---|
  | carro | caixa da carroceria |
  | poste | cilindro do poste |
  | banco | caixa do assento |
  | lixeira e hidrante | cilindro |
  | ponto de ônibus | os 2 postes e o banco |
  | banca | caixa |
  | arco | os 2 pilares |
  | placa da loja | sem Hitbox (fica no telhado) |

  A versão em blocos não colide.
- **Modelo de carro:** `CarroVelho` quando `rusty=True`; senão `CarroHatch`, `CarroSeda` ou `CarroPicape` pelo `RNG` do
  gerador, com a escala `s / 1.15`. O `s` de hoje é 1,15.

- [ ] **Step 1: Testes:**
  - `test_street_props_are_anchors`: todo `ParkedCar`, `StreetLamp`, `GardenLamp`, `BusStop` e `Newsstand`, e todo banco,
    lixeira e hidrante, tem `Model3D` e `Anchor`; e só a `Hitbox` colide dentro deles.
  - `test_street_models_fit_hitbox`: para carro, banco, lixeira, hidrante, ponto de ônibus e banca, o retângulo do modelo
    no chão (de `models.json` vezes a escala) passa no máximo 0,5 stud de cada lado da Hitbox.
  - `test_swap_triangle_budget`: soma de triângulos × âncoras de todo o mapa ≤ 350.000.
  - `test_shop_sign_text_kept`: a peça com `SurfaceGui` de cada placa de loja continua no lugar, dentro da âncora.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: PASSA, 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/06_rua.jpg`: `calcada`, `zona1`, `deserto`, `neon_rua`, `nobre`, `marcos` e
  `loja_Pastelaria`.
- [ ] **Step 6: Commit:** "avenida: rounded cars, street props, zone arches and shop signs on the map".

### Task 9: Interior das 5 lojas

**Files:**
- Create: `avenida/builder/interiors.py` (o leiaute, fonte única para o gerador e o Blender)
- Modify: `avenida/builder/shops.py`: `_pastelaria`, `_quiosque`, `_posto`, `_eletronicos` e `_joalheria` passam a desenhar a
  versão em blocos e a Hitbox a partir do leiaute. Ficam como estão: `Cameras`, `Lasers`, `Pendant`, `Register`,
  `Counter`, `GuardPosts`, `BackDoor` e `Alarm`.
- Create: `avenida/art/blender/Interiores.py` (lê `avenida/builder/interiors.py` e `shops.SIDE`)
- Modify: `avenida/art/blender/build_all.py`, `Config.Models` (IDs gravados pelo upload)
- Test: `avenida/tests/test_interiors.py` (novo)

**Interfaces:**
- `interiors.LAYOUT: dict[str, list[dict]]`. Cada item é
  `{"name": str, "u": float, "d": float, "y": float, "size": (su, sy, sd), "solid": bool}`, em coordenadas da loja
  (`u` em X como hoje, `d` profundidade a partir da calçada, `y` acima do `FLOOR_TOP`).
- **Conteúdo mínimo:**

  | Loja | Itens |
  |---|---|
  | Pastelaria | `Balcao`, `VitrinePasteis`, `Fritadeira`, 3 `Mesa` com 2 `Banquinho` cada, `Cardapio` (na parede do fundo) |
  | Quiosque | `BalcaoPalha`, `Cocos`, `CadeiraSalvaVidas` (no mesmo lugar da de hoje), 3 `Prancha`, `Boia`, `Isopor` |
  | Posto | 2 `Geladeira`, 2 `PrateleiraSalgadinho`, `BalcaoCaixa`, `PilhaPneus`, 2 `Barril` |
  | Eletrônicos | 3 `PrateleiraTV`, `BalcaoVidro`, `ExpositorCelulares`, `ExpositorVideogame` |
  | Joalheria | 2 `VitrineJoias`, 2 `Coluna`, `TapeteVermelho` (sem colisão), `CofreGrande` |

- **Os modelos** `InteriorPastelaria`, `InteriorQuiosque`, `InteriorPosto`, `InteriorEletronicos` e `InteriorJoalheria`
  (≤ 6.000 cada):
  - **frame da âncora:** origem em `(xc, FLOOR_TOP, s·EDGE)`, giro 0 quando `s = +1` e 180 quando `s = −1`;
  - no Blender, cada item vai em `x = s·u`, `z = d`, com o detalhe desenhado dentro da caixa dele;
  - joias brilhando são peças `_Neon`, vidro `_Glass`;
  - **vitrines (spec A.8, item 2):** itens `Vitrine*` logo atrás das vitrines da frente, para quem passa na calçada ver o
    que tem para roubar.

- [ ] **Step 1: Testes:**
  - `test_layout_keeps_gameplay_clear`. Nenhum item `solid`:
    - a menos de 1,5 stud do `Register` e do `Counter`;
    - a menos de 2 studs de um posto de segurança;
    - em cima de um laser da Joalheria (faixa de 1 stud em volta de cada `d`);
    - na frente da `BackDoor` (5 de largura × 4 de profundidade);
    - num corredor de 6 studs de largura entre a porta (u = 0, d = 0) e o balcão (d = 12).
  - `test_layout_inside_shop`: tudo dentro das paredes (|u| ≤ W/2 − 1, 1 ≤ d ≤ D − 1, topo ≤ H).
  - `test_interior_anchor_per_shop`: cada loja com uma âncora `Interior<ShopId>`, e a Hitbox de cada item `solid`.
  - `test_interior_models_match_layout`: em `models.json`, a caixa de cada `Interior*` dentro da caixa da loja.
  - Atualizar `test_guard_posts_are_clear_of_solid_parts` se preciso: o teste continua valendo.
  - `test_layout_has_window_displays`: cada loja tem itens `Vitrine*` (sem colisão) a até 3 studs atrás de cada
    `Window` da frente, com peças `_Neon` ou `_Glass` (o que se vê de fora: joias, TVs ligadas, pastéis, cocos e pranchas,
    salgadinhos e bebidas).
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar `interiors.py`, as mudanças no `shops.py` e o `Interiores.py`.** Depois rodar
  `python3 avenida/art/blender/build_all.py Interiores`, enviar como nas tarefas anteriores e rodar o `models_check.py`.
- [ ] **Step 4:** rodar todos os testes, o `game_check.py` e o `guards_check.py`. Esperado: 0 falhas. Os seguranças nascem e
  andam, e a linha de visão das câmeras e dos lasers não muda.
- [ ] **Step 5: Fotos** `avenida/art/fase3/07_lojas_por_dentro.jpg`: uma câmera dentro de cada loja, olhando da porta para
  o caixa (`cam:` com os pontos de cada loja), mais a folha dos 5 modelos.
- [ ] **Step 6: Commit:** "avenida: Blender shop interiors (pastelaria, quiosque, posto, eletrônicos, joalheria) with
  hitboxes from one layout".

### Task 10: Montanhas do Blender

**Files:**
- Create: `avenida/art/blender/Montanhas.py`. Modelos com `Pivot`:
  - `MontanhaPedra1`, `MontanhaPedra2` e `MontanhaPedra3`: silhuetas com largura/altura ≈ 1,6, 2,2 e 3,0;
  - `MontanhaNeve1` a `MontanhaNeve3`: as mesmas, com ponta de neve;
  - `Mesa`: arenito em faixas, topo reto;
  - `Morro`: verde e arredondado.

  Cada um com até 3.000 triângulos e 100 studs de largura na escala 1. Sem Hitbox: ficam fora dos muros.
- Modify: `avenida/builder/skyline.py`: `mountain()` (e a `ridge()` que ela usa) e `mesa()` viram âncoras.
  - variante pelo w/h mais perto e pela neve (`cap`);
  - `scale = w / 100`;
  - giro `face`;
  - os morros de grama do lado oeste (`west_band`), se forem cumeeiras, viram `Morro`.
- Modify: `build_all.py`, `Config.Models` (IDs gravados pelo upload)
- Test: `avenida/tests/test_blender_models.py`, `avenida/tests/test_builder.py`

- [ ] **Step 1: Testes:**
  - `test_mountain_models_stats`: 8 nomes, `pivot`, triângulos e w/h perto do alvo de cada um;
  - `test_mountains_are_anchors`: nenhuma peça `Mountain` ou `MountainCap` fora de uma âncora, e toda âncora de montanha
    fora dos muros.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar.** Modelos arredondados de desenho, com rochas e camadas de cor, e neve com borda ondulada.
  Rodar `build_all.py Montanhas`, enviar (comando da Task 3, sem `--only`) e o `models_check.py` (0 falhas).
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: PASSA, 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/08_montanhas.jpg`: `aereo`, `marcos`, `zona3`, `obras` e a vista do vulcão.
- [ ] **Step 6: Commit:** "avenida: Blender mountains, mesas and hills on the horizon".

### Task 11: Casas e prédios dos biomas (e cor por âncora)

**Files:**
- Modify: `avenida/src/ServerScriptService/Game/Swaps.luau`: atributo `Color_<Rótulo>` (Color3) na âncora pinta as peças do
  clone cujo nome começa com `<Rótulo>_`.
- Modify: `avenida/tools/smoke/swaps_check.py`: caso novo, uma âncora com `Color_Body` pinta `Body_FF0000` com a cor dada.
- Modify: `avenida/builder/swap.py`: `anchor(..., colors: dict[str, tuple[int, int, int]] | None = None)` grava
  `Color_<Rótulo>`. O `rbxlx` precisa gravar atributo Color3; se ainda não grava, acrescentar.
- Create: `avenida/art/blender/Casas.py`. Modelos com `Pivot`, frente para onde a versão em blocos olha, rótulos `Parede` e
  `Telhado` (e `Faixa` nos prédios de neon) para receber a cor:
  - `CasinhaBairro1` a `CasinhaBairro3`;
  - `Mansao`;
  - `PredioNeon1` (baixo) e `PredioNeon2` (alto);
  - `PredioFinanceiro1` e `PredioFinanceiro2`;
  - `TorreHorizonte`.

  Limites: até 4.000 triângulos por casa e 6.000 por prédio.
- Modify: `avenida/builder/world.py`: `house()`, `mansion()` e `neon_tower()` viram âncoras.
  - escala pela altura e variante pelo formato;
  - cores da versão em blocos passadas em `colors`;
  - Hitbox caixa do corpo;
  - a versão em blocos não colide.
- Modify: `avenida/builder/skyline.py`: `tower()` vira âncora `TorreHorizonte`, sem Hitbox.
- Modify: `build_all.py`, `Config.Models`
- Test: `avenida/tests/test_swap.py`, `test_blender_models.py`, `test_builder.py`

- [ ] **Step 1: Testes:**
  - `test_anchor_colors_attribute`;
  - `test_building_models_stats`;
  - `test_houses_are_anchors_with_hitbox`: toda `HouseBody`, mansão e prédio de neon dentro de âncora; só a Hitbox colide;
    a Hitbox cobre o corpo.
  - O caso novo no `swaps_check.py`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py Casas`, enviar, e o `models_check.py` e o `swaps_check.py` (0 falhas).
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: PASSA, 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/09_casas_predios.jpg`: `zona1`, `calcada`, `neon_rua`, `nobre`, `zona4` e `aereo`.
- [ ] **Step 6: Commit:** "avenida: Blender houses and buildings for the biomes, recolored per anchor".

### Task 12: Barcos na praia

**Files:**
- Create: `avenida/art/blender/Barcos.py`: `Lancha`, `Veleiro`, `BarcoPesca`, `Caiaque` e `BoiaPato`, todos com `Pivot` no
  nível da água, proa para +Z local (como o `props.boat`), até 2.500 triângulos; e `Pier`, um píer de madeira de 4 × 24
  com estacas.
- Modify: `avenida/builder/props.py` (`boat` vira âncora pelo tipo: `sail=True` vira `Veleiro`, senão sorteia entre
  `Lancha` e `BarcoPesca`) e `avenida/builder/world.py` (`biome_praia`):
  - mais 6 barcos, incluindo `Caiaque` e `BoiaPato`, longe da areia;
  - um `Pier` saindo da areia seca até a água, com 2 barcos amarrados;
  - Hitbox: caixa do casco; o píer com a Hitbox do tabuado.
  - Toda âncora de barco tem o atributo `Bob = true` (a Task 24 faz balançar).
  - `Color_<Rótulo>` para variar o casco.
- Modify: `build_all.py`, `Config.Models`
- Test: `test_blender_models.py`, `test_builder.py`

- [ ] **Step 1: Testes:**
  - `test_boat_models_stats`;
  - `test_boats_on_the_water`: toda âncora de barco na água da Praia, fora da areia e dos lagos, com `Bob`;
  - o píer liga a areia seca à água;
  - só as Hitbox colidem.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py Barcos`, enviar e rodar o `models_check.py`.
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/09b_barcos.jpg`: `praia`, `zona2` e uma câmera no píer.
- [ ] **Step 6: Commit:** "avenida: Blender boats and a pier at the beach".

### Task 13: Marcos das zonas em 3D (relógio, roda-gigante, moinho, torre neon, obelisco, totem)

**Files:**
- Create: `avenida/art/blender/Marcos.py`: `TorreRelogio`, `RodaGigante`, `Moinho`, `TorreNeon`, `Obelisco` e `TotemPosto`,
  até 4.000 triângulos cada.
  - Cada um no lugar e no tamanho do marco de hoje: `props.clock_tower`, `ferris_wheel`, `windmill`, `neon_spire`, `obelisk`
    e `gas_pylon`.
  - As partes que se mexem saem como peças separadas, com rótulos próprios: `Ponteiro` (hora) e `PonteiroMin` (minuto) no
    relógio, `Roda` na roda-gigante, `Pas` no moinho.
  - Cada peça que se mexe tem o centro de giro marcado no `models.json` (`spin_axes`: rótulo → ponto e eixo).
- Modify: `avenida/builder/props.py`: os 6 marcos viram âncoras com Hitbox na base, mais os atributos:
  - `Spin = "<rótulo>:<rpm>"` na roda (0,5 rpm) e nas pás (3 rpm);
  - `Clock = true` no relógio.
- Modify: `avenida/src/ServerScriptService/Game/Swaps.luau`: cada peça que se mexe fica como um Model próprio dentro do
  clone, com o pivô no centro de giro (lido do atributo que o gerador grava a partir de `spin_axes`). Assim a tela gira
  sem recalcular nada.
- Modify: `build_all.py`, `Config.Models`
- Test: `test_blender_models.py` (`spin_axes` presentes), `test_builder.py` (marcos são âncoras, só a Hitbox colide),
  `swaps_check.py` (uma peça com centro de giro vira Model com o pivô certo).

O giro e os ponteiros andando ficam na Task 24 ("Vida no mapa": `Spin` gira; `Clock` usa a hora do `DayCycle` da Task 22).

- [ ] **Step 1: Testes.**
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py Marcos`, enviar e rodar o `models_check.py` e o `swaps_check.py`.
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/09c_marcos.jpg`: `marcos`, `zona1`, `praia`, `deserto`, `neon_rua` e `nobre`.
- [ ] **Step 6: Commit:** "avenida: Blender zone landmarks (clock tower, ferris wheel, windmill, neon spire, obelisk, price totem)".

### Task 14: Trampolins (3D, funcionando e com animação)

**Files:**
- Create: `avenida/art/blender/Trampolim.py`: `Trampolim` com `Pivot`, peça `Lona` separada (rótulo próprio), molas, borda
  acolchoada; até 2.500 triângulos; Ø 10.
- Modify: `avenida/builder/world.py`: 3 âncoras `Trampolim`, no parquinho do Bairro, na areia da Praia e no gramado do
  Bairro Nobre.
  - Hitbox: cilindro da base, até a altura da lona;
  - uma peça fantasma `Bounce` em cima da lona, com `CanTouch` ligado e atributo `Trampoline = true`.
- Create: `avenida/src/ServerScriptService/Game/Trampolines.luau` (na `SYSTEMS`):
  - `Trampolines.Init()`
  - `Trampolines.Launch(player: Player, pad: BasePart)`: confere o intervalo e se o jogador está em cima;
    `AssemblyLinearVelocity.Y` = √(2·g·altura), com a altura de `Config.Trampoline` (`Height`, ou `CarryHeight` se
    `Carry.IsCarrying(player)`);
  - manda `Effect` `"Bounce"` para todos (lona afunda) e `"Flip"` só para quem pulou.
- Modify: `avenida/src/StarterPlayer/StarterPlayerScripts/FX.luau`:
  - `Bounce`: a `Lona` do clone (`Model3D`) desce 0,6 e volta com mola em 0,35 s, com poeira de estrelas;
  - `Flip`: cambalhota (giro de 360° do `Humanoid` em 0,6 s);
  - som `Config.Sounds.Boing` (vazio até a Task 23 gerar os sons).
- Modify: `Config.luau`: `Config.Trampoline = { Height = 30, CarryHeight = 8, Cooldown = 0.5 }`
- Test:
  - pytest: 3 âncoras, 40 studs livres de muro, cerca e telhado de base ou loja, `Bounce` com `CanTouch`;
  - Lune `trampoline_spec`: a fórmula da velocidade e a altura com e sem malote;
  - `game_check`: `Launch` num personagem R15 falso dá a velocidade certa e respeita o intervalo.

- [ ] **Step 1: Testes.**
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py Trampolim`, enviar e rodar o `models_check.py`.
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/09d_trampolins.jpg`: os 3 lugares, mais o modelo com a lona funda.
- [ ] **Step 6: Commit:** "avenida: working trampolines (Blender model, bounce, flip animation)".

### Task 15: Praia caprichada (spec A.6g)

**Files:**
- Create: `avenida/art/blender/Praia.py`: `TorreSalvaVidas`, `QuiosquePraia`, `GuardaSol`, `CadeiraPraia`, `CasteloAreia`,
  `RedeVolei` e `PlantaPraia`. Com `Pivot`, no frame dos blocos de hoje (`world.biome_praia`, `props.beach_chair`), com
  rótulos recoloríveis (`Gomo`, `Lona`, `Parede`, `Toalha`...); até 3.000 triângulos cada (a torre e o quiosque) e 1.200
  (o resto).
- Modify: `avenida/builder/world.py` (`biome_praia`) e `props.py` (`beach_chair`):
  - cada objeto vira âncora, com uma tabela única como `buildings.py`/`boats.py`;
  - as cores de hoje vão em `colors`;
  - Hitbox onde hoje colide;
  - as flores da areia viram `PlantaPraia`.
- Modify: `build_all.py`, `Config.Models`
- Test: `test_blender_models.py` (stats, frente, cascas para fora), `test_builder.py` (âncoras, só a Hitbox colide, cores).

- [ ] **Step 1: Testes.** **Step 2:** FALHA. **Step 3: Implementar**, rodar `build_all.py Praia`, enviar e o `models_check.py`.
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/09e_praia.jpg`: `praia`, `zona2` e câmeras de perto na torre, no quiosque e no
  castelo.
- [ ] **Step 6: Commit:** "avenida: Blender beach props (lifeguard tower, huts, umbrellas, chairs, sandcastle, volleyball, plants)".

### Task 16: Casas das bases (`Casa1` a `Casa4`)

**Files:**
- Create: `avenida/art/blender/CasasBase.py`: `Casa1` (Barraco), `Casa2` (Casa de Madeira), `Casa3` (Casa de Tijolo) e
  `Casa4` (Sobrado), até 12.000 triângulos cada, **com o interior completo** (spec A.6b).
  - **Barraco:** colchão, caixote, fogareiro, lampião;
  - **Casa de Madeira:** sofá, TV, mesa, cama;
  - **Casa de Tijolo:** sala, cozinha e quarto;
  - **Sobrado:** o mesmo, maior, com escada e enfeites.
- Create: `avenida/src/ReplicatedStorage/Shared/HouseLayout.luau`: a planta dos móveis por nível. É a fonte única: o
  `PlotBuilder` põe as Hitbox dos móveis grandes a partir dela, e o `CasasBase.py` lê a mesma planta por uma exportação
  pelo Lune.
  - No tamanho e no lugar exato da casa em blocos do `PlotBuilder` de cada nível;
  - com o **vão da porta** onde fica a `Porta` (que gira na invasão e continua sendo peça do jogo);
  - com o vão das travas (pistões) e o lugar do cofre livres.
- Modify: `avenida/src/ServerScriptService/Game/PlotBuilder.luau`: quando `Casa<lv>` existe em `Models3D`:
  - as peças de estrutura da casa em blocos (paredes, piso, telhado) ficam invisíveis e **continuam colidindo**;
  - o modelo entra sem colisão (`solid = false`);
  - assim a regra "só a colisão lisa de sempre" vale também nas bases.
  - O alinhamento leva em conta o `Models.Prepare`, que põe o pivô no centro da caixa.
- Modify: `build_all.py`, `Config.Models`
- Test: `avenida/tests/plotbuilder_spec.luau` (Lune): com um `Casa1` falso em `Models3D`, a estrutura fica invisível e
  colidindo, e o modelo sem colisão. `avenida/tests/test_blender_models.py`: a caixa de cada `Casa<lv>` contra a casa em
  blocos do nível.

- [ ] **Step 1: Testes** acima.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py CasasBase`, enviar, e o `models_check.py` (0 falhas).
- [ ] **Step 4:** rodar todos os testes, o `game_check.py` (PlotBuilder em todos os terrenos, invasão com a porta girando) e
  o `guards_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/10_casas_bases.jpg`: `bases`, `base_perto`, `spawn` e uma câmera dentro de cada
  nível de casa. A prévia monta as bases
  pelo `plots.luau`; se ela não pegar os modelos, desenhar as 4 casas lado a lado com o `render.mjs` e um lugar de teste.
- [ ] **Step 6: Commit:** "avenida: Blender houses for the bases (levels 1 to 4), structure keeps the collision".

### Task 16b: Botão de opinião (spec Parte D, "Botão de opinião")

**Files:**
- Create: `avenida/src/ReplicatedStorage/Shared/FeedbackRules.luau` (puro):
  - `FeedbackRules.Validate(stars, text) -> (ok, reason)`: estrelas inteiras de 1 a 5; texto com as pontas aparadas e no
    máximo 300 letras (pode ficar vazio);
  - `FeedbackRules.CanSend(lastSentAt, now) -> boolean`: uma a cada 600 s;
  - `FeedbackRules.Key(now, userId) -> string`: `"<unix>_<userId>"`.
- Create: `avenida/src/ServerScriptService/Game/Feedback.luau`:
  - remoto `SendFeedback` (RemoteFunction, na pasta de remotos de hoje);
  - valida pelo `FeedbackRules`;
  - grava no DataStore `Feedback_v1` `{ stars, text, userId, placeVersion, at }`, com `pcall` e sem travar o jogo;
  - devolve `ok` ou o motivo;
  - o DataStore entra por parâmetro, para o spec do Lune usar um falso.
- Modify: `Main.server.luau` (`SYSTEMS`), o menu da esquerda do cliente (`Hud.luau` e o kit de painéis `PanelKit.luau`):
  - botão "Opinião" com uma janela de 5 estrelas, campo de texto e "Enviar";
  - "Valeu pela opinião!" ou o motivo do erro;
  - textos no `Locale` (PT e EN).
- Create: `avenida/tools/feedback/ler.py`:
  - lê as entradas do `Feedback_v1` pela Open Cloud (Data Stores), com a chave posta pelo proxy;
  - imprime a contagem, a média de estrelas e os textos, do mais novo ao mais velho.
- Test: `avenida/tests/feedback_spec.luau`:
  - as regras;
  - o servidor com DataStore falso: grava a chave e os campos, recusa a segunda opinião antes de 600 s, recusa 0 e 6
    estrelas e texto de 301 letras.

  Mais uma linha no `game_check.py`: o remoto existe e o `Feedback` recusa estrelas inválidas.

- [ ] **Step 1: Testes.** **Step 2:** FALHA. **Step 3: Implementar.**
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Rodar o `ler.py` uma vez:
  - se a chave da API não tiver permissão de Data Stores, anotar no relatório que o dono precisa ligar essa permissão.
- [ ] **Step 5: Foto** `avenida/art/fase3/10b_opiniao.jpg`: a janela desenhada pelo cliente num lugar de teste, ou, se a
  prévia não desenha interface, um print do painel montado pelo `render.mjs` em HTML com as mesmas cores e textos, com
  "prévia" escrito na imagem.
- [ ] **Step 6: Commit:** "avenida: in-game feedback button (stars and text saved for the team)".

### Task 16c: Lojas bem grandes (spec A.10)

**Files:**
- Modify: `avenida/builder/shops.py`:
  - a escala da Task 6 ganha mais um fator `S2 = 1.5`;
  - chão de 99 × 81 e paredes de 18;
  - porta com meia largura de 8.

  Se a loja não couber na zona, fica o maior `S2` que couber (nunca menos de 1,3). O tamanho final fica num lugar só.

  Por dentro, três ambientes no layout:
  - **salão**, com o caixa no lugar de hoje, a d proporcional;
  - **vitrines**, com o espaço livre para a Task 18;
  - **sala dos fundos**, com divisória e vão, onde ficam a porta dos fundos e o lugar do item mais raro.
- Modify: `avenida/builder/interiors.py`:
  - o layout da Task 9 escala junto, as posições vezes `S2`;
  - a âncora do interior ganha `Model3DScale = S2` até a Task 18 refazer os modelos no tamanho novo.
- Modify: `Config.luau` (o `Offset` da câmera de apresentação da loja) e as câmeras da prévia, se usarem medidas fixas.
- Test: `avenida/tests/test_builder.py`:
  - `test_shops_are_bigger` com as medidas novas;
  - continuam passando:
    - `test_guard_posts_are_clear_of_solid_parts`;
    - `test_shop_reveal_camera_sees_register_from_road_side`;
    - `test_no_coplanar_overlaps`;
    - `test_road_and_base_paths_are_clear`;
  - teste novo: os três ambientes existem e a divisória deixa um vão de pelo menos 8 studs.

  Também continuam passando `test_interiors.py` e o orçamento de triângulos (R-A14).
- [ ] **Step 1: Testes.** **Step 2:** FALHA. **Step 3: Implementar.**
- [ ] **Step 4:** rodar todos os testes, o `game_check.py` (seguranças, câmeras, lasers, alarme) e o `guards_check.py`. Esperado:
  0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/10c_lojas_grandes.jpg`: `loja_<Id>` das 5 lojas, `zona1`, `zona4` e uma câmera
  dentro de cada loja.
- [ ] **Step 6: Commit:** "avenida: shops much bigger (sales floor, display area, back room)".

### Task 17: Fachadas das lojas

**Files:**
- Create: `avenida/art/blender/Fachadas.py`: `FachadaPastelaria`, `FachadaQuiosque`, `FachadaPosto`, `FachadaEletronicos` e
  `FachadaJoalheria`, até 8.000 triângulos.
  - paredes, telhado, toldos e enfeites de fora, no tamanho da Task 16c;
  - porta e vitrines abertas, para o interior aparecer;
  - **casca completa (spec A.6b):** também o acabamento por dentro: piso, paredes de dentro, rodapé, teto e luminárias;
    sem cobrir caixa, câmeras, lasers e posto de segurança.
  - frame da âncora igual ao do interior (Task 9).
- Modify: `avenida/builder/shops.py`: as peças da casca (paredes, telhado, faixas, toldos, enfeites de fora, `_front_*`)
  vão para um Model `Shell` com a âncora `Fachada<ShopId>`.
  - as paredes continuam colidindo: o `Swaps` só as deixa invisíveis;
  - enfeite de fora não colide.
  - A placa da loja (Task 8) e o interior (Task 9) continuam âncoras separadas.
- Modify: `build_all.py`, `Config.Models`
- Test: `avenida/tests/test_builder.py`, `test_blender_models.py`

- [ ] **Step 1: Testes:**
  - `test_shop_shell_anchor`: as paredes e o telhado dentro da `Shell`, e ninguém de gameplay dentro dela (`Register`,
    `GuardPosts`, `Cameras`, `Lasers`, `BackDoor`, `Alarm`);
  - `test_facade_models_stats`: a caixa do modelo dentro da caixa da loja, com até 2 studs a mais de beiral.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py Fachadas`, enviar, e o `models_check.py` (0 falhas).
- [ ] **Step 4:** rodar todos os testes, o `game_check.py` e o `guards_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/11_fachadas.jpg`: `loja_<Id>` e `topo_<Id>` das 5 lojas.
- [ ] **Step 6: Commit:** "avenida: Blender shop facades".

### Task 18: Interior das lojas, segunda passada (mais detalhe)

**Files:**
- Modify: `avenida/builder/interiors.py` (mais itens, sem quebrar as regras da Task 9) e `avenida/art/blender/Interiores.py`
  - no tamanho da Task 16c, com os três ambientes (salão, vitrines, sala dos fundos); sai o `Model3DScale` provisório;
  - **lugares dos itens:** de 4 a 6 peças fantasmas `LootSpot` por loja (atributos `ShopId`, `Slot` e `Rarity`):
    - em cima de vitrine ou pedestal;
    - o Lendário fica na sala dos fundos;
    - as raridades e os itens são os da spec A.10;
    - a tabela fica no `interiors.py` e sai num módulo `Shared/LootSpots.luau` gerado, que a parte D vai ler;
  - pedestal com vidro (`Alpha_`) e anel de luz na cor da raridade embaixo de cada lugar.
- Modify: `avenida/art/blender/lowpoly.py`: `INTERIOR_TRIS = 12000`
- Test: `avenida/tests/test_interiors.py`, `test_blender_models.py`

O que entra:
- prateleiras e geladeiras cheias de produtos;
- enfeites de parede: quadros, relógio, cartazes;
- plantas, caixas, carrinho de compras no Posto, espelho e almofadas de joia na Joalheria, chapas e cartazes de preço na
  Pastelaria;
- luzes de neon pequenas.

As versões novas sobem pelo `update` do `roblox_assets.py`: mesma ID, versão nova.

- [ ] **Step 1: Testes:** os testes da Task 9 continuam (corredor, postos, lasers, porta dos fundos, vitrines); limite de
  12.000; pelo menos 25 itens por loja (era o mínimo da tabela da Task 9). Mais:
  - de 4 a 6 `LootSpot` por loja, cada um alcançável a pé, longe 6 studs ou mais do caixa;
  - o Lendário na sala dos fundos;
  - o `LootSpots.luau` gerado igual à tabela.
- [ ] **Step 2:** rodar. Esperado: FALHA (contagem).
- [ ] **Step 3: Implementar**, reconstruir, `roblox_assets.py update` das 5 e o `models_check.py`.
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/11b_lojas_detalhe.jpg` (as mesmas câmeras da Task 9).
- [ ] **Step 6: Commit:** "avenida: richer shop interiors (second pass)".

### Task 18b: Itens das vitrines em 3D (spec A.10)

Cada tarefa segue o padrão das anteriores: modelos do Blender com `Pivot` no frame dos blocos de hoje, tabela única para o desenho, o gerador e os testes, envio pelo `roblox_assets.py` e `models_check.py`, só a Hitbox colide, fotos em `avenida/art/fase3/` e commit.

- **Modelos** (`avenida/art/blender/Itens.py`), até 1.200 triângulos cada, bem chamativos e redondos, a lista fechada pelo
  dono (spec A.10), com a raridade de cada um:
  - Pastelaria: `ItemCoxinha` (Comum), `ItemPastelQueijo` (Comum), `ItemPastelGigante` (Raro), `ItemCaldoCana` (Épico),
    `ItemTachoOuro` (Lendário);
  - Quiosque: `ItemCoco` (Comum), `ItemChinelo` (Comum), `ItemPrancha` (Raro), `ItemBoiaFlamingo` (Épico),
    `ItemCocoDourado` (Lendário);
  - Posto: `ItemGalao` (Comum), `ItemPneu` (Comum), `ItemPneuCromado` (Raro), `ItemMotorTurbo` (Épico),
    `ItemGalaoDourado` (Lendário);
  - Eletrônicos: `ItemFone` (Comum), `ItemCelular` (Comum), `ItemVideogame` (Raro), `ItemNotebookGamer` (Épico),
    `ItemRoboOuro` (Lendário);
  - Joalheria: `ItemAnelPrata` (Comum), `ItemColarPerolas` (Raro), `ItemRelogioOuro` (Raro), `ItemCoroa` (Épico),
    `ItemCetro` (Épico), `ItemDiamanteGigante` (Lendário).
- **Lugares:** o `interiors.LOOT` passa a seguir essa lista: a Pastelaria e o Quiosque ganham um pedestal (5 lugares), os
  interiores dos dois sobem por `roblox_assets.py update` (mesma ID) e o `Shared/LootSpots.luau` é gerado de novo.
- **Gerador:** um item em cada `LootSpot` da Task 18, como âncora sem Hitbox (o pedestal colide), com o atributo `Spin`.
  A Task 24 gira devagar.
- **Testes:**
  - `test_blender_models.py`: stats, frente e cascas para fora;
  - `test_builder.py`: todo `LootSpot` tem um item da loja certa.
- **Fotos:** `11c_itens.jpg`, com os 26 itens lado a lado com o nome e a raridade, e uma câmera de perto em cada loja.

### Task 19: Portas das lojas que abrem e fecham

**Files:**
- Create: `avenida/art/blender/Portas.py`: `PortaLojaFolha`, uma folha de vidro com moldura (`Moldura` recolorível pela
  âncora, `Vidro_..._Glass`), com o `Pivot` na dobradiça, no tamanho de meia porta (6 de largura por 9 de altura).
- Modify: `avenida/builder/shops.py`: no vão da frente, um Model `FrontDoor` com 2 folhas.
  - Cada folha é um Model `Leaf<1|2>`: âncora `PortaLojaFolha` com `Color_Moldura` da `trim` da loja, mais uma peça `Panel`
    que colide (é a colisão da folha) e uma `Hinge` fantasma;
  - um `ProximityPrompt` `DoorPrompt` na peça fantasma do meio (`MaxActivationDistance` 8, `HoldDuration` 0).
- Create: `avenida/src/ServerScriptService/Game/ShopDoors.luau` (na `SYSTEMS` depois de `"Shops"`):
  - `ShopDoors.Init()`
  - `ShopDoors.Toggle(shopId: string, from: Vector3?)`: abre para longe de quem abriu, ~0,4 s, TweenService no pivô da folha;
  - `ShopDoors.IsOpen(shopId: string): boolean`
  - `ShopDoors.PushFor(shopId: string): number`: abre se estiver fechada e devolve o tempo de espera (0,8 s) para quem
    empurra;
  - aberta sem jogador a 10 studs, fecha em 20 s;
  - os números ficam em `Config.ShopDoors = { Swing = 0.4, Angle = 95, AutoClose = 20, AutoCloseRadius = 10, PushDelay = 0.8 }`.
- Modify: `avenida/src/ServerScriptService/Game/Guards.luau`: um segurança que persegue e tem a porta fechada da loja
  entre ele e o alvo chama `PushFor` e para pelo tempo devolvido.
- Modify: `avenida/src/ReplicatedStorage/Shared/Locale.luau`: textos do prompt em PT e EN (`DOOR_OPEN`, `DOOR_CLOSE`).
- Modify: `avenida/tools/smoke/game_check.py`: abrir e fechar pelo `Toggle`; aberta não colide e fechada colide (raycast
  no vão); fecha sozinha (tempo encurtado na sessão); um segurança perseguindo empurra a porta fechada.
- Test: `avenida/tests/test_builder.py`, `test_blender_models.py`

- [ ] **Step 1: Testes:**
  - `test_front_doors`: cada loja tem `FrontDoor` com 2 folhas, `DoorPrompt`, e as folhas fechadas tapam o vão de 12;
  - `test_door_models_stats`;
  - as linhas novas do `game_check`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py Portas`, enviar, e o `models_check.py` e o `swaps_check.py`.
- [ ] **Step 4:** rodar todos os testes, o `game_check.py` e o `guards_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/12_portas.jpg`: `loja_<Id>` de 3 lojas, com a porta fechada numa e aberta na outra
  (o `render.mjs` aceita um estado por loja).
- [ ] **Step 6: Commit:** "avenida: shop front doors that open and close (guards push them, auto close)".

### Task 19b: Natureza em 3D (spec A.10)

Cada tarefa segue o padrão das anteriores: modelos do Blender com `Pivot` no frame dos blocos de hoje, tabela única para o desenho, o gerador e os testes, envio pelo `roblox_assets.py` e `models_check.py`, só a Hitbox colide, fotos em `avenida/art/fase3/` e commit.

- **Modelos** (`avenida/art/blender/Natureza.py`):
  - `Arbusto1` a `Arbusto3`;
  - `Flores` (tufo com 3 a 5 flores, rótulo `Flor` recolorível);
  - `CercaViva`, que estica pelo `Model3DScale` no comprimento;
  - `Vaso` / `Canteiro`;
  - `Pedra1` a `Pedra3`, redondas e de cinza;
  - `PedraDeserto1` e `PedraDeserto2`, em arenito, para o deserto.
- **Gerador:** os ajudantes do `decor.py` (`bush`, `flowers`, `flowerbed`, `hedge`, `rock`) e o `planter` e a `topiary_arch`
  do `props.py` viram âncoras com as cores de hoje em `colors`. Assim todo lugar que chama esses ajudantes ganha o modelo,
  as bases também.
- **Também nesta tarefa:**
  - o lago (ou lagos) e as pedras do lado da praça saem: `Config.Terrain.Ponds` e as chamadas de `rock`;
  - a sequência aleatória do resto do mapa não muda (`rng` consumido igual).
- **Orçamento:** os novos modelos entram no orçamento de triângulos (R-A14). Se o orçamento apertar, valem menos
  arbustos, não modelo pior.
- **Testes:**
  - pytest: nenhum `Bush`, `Hedge`, `Rock` ou `Flower` solto fora de âncora;
  - sem lago perto da praça;
  - stats dos modelos.
- **Fotos:** `12b_natureza.jpg`: `spawn`, `praca`, `zona1`, `deserto` e `bases`, antes e depois.

### Task 19c: Construções que ainda são blocos (spec A.10)

Cada tarefa segue o padrão das anteriores: modelos do Blender com `Pivot` no frame dos blocos de hoje, tabela única para o desenho, o gerador e os testes, envio pelo `roblox_assets.py` e `models_check.py`, só a Hitbox colide, fotos em `avenida/art/fase3/` e commit.

- **Modelos:**
  - `Farol`, o farol da praia, listrado, com lanterna `_Neon` e o atributo `Spin` na luz;
  - `CaixaDagua`, a caixa d'água do deserto;
  - `CasaVila1` e `CasaVila2`, as casinhas de adobe da vila do deserto;
  - `MuroDeserto`;
  - `Carrossel`, com cavalinhos e o atributo `Spin`;
  - os enfeites em volta da Joalheria no Bairro Nobre: o que o teste abaixo achar em blocos.
- **Gerador:** cada um vira âncora no lugar e no tamanho de hoje (R-A9).
- **Teste de varredura** `test_no_blocky_leftovers`:
  - todo Model de enfeite do `Map` com mais de 3 peças visíveis é âncora ou está numa lista de exceções, com o motivo;
  - na lista só cabe gameplay ou o que outra tarefa do plano já troca, com o número dela.
- **Fotos:** `12c_construcoes.jpg`, com o farol, a vila do deserto, a caixa d'água e o carrossel, antes e depois.

### Task 20: Rua mais caprichada

**Files:**
- Modify: `avenida/builder/world.py` (`build_avenue`, `build_street`, `build_boulevard`) e `avenida/builder/decor.py`
  (`crosswalk`, `manhole`):
  - calçada com textura de ladrilho repetida (imagem `ladrilho_calcada.png`, gerada como as do xadrez, enviada ao grupo,
    ID no `AssetIds`);
  - meio-fio com quina arredondada: um cilindro deitado na borda, sem colisão; a peça do meio-fio continua colidindo como
    hoje;
  - faixa de pedestre com listras mais largas;
  - bueiro redondo com grade;
  - na Cidade Neon, a faixa da pista com brilho.
- Create: `avenida/art/checker/ladrilho.py` (ou mais uma função no `make.py`)
- Test: `avenida/tests/test_builder.py`

- [ ] **Step 1: Testes:**
  - `test_sidewalk_has_paving_texture`;
  - `test_curb_round_is_visual_only`;
  - o `test_no_coplanar_overlaps` e o `test_road_and_base_paths_are_clear` continuam passando.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar** e enviar a imagem.
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: PASSA, 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/13_rua.jpg`: `calcada`, `zona1`, `neon_rua` e `zona5`.
- [ ] **Step 6: Commit:** "avenida: nicer street (paved sidewalks, round curbs, crosswalks, manholes)".

### Task 21: Cidade Neon caprichada

**Files:**
- Create: `avenida/art/blender/Neon.py`:
  - `Holograma1` a `Holograma3` (diamante, raio, estrela), peças `_Neon` e `Alpha_` na âncora;
  - `BarracaLanche`, com lanternas e letreiro;
  - `LetreiroNeon` (moldura) e `VaralLuz` (cabo + lâmpadas; um trecho de 4 lâmpadas, repetido e escalado ao longo do
    varal);
  - `CarroVoador`.

  Até 2.500 triângulos cada.
- Create: `avenida/art/neon/telas/*.png`: 6 quadros de telão de 512 × 288, desenhados por script (Pillow) com formas e
  cores fortes. Enviados ao grupo pelo `roblox_assets.py`, com as chaves `tela_1` a `tela_6` no `AssetIds`.
- Modify: `avenida/builder/world.py` (`biome_neon`, `neon_tower`) e `decor.py`:
  - **asfalto molhado:** a pista da zona 4 com `Reflectance 0.25` e poças, que são peças finas `Glass` com `Reflectance`
    0,5, sem colisão, sem coplanaridade;
  - **telões:** peça com `SurfaceGui` e `ImageLabel` no prédio, atributo `Screens = "tela_1,tela_3,..."`;
  - **letreiros:** com `Blink`;
  - **hologramas:** âncoras com `Spin` e `Hover`, em cima de 3 prédios;
  - **holofotes:** 4 bases com atributo `Sky`;
  - **bueiros:** os da zona 4 com atributo `Steam`;
  - **barraquinhas:** 4, nas calçadas, longe dos caminhos, com Hitbox no balcão;
  - **letreiros e varais (spec A.6h):** os letreiros de neon dos prédios ganham moldura do Blender (`LetreiroNeon`, texto do
    jogo por cima, 0,1 à frente); o `props.string_lights` vira âncora `VaralLuz` em TODO o mapa, com cabo curvo e
    lâmpadas de vidro, mantendo as cores.
  - **carros voadores:** rotas fixas da zona 4, Folder `SkyRoutes` com pontos fantasmas.
  - **outdoors:** os 4 outdoors de poste da Cidade Neon (`Zone4Decor`, `Billboard*`) viram âncora `Outdoor` do Blender
    (moldura, poste e luzes), com a tela no mesmo lugar; saem da lista de exceções do `test_no_blocky_leftovers`.
- Modify: `WorldLife.luau` (Task 24) ganha a leitura de `Screens` (troca a imagem a cada 3 s), `Hover` (sobe e desce),
  `Sky` (o feixe varre o céu), `Steam` (partículas) e `SkyRoutes` (carros voadores). Se a Task 24 ainda não existir quando
  esta tarefa rodar, esta tarefa cria o `WorldLife.luau` só com esses efeitos e a Task 24 completa o resto.
- Modify: `build_all.py`, `Config.Models`, `AssetIds`
- Test: `test_blender_models.py`, `test_builder.py`:
  - os atributos;
  - as poças sem colisão e sem cintilação;
  - as barraquinhas fora dos caminhos;
  - só a Hitbox colide.

- [ ] **Step 1: Testes.**
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar**, rodar `build_all.py Neon`, enviar os modelos e as telas, e o `models_check.py`.
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/13b_cidade_neon.jpg`: `neon_rua`, `zona4`, `loja_Eletronicos` e uma câmera alta olhando
  a rua.
- [ ] **Step 6: Commit:** "avenida: neon city upgrade (wet asphalt, screens, holograms, searchlights, steam, flying cars, food stalls)".

### Task 22: Dia e noite

**Files:**
- Create: `avenida/src/ReplicatedStorage/Shared/DayCycle.luau` (puro):
  - `DayCycle.ClockAt(t: number, cfg) -> number`: hora do dia a partir do relógio do servidor (`workspace:GetServerTimeNow()`),
    ciclo de `cfg.Length`, `cfg.Day` de dia;
  - `DayCycle.IsNight(clock: number, cfg) -> boolean`.
- Modify: `Config.luau`: `Config.DayCycle = { Length = 720, Day = 480, Sunrise = 6.5, Sunset = 18.5, NightLights = true }`
- Modify: `avenida/src/StarterPlayer/StarterPlayerScripts/ZoneLight.luau`:
  - a `ClockTime` vem do `DayCycle`;
  - a zona continua dando tom, saturação, bloom e névoa;
  - na Cidade Neon a `ClockTime` fica a da zona (fim de tarde).
- Create: `avenida/src/StarterPlayer/StarterPlayerScripts/NightLights.luau`:
  - à noite liga as `PointLight` e `SpotLight` dos postes (`StreetLamp`, `GardenLamp`) e acende as janelas;
  - as janelas ganham o atributo `NightGlow` no gerador e viram `Neon` à noite;
  - de dia apaga.
- Modify: gerador (`decor.street_lamp`, `garden_lamp`, janelas das casas e prédios): luzes começam apagadas, janelas com
  `NightGlow`.
- Test: `avenida/tests/daycycle_spec.luau`; pytest para os atributos.

- [ ] **Step 1: Testes:**
  - `ClockAt` dá dia nos primeiros 480 s e noite nos 240 seguintes, contínuo na volta do ciclo;
  - `IsNight` nas bordas.
  - pytest: toda janela de casa e prédio tem `NightGlow`, e as luzes dos postes começam `Enabled = false`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Fotos** `avenida/art/fase3/14_dia_noite.jpg`: `zona1`, `nobre` e `aereo` de dia e de noite (a prévia aceita
  a hora pela câmera `cam:` ou por uma opção nova `--clock`).
- [ ] **Step 6: Commit:** "avenida: day and night cycle with lamps and windows lighting up".

### Task 23: Sons de cada lugar

**Antes de começar:** quem coordena gera os áudios e mostra o custo em créditos ao dono antes, pelo vidIQ (efeitos sonoros,
música) ou pelo Higgsfield. São 6 laços de 20 a 40 s:
- `praia` (mar e gaivotas);
- `bairro` (rua tranquila, buzina de longe);
- `neon` (música eletrônica baixa);
- `deserto` (vento);
- `nobre` (passarinhos);
- `praca` (chafariz).

Ficam em `avenida/art/sons/*.mp3`. Esta tarefa começa com os arquivos já lá.

**Files:**
- Modify: `tools/roblox_assets.py`: `--kind audio` (`.mp3`/`.ogg`, asset type `Audio`), IDs no `Shared/AssetIds.luau`
  com a chave `som_<nome>`.
- Modify: `Config.luau`: `Config.Ambience = { Volume = 0.35, Fade = 2, Zones = { [0] = "som_praca", "som_bairro", "som_praia", "som_deserto", "som_neon", "som_nobre" } }`
- Create: `avenida/src/StarterPlayer/StarterPlayerScripts/Ambience.luau`:
  - toca em laço o som da zona atual (`ZoneLight.Current()`);
  - troca com fade de `Fade` s;
  - ID vazio = silêncio.
- Test: pytest do `roblox_assets` (audio); spec do Lune do mapa zona → som.

- [ ] **Step 1: Testes.**
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar e enviar os áudios.**
- [ ] **Step 4:** rodar todos os testes e o `game_check.py`. Esperado: 0 falhas.
- [ ] **Step 5: Commit:** "avenida: ambient sound per zone".

### Task 24: Vida no mapa

**Files:**
- Create: `avenida/src/StarterPlayer/StarterPlayerScripts/WorldLife.luau` (ligado pelo `ClientMain`; metade com `LowGfx`):
  - **gaivotas:** 6 na Praia, voando em círculos e subindo e descendo; peças simples ou modelo `Gaivota` do Blender;
  - **chafariz:** jatos de água com `ParticleEmitter` e `Beam` no chafariz da praça, que tem o atributo `Fountain` no gerador;
  - **neon:** letreiros com o atributo `Blink` piscam ou correm, com tempos sorteados;
  - **bandeirinhas e varais de luz:** com o atributo `Sway`, balançam (CFrame em seno);
  - **barcos:** âncoras com `Bob` sobem e descem ±0,15 e inclinam de leve;
  - **marcos (Task 13):** `Spin` gira a peça no rpm dado; `Clock` anda os ponteiros com a hora do `DayCycle`.
- Modify: o gerador marca `Fountain`, `Blink` (letreiros de neon da Cidade Neon e placas de loja com neon) e `Sway`
  (`string_lights`, bandeirinhas).
- Create (opcional): `avenida/art/blender/Gaivota.py` (até 300 triângulos).
- Test: pytest dos atributos; `game_check` sem erro com o cliente fora (o `WorldLife` é do cliente: conferir que
  compila no `selene`).

- [ ] **Step 1: Testes.**
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4:** rodar todos os testes. Esperado: PASSA.
- [ ] **Step 5: Foto** `avenida/art/fase3/15_vida.jpg`: praia com gaivotas e praça com o chafariz (a prévia desenha os
  emissores como pontos).
- [ ] **Step 6: Commit:** "avenida: life on the map (gulls, fountain, blinking neon, swaying flags)".

### Task 25: Portais das zonas brilhando

**Files:**
- Modify: `avenida/builder/decor.py` (`zone_arch`): entre os pilares, uma cortina:
  - peça fina sem colisão, sem toque e sem consulta, `Transparency` 0,6, com uma `Texture` de faixas claras ou um `Beam`;
  - cor da zona (`ZONE_COLORS[n][1]`) e atributo `Portal`.
- Modify: `WorldLife.luau` (Task 24): as cortinas `Portal` ondulam (deslocam a textura e pulsam a transparência).
- Test: `avenida/tests/test_builder.py`: `test_zone_portals`, cada arco com a cortina que não colide.

- [ ] **Step 1:** teste. **Step 2:** FALHA. **Step 3:** implementar. **Step 4:** todos os testes PASSAM.
- [ ] **Step 5: Fotos** `avenida/art/fase3/16_portais.jpg`: `marcos` e `zona1`.
- [ ] **Step 6: Commit:** "avenida: glowing zone portals".

### Task 26: Ferro-Velho e praça em 3D (spec A.9 item 1)

Cada tarefa segue o padrão das anteriores: modelos do Blender com `Pivot` no frame dos blocos de hoje, tabela única para o desenho, o gerador e os testes, envio pelo `roblox_assets.py` e `models_check.py`, só a Hitbox colide, fotos em `avenida/art/fase3/` e commit. O que se mexe é só visual, na tela de cada jogador, pelo `WorldLife` (Task 24), com metade das coisas com `LowGfx`.

- **Modelos:**
  - `FerroVelho`: balcão de sucata, ímã gigante num guindaste, pilha de carros amassados, placa;
  - `Chafariz`: 3 níveis, água em `Glass` com `Alpha_`;
  - `EstatuaMascote`: ladrãozinho de desenho com malote, dourado, personagem original;
  - `CanteiroPraca`.
- **Gerador:** `avenida/builder/world.py` (`build_plaza`, `build_junkshop`). O balcão de compra (as peças e o prompt que o
  `JunkShop`/`Shops` usam hoje) não muda de nome nem de lugar.
  - Atributo `Fountain` no chafariz: a Task 24 põe os jatos.
- O lago e as pedras do lado da praça já saíram na Task 19b.
- **Testes:** os nomes de gameplay do Ferro-Velho continuam (pytest); o `game_check` passa (compra no balcão).
- **Fotos:** `20_praca_ferrovelho.jpg` (`praca`, `spawn` e uma câmera no balcão).

### Task 27: Bases em 3D por completo (spec A.9 item 2)

Cada tarefa segue o padrão das anteriores: modelos do Blender com `Pivot` no frame dos blocos de hoje, tabela única para o desenho, o gerador e os testes, envio pelo `roblox_assets.py` e `models_check.py`, só a Hitbox colide, fotos em `avenida/art/fase3/` e commit. O que se mexe é só visual, na tela de cada jogador, pelo `WorldLife` (Task 24), com metade das coisas com `LowGfx`.

- **Modelos:**
  - `Cerca1` a `Cerca3`: madeira, alambrado e muro, pelo nome que o `PlotBuilder` já troca (`swapModel("Cerca" .. level)`),
    só o enfeite; a colisão e o portão de gameplay continuam como estão;
  - `Farm`: a máquina de dinheiro, com as peças `Rolo` e `Nota` que se mexem (mecanismo da Task 13), mais o atributo
    `Print` (a Task 24 anima as notas saindo);
  - `PlacaDono`: moldura de neon do nome do dono, texto do jogo por cima.
  - `Esteira`: a esteira de velocidade (spec Parte D) só como modelo e lugar na base. A parte D faz funcionar.
- **Linhas do terreno** (spec A.10): faixas pintadas no chão (peças finas, sem colisão nem consulta) em volta de cada base,
  na cor da base, com cantos arredondados. As plantas das bases já vêm da Task 19b.
- **Código:** `avenida/src/ServerScriptService/Game/PlotBuilder.luau`, como na Task 16: a estrutura em blocos fica
  invisível e continua colidindo; o modelo entra sem colisão.
- **Testes:** `plotbuilder_spec` com modelos falsos; o `game_check` (portão, invasão, farm, placa) passa.
- **Fotos:** `21_bases_completas.jpg` (`bases`, `base_perto`, `portao`, `farm`).

### Task 28: Tirolesa e escadas (spec A.9 item 4)

- **Modelos:** `TorreTirolesa` (alto e baixo), `Escada` (de mão, de madeira).
- **Tirolesa:**
  - **Lugar:** uma, do alto de um morro do lado oeste até a areia seca da Praia.
  - **Sistema:** `avenida/src/ServerScriptService/Game/Zipline.luau`, com `Zipline.Ride(player, line)`:
    - prompt "Descer" no topo;
    - o servidor prende o personagem num `AlignPosition` ao longo do cabo, em `Config.Zipline.Time` segundos, e solta na
      areia;
    - recusa quem carrega malote ou está nocauteado, com aviso.
  - **Números:** `Config.Zipline = { Time = 6, Cooldown = 2 }`.
- **Escadas:** `TrussPart` invisível para subir, com o modelo por cima, em 4 telhados (2 casas do Bairro e 2 prédios da
  Cidade Neon). Nenhuma escada nem tirolesa a menos de 40 studs de base ou loja (pytest).
- **Testes:** Lune (tempo e posição ao longo do cabo); `game_check` (`Ride` num personagem falso chega na areia; recusa com
  malote).
- **Fotos:** `22_tirolesa.jpg`.

### Task 29: Céu de desenho (spec A.9 item 5)

- **Imagens:** `avenida/art/ceu/make.py` desenha as 6 faces do céu em 1024 × 1024 (`ceu_ft`, `bk`, `lf`, `rt`, `up`, `dn`):
  - degradê azul de desenho;
  - nuvens fofas brancas com sombra lilás;
  - sem sol desenhado (o sol do Roblox continua).
- **Envio:** ao grupo; IDs no `AssetIds`.
- **Gerador:** objeto `Sky` no `Lighting` com as 6 imagens (sem ID, sem `Sky`: céu padrão).
- O tom do pôr do sol vem do `DayCycle` (Task 22) pela `ColorCorrection`.
- **Testes:** pytest (as 6 imagens, o `Sky` com os 6 IDs).
- **Fotos:** `23_ceu.jpg` (`aereo`, `zona1`, `praia`; a prévia usa as mesmas 6 imagens como fundo).

### Task 30: Clima de cada zona (spec A.9 item 6)

- **Código:** `avenida/src/StarterPlayer/StarterPlayerScripts/Weather.luau` liga os efeitos pela zona do `ZoneLight.Current()`.
  Os emissores ficam numa peça que segue a câmera:
  - folhas (Bairro e Bairro Nobre);
  - poeira (Deserto);
  - neve (Montanha);
  - cinzas (perto do Vulcão);
  - nada na Praia, na Cidade Neon e na praça.
- **Números:** `Config.Weather` (taxa, cor, tamanho por zona; metade com `LowGfx`).
- **Testes:** Lune: o mapa zona → efeito.
- **Fotos:** `24_clima.jpg` (a prévia desenha as partículas como pontos).

### Task 31: Mar mais vivo (spec A.9 item 7)

- **Modelos:** `Peixe`, `Golfinho`.
- **Espuma:** faixa fina sem colisão na linha da água da Praia, com `Texture` de espuma (imagem desenhada por script) e
  atributo `Foam` (vai e volta).
- **`WorldLife`:**
  - peixes saltando em arco em pontos sorteados do mar a cada 5 a 10 s;
  - o golfinho salta a cada 30 a 60 s, longe da areia.
- **Testes:** pytest (espuma sem colisão, na linha da água); Lune (o arco do salto).
- **Fotos:** `25_mar.jpg`.

### Task 32: Rua com mais detalhe (spec A.9 item 8)

- **Modelos:** `Semaforo` (peças `Vermelho`, `Amarelo` e `Verde` com `_Neon`), `PlacaRua` (moldura e haste; nome do jogo
  por cima). Sem `TufoGrama`: o dono mandou tirar a grama (spec A.10).
- **Gerador:**
  - semáforos nas faixas de pedestre, com atributo `Traffic`: a Task 24 troca as cores a cada 6 s, com 2 s de amarelo;
  - placas de rua nas esquinas, com nomes engraçados no `Locale` (PT e EN; por exemplo "Rua do Pastel" e
    "Av. do Malote");
  - **casinhas do bairro** (spec A.10) alinhadas de frente para a rua, cada uma com uma ruazinha de pedra (peças sem
    colisão, no nível do chão) da calçada até a porta.
- **Orçamento:** tudo dentro do orçamento de triângulos (R-A14).
- **Testes:** pytest.
- **Fotos:** `26_rua_detalhe.jpg`.

### Task 33: Zonas em obras caprichadas (spec A.9 item 9)

- **Modelos:** `Guindaste`, `Tapume` (moldura; a arte é uma imagem desenhada por script com o nome e um desenho simples de
  cada zona que vem), `Operario` (corpo de bloco arredondado com capacete e colete, parado).
- **Gerador:** `world.construction`, `crane` e `soon_sign` viram âncoras; as artes entram no `AssetIds`.
- **Cones e cavaletes** da barreira das obras (`BarrierCones`) viram âncoras `Cone` e `Cavalete`; saem da lista de exceções
  do `test_no_blocky_leftovers`.
- **Testes:** pytest.
- **Fotos:** `27_obras.jpg` (`obras` e `aereo`).

### Task 34: Pedestres nas calçadas

**Files:**
- Modify: `avenida/builder/world.py` (Folder `Workspace.Map.Walkways` com peças fantasmas `Lane`, atributo `Zone`: 0 para a
  praça, 1 a 5 nas zonas)
- Create: `avenida/src/ReplicatedStorage/Shared/WalkPlan.luau` (puro)
- Create: `avenida/src/ServerScriptService/Game/PedestrianBodies.luau` (entra na `SYSTEMS` depois de `"Guards"`)
- Create: `avenida/src/StarterPlayer/StarterPlayerScripts/Pedestrians.luau` (ligado pelo `ClientMain`)
- Modify: `Config.luau`: `Config.Pedestrians = { PerPlayer = 12, LowGfx = 6, Outfits = 8, Speed = { 4, 6.5 }, Pause = { 1, 3 }, FleeRadius = 60, FleeTime = 6, FleeSpeed = 14 }`
- Test: `avenida/tests/walkplan_spec.luau`, `avenida/tests/test_builder.py`

**Interfaces:**
- **Lane** no `.rbxlx`: peça fantasma comprida; a pista do pedestre é o segmento do centro dela ao longo do maior lado.
- **`WalkPlan` (puro):**
  - `WalkPlan.Lanes(parts: { { Pos: {number}, Size: {number}, Yaw: number, Zone: number } }) -> { Lane }`, onde
    `Lane = { A = {x, y, z}, B = {x, y, z}, Zone = number }`;
  - `WalkPlan.Near(lanes: { Lane }, zone: number) -> { number }`: índices das pistas da zona, das vizinhas e da praça;
  - `WalkPlan.Spawn(lanes, indices, count: number, seed: number, cfg) -> { Walker }`, onde
    `Walker = { Lane: number, T: number, Dir: number, Speed: number, Wait: number, FleeLeft: number }`;
  - `WalkPlan.Step(w: Walker, lane: Lane, dt: number, rand: (number, number) -> number, cfg) -> (number, number, number, number)`:
    devolve x, y, z e o giro; volta no fim da pista com pausa sorteada em `cfg.Pause`;
  - `WalkPlan.Flee(w: Walker, lane: Lane, fromX: number, fromZ: number, cfg)`: vira para longe do ponto e corre a
    `cfg.FleeSpeed` por `cfg.FleeTime`.
- **`PedestrianBodies.Init()`:**
  - sem bloquear, monta `Config.Pedestrians.Outfits` bonecos R15 pelo mesmo caminho do `GuardBody`
    (`CreateHumanoidModelFromDescription`, com o tempo limite do `GuardLook.BuildTimeout`);
  - pele, camisa e calça variadas, sem bloco reserva;
  - põe em `ReplicatedStorage/PedestrianBodies`, sem scripts, com todas as peças sem colisão, toque nem consulta e o
    `HumanoidRootPart` ancorado.
- **`Pedestrians.Start()` (cliente):**
  - clona até `PerPlayer` (ou `LowGfx` com o atributo `LowGfx` do jogador) nas pistas de `WalkPlan.Near` da zona onde o
    jogador está; troca quando ele muda de zona;
  - move pelo `CFrame` a 30 Hz e toca `Config.Animations.Guard.Walk` no `Animator`;
  - corre ao receber `Remotes.Effect` com o nome `"Siren"` (alvo: a peça `Alarm` da loja) a até `FleeRadius`;
  - sem corpos em 15 s: sem pedestres, em silêncio.

- [ ] **Step 1: `walkplan_spec.luau`:**
  - "pista do pedestre só na calçada": toda `Lane` do lugar gerado (lida com `t.readFile` do `.rbxlx`, como o `plotbuilder_spec`)
    tem os dois pontos com 18 < |z| < 24 nas zonas 1 a 5, ou dentro da praça fora do chafariz e do balcão;
  - `Step` vai e volta entre A e B sem sair do segmento;
  - a pausa respeita `Pause`;
  - `Flee` vira para longe e volta ao normal depois de `FleeTime`;
  - `Spawn` com a mesma semente sai igual;
  - `Near` inclui a zona, as vizinhas e a 0.
- [ ] **Step 2:** `lune run avenida/tests/run`. Esperado: FALHA.
- [ ] **Step 3: Implementar** as pistas no gerador, o `WalkPlan`, o `PedestrianBodies` e o `Pedestrians`. Teste do gerador
  `test_walkways`: pelo menos 2 pistas por zona de 1 a 5 e 2 na praça, todas fantasmas.
- [ ] **Step 4:** rodar todos os testes. Esperado: PASSA. O `game_check.py` confere `ReplicatedStorage/PedestrianBodies` com
  8 bonecos sem colisão depois da espera dos seguranças: 0 falhas.
- [ ] **Step 5: Foto** `avenida/art/fase3/29_pedestres.jpg`: o `render.mjs` desenha um marcador (cápsula colorida com
  a cor da roupa) em cada ponto inicial do `WalkPlan.Spawn` nas vistas `calcada` e `zona1`. O boneco R15 de verdade só
  aparece no jogo; daqui o motor não tira foto.
- [ ] **Step 6: Commit:** "avenida: pedestrians walking the sidewalks (client-side, no collision, flee from alarms)".

### Task 35: Bichinhos (spec A.9 item 3)

Cada tarefa segue o padrão das anteriores: modelos do Blender com `Pivot` no frame dos blocos de hoje, tabela única para o desenho, o gerador e os testes, envio pelo `roblox_assets.py` e `models_check.py`, só a Hitbox colide, fotos em `avenida/art/fase3/` e commit. O que se mexe é só visual, na tela de cada jogador, pelo `WorldLife` (Task 24), com metade das coisas com `LowGfx`.

- **Modelos:** `Pombo`, `Caranguejo`, `Cachorro` e `Gato`, até 600 triângulos.
- **Código:** `avenida/src/StarterPlayer/StarterPlayerScripts/Critters.luau`, ligado pelo `ClientMain`:
  - **pombos:** bandos na praça que bicam o chão e voam para longe quando um jogador chega a 8 studs, voltando depois;
  - **caranguejos:** andam de lado na areia da Praia;
  - **cachorros e gatos:** 1 em cada 4 pedestres da Task 34 anda com um, ao lado;
  - os números ficam em `Config.Critters`.
- **Testes:** Lune: a regra do pombo voar e voltar, e o caranguejo dentro da areia.
- **Fotos:** `28_bichinhos.jpg`.

### Task 36: Fechamento da parte A: conferência, documentos, publicação e fotos

**Files:**
- Modify: `avenida/tools/smoke/game_check.py`: nova linha "trocas", com toda âncora de `Workspace` com modelo enviado
  trocada (`Swapped`) depois do `Models.Init` e do `Swaps.Init`, e dentro das âncoras só a `Hitbox` colidindo.
- Modify: `avenida/LEIA-ME.md`:
  - lista de teste no Studio: árvores sem enganchar, xadrez, carros, lojas por dentro, pedestres;
  - a observação de que, parado no Studio, o mapa mostra os blocos: os modelos entram ao dar Play.
- Modify: `avenida/docs/decisoes-e-pendencias.md` (as decisões desta parte, numeradas depois da R23)

- [ ] **Step 1: Rodar tudo:**
  - os testes da seção Global Constraints;
  - `python3 avenida/tools/smoke/game_check.py`, `guards_check.py`, `terrain_check.py`, `models_check.py` e
    `swaps_check.py`: 0 falhas.
- [ ] **Step 2: Folha final** `avenida/art/fase3/30_parte_a.jpg`, com as 17 vistas do `render.mjs` mais as câmeras das lojas.
- [ ] **Step 3: Publicar:**
  - Open Cloud: converter o `.rbxlx` em `.rbxl` pelo Lune (`roblox.serializePlace`) e mandar um POST em
    `universes/v1/10788648688/places/106982818972766/versions?versionType=Published`;
  - se der "Server is busy": `python3 avenida/tools/pacote/pacote.py` e passar ao dono a linha da barra de comandos.
- [ ] **Step 4: Conferir no ar:** o comparador de scripts da sessão (tamanho de cada `Source` no ar contra o gerado) dá
  iguais, e a versão do lugar subiu.
- [ ] **Step 5: Commit:** "avenida: phase 3 part A closed (checks, docs, publish)".
