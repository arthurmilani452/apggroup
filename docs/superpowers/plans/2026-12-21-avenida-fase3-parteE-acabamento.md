# Avenida do Assalto, fase 3, parte E: acabamento do mapa — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tirar o que ainda está cru no mapa das zonas 1 a 5, da praça e das bases: paredes laterais lisas das lojas, gramado vazio, enfeites de bloco, deserto vazio, placa lisa da praça e sapê do Quiosque. As zonas 6 a 8 continuam "Em breve", mas ficam bonitas de ver.

**Architecture:**
- **O caminho de sempre.** Os modelos novos saem dos scripts do Blender (`avenida/art/blender/*.py`), vão por FBX e Open Cloud do grupo para o `Config.Models`. O gerador (`avenida/builder/*.py`) põe âncoras de troca, com a versão em blocos por baixo.
- **Espalhar.** O gerador espalha com o RNG de semente fixa que ele já usa, então o mapa sai sempre igual.
- **Interiores.** Nada novo entra nos interiores da Joalheria e do Posto, que estão no limite de triângulos.

**Tech Stack:** Blender 5.x (`bpy`), Python 3 (o gerador), Luau (só se um efeito precisar), Pillow, three.js e Playwright (prévia e folhas), Lune, pytest, selene, Open Cloud.

**Spec:** `docs/superpowers/specs/2026-12-21-avenida-acabamento-design.md`. Ele parte da vistoria de 21/12 e da spec da fase 3 (`docs/superpowers/specs/2026-12-16-avenida-fase3-design.md`, seções 4 e 7).

## Global Constraints

- **Celular leve:**
  - as travas que já existem nos testes continuam passando, sem afrouxar nenhuma: `test_part_budget` (até 10.000 peças) e `test_swap_triangle_budget` (até 450.000 triângulos por vista, num raio de 300);
  - cada modelo novo tem até 600 triângulos, e cada árvore até 1.500;
  - se a trava apertar, espalha menos.
- **Nada engancha nem atrapalha:**
  - nenhuma peça nova colide em pista de pedestre (`Workspace.Map.Walkways`), caminho de base, porta, faixa de pedestre ou bueiro;
  - árvore e poste só batem no tronco;
  - enfeite de chão (toalha, tufo, poça, disco) não colide.
- **Modelos do Blender:**
  - nome `<Label>_<RRGGBB>[_<Material>]` com `Pivot`;
  - estatísticas em `art/blender/out/models.json`;
  - envio por `tools/roblox_assets.py upload ... --creator group:869887016 --kind model`;
  - o id vai no `Config.Models`;
  - estilo redondo dos bichinhos, sem quina viva;
  - sem modelo, fica a versão em blocos.
- **Espalhar sempre igual:** o RNG de semente fixa do gerador, como as outras peças. O `test_each_part_draws_from_its_own_seed` continua passando, com cada família nova na sua semente.
- **Zonas 6 a 8:** continuam fechadas ("Em breve"). Nada novo lá que pareça loja ou dê para roubar.
- **Testes que têm de passar ao fim de cada tarefa:**
  - `~/.local/bin/lune run avenida/tests/run`;
  - `python3 -m pytest -q avenida`;
  - `selene avenida/src` (da raiz);
  - `python3 avenida/builder/build.py`;
  - `python3 avenida/tools/smoke/models_check.py`, com os modelos novos;
  - `python3 avenida/tools/smoke/swaps_check.py`.
- **Commits:** na branch `claude/awesome-tesla-ey147e` (ou na `trilha-blender`, quando a tarefa rodar na segunda frente), com o lugar refeito, terminando com:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01Pqt9fzfRJgc5dxSdMgNt2X
  ```
- **Fotos para o dono:**
  - toda tarefa termina com uma folha "antes e depois" em `avenida/art/fase3/`, pelo `avenida/tools/preview/folhas_fase3.py`;
  - a folha é uma entrada nova; o `DESENHOS["chave"] = fn` é estendido, nunca trocado;
  - quadros posados levam "Posado*";
  - as legendas ficam em português simples, sem termo técnico.
- **Nada de publicar** sem o "sim" do dono: a última tarefa pergunta.

## Review Focus

1. **Árvore ou enfeite em cima de pista, caminho de base ou porta.**
   - O boneco tem de passar livre e o pedestre não pode atravessar a árvore.
   - Teste: Task 2, `test_lawn_scatter_keeps_paths_clear`; Task 3, `test_props_keep_lanes_clear`.
2. **Uma vista que estoura a trava de triângulos** com tudo novo junto, principalmente a da praça, que vê as bases.
   - Teste: o `test_swap_triangle_budget` de hoje roda ao fim de cada tarefa e não pode afrouxar.
3. **Detalhe de parede atravessando a porta dos fundos, a vitrine ou a parede do vizinho.**
   - Teste: Task 1, `test_wall_details_clear_doors_and_windows`.
4. **Modelo que não carrega.**
   - A versão em blocos aparece no lugar e nada some.
   - Teste: o `swaps_check.py` ao vivo de cada tarefa, mais o caso "sem o modelo" em `test_builder.py` de cada família nova.
5. **Repetição.**
   - Duas árvores iguais, viradas igual e lado a lado, parecem copiadas.
   - Teste: Task 2, `test_lawn_scatter_varies` (tipo, giro e escala variam entre vizinhos).

---

### Task 1: Laterais e fundos das lojas

**Files:**
- Create: `avenida/art/blender/DetalhesParede.py`, com os modelos `JanelaLateral`, `Calha`, `ArCondicionado`, `CaixaLuz` e `Cartaz`.
- Modify:
  - `avenida/art/blender/build_all.py`;
  - `art/blender/out/models.json`;
  - `Shared/Config.luau` (`Config.Models`);
  - `avenida/builder/shops.py`: os detalhes nas paredes de fora de cada loja, na lateral e no fundo.
- Test: `avenida/tests/test_blender_models.py` (os 5 modelos), `avenida/tests/test_wall_details.py`.

**Interfaces:**
- Cada loja ganha, nas paredes de fora, uma pasta `WallDetails` com âncoras de troca (`Model3D` = um dos 5 nomes), presas à parede.

- [ ] **Step 1: Testes que falham.**
  - **Modelos:** os 5 modelos existem no `models.json`, com `Pivot`, até 600 triângulos e sem quina viva.
  - **`test_wall_details.py`, quantidade:** cada uma das 5 lojas tem pelo menos 6 detalhes nas laterais e no fundo, e nenhuma parede de fora passa de 20 studs sem detalhe.
  - **`test_wall_details_clear_doors_and_windows`:** nenhum detalhe cobre a porta da frente, a porta dos fundos (`BackDoor`) ou a vitrine; nenhum passa da parede, entrando no vizinho ou na rua.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** modelar, enviar, pôr no `Config.Models` e espalhar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Foto** `45_lojas_lados.jpg`: antes e depois das laterais da Joalheria, do Quiosque e do Posto. **Commit:** "avenida: details on the shops' side and back walls".

### Task 2: Gramado com mais vida

**Files:**
- Create: os modelos `ArvoreAlta`, `ArvoreFlorida`, `TufoFlores` e `Toco`, em `avenida/art/blender/Natureza.py`.
- Modify: `models.json`, `Config.Models`, `avenida/builder/nature.py` (ou onde o gerador põe as árvores de hoje): espalhar em volta das bases e nos gramados das zonas 1 e 5.
- Test: `avenida/tests/test_lawn_scatter.py`.

- [ ] **Step 1: Testes que falham.**
  - **Modelos:** os 4 modelos existem, com `Pivot` e dentro da trava (árvore até 1.500, os outros até 600).
  - **`test_lawn_scatter_keeps_paths_clear`:**
    - nenhuma peça nova colide a menos de 2 studs de uma pista, de um caminho de base, de um terreno de base (`PlotRadius` e o tamanho do terreno) ou de uma porta;
    - a árvore só tem `Hitbox` no tronco;
    - tufo e toco não colidem.
  - **`test_lawn_scatter_varies`:** entre vizinhos a até 12 studs, o tipo, o giro ou a escala mudam; nenhum par fica igual e alinhado.
  - **Contagem:** os gramados em volta das bases e das zonas 1 e 5 ganham pelo menos uma peça a cada 400 studs² livres. As travas de peças e de triângulos continuam passando.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** modelar, enviar e espalhar com a semente própria da família.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Foto** `46_gramado.jpg`: antes e depois do gramado das bases e das zonas 1 e 5. **Commit:** "avenida: lawns with tall trees, flowering trees, flowers and stumps".

### Task 3: Enfeites de bloco viram modelo

**Files:**
- Create: os modelos `CaixaCorreio`, `Trave`, `Balanco`, `ToalhaPraia`, `BolaMato`, `TelaoNeon` e `PocaLava`. Eles vão no script do Blender que combina com cada um, ou num `Enfeites.py` novo.
- Modify: `models.json`, `Config.Models` e o gerador, para que o lugar de cada enfeite de hoje vire âncora de troca com a versão em blocos por baixo:
  - `decor.py` (`Mailbox`);
  - `props.py` (`tumbleweed`);
  - `beach.py` (toalhas);
  - `structures.py` (o campinho e o balanço do `Parquinho`, se forem peças soltas);
  - `neon.py` / `interiors.py` (telões);
  - `world.py` (`Lava`).
- Test: `avenida/tests/test_props_models.py`.

- [ ] **Step 1: Testes que falham.**
  - **Modelos:** os 7 modelos existem, com `Pivot` e até 600 triângulos.
  - **Âncoras:** cada enfeite de bloco listado vira uma âncora com `Model3D` e com a versão em blocos dentro.
  - **Contagem:** o número de caixas de correio, toalhas, bolas de mato, telões e poças é o mesmo de hoje.
  - **`test_props_keep_lanes_clear`:** nenhum enfeite colide numa pista. Toalha, poça e bola de mato não colidem.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** modelar, enviar e trocar no gerador.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Foto** `47_enfeites.jpg`: antes e depois de cada enfeite. **Commit:** "avenida: mailboxes, goal, swing, towels, tumbleweed, neon screens and lava pools as models".

### Task 4: Deserto, praça e o sapê do Quiosque

**Files:**
- Create: os modelos `Ossada`, `PlacaVelha` e `PosteTorto` (deserto) e `DiscoNascer` (o ponto de nascer, com a estrela do jogo em relevo).
- Modify:
  - o script do `FachadaQuiosque` (e do `QuiosquePraia`, se o sapê for o mesmo): palha em camadas, com reenvio no mesmo id (`roblox_assets.py update`);
  - `models.json`, `Config.Models`;
  - o gerador: espalhar nos vazios da zona 3 e trocar a placa lisa da praça pelo disco.
- Test: `avenida/tests/test_desert_plaza.py`.

- [ ] **Step 1: Testes que falham.**
  - **Modelos:** os 4 modelos existem, com `Pivot` e até 600 triângulos.
  - **Deserto:** a zona 3 ganha pelo menos 12 peças novas fora das pistas, da rua e das lojas.
  - **Praça:** o ponto de nascer da praça é a âncora `DiscoNascer`, que não colide e fica no mesmo lugar da placa de hoje.
  - **Quiosque:** o modelo do Quiosque tem pelo menos 3 camadas de palha, peças com nome `Palha_*`.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** modelar, enviar, reenviar o Quiosque e espalhar.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Foto** `48_deserto_praca.jpg`: antes e depois do deserto, do ponto de nascer e do Quiosque. **Commit:** "avenida: desert details, spawn disc and layered thatch".

### Task 5: Zonas 6 a 8 bonitas sem abrir

**Files:**
- Modify:
  - `avenida/builder/obras.py`: a barreira da zona 5 para a 6 e as praças vazias;
  - `StarterPlayerScripts/WorldLife.luau`, só se o portal tiver luz que pisca.
- Test: `avenida/tests/test_em_breve.py`.

**Interfaces:**
- **O portal:** a barreira vira um portal "Em breve" com arco, letreiro e luzes. O letreiro é texto do jogo com `TextKey`, em PT e EN.
- **As praças das zonas 6 a 8** ganham:
  - canteiros e árvores, com os modelos da Task 2;
  - cerca de obra colorida;
  - as máquinas e os prédios em obra que já existem, arrumados como um canteiro de obra de verdade;
  - as poças de lava da Task 3 na zona 8.

- [ ] **Step 1: Testes que falham.**
  - **Barreira:** continua bloqueando a passagem para a zona 6, do mesmo jeito que hoje.
  - **Ocupação:** cada praça das zonas 6 a 8 tem no máximo 30% do chão sem nada num raio de 20 studs.
  - **Nada para roubar:** nenhuma loja, item ou prompt nas zonas 6 a 8.
  - **Letreiro:** a chave dele existe em PT e EN.
- [ ] **Step 2:** rodar. Esperado: FALHA.
- [ ] **Step 3:** montar o portal e preencher as praças.
- [ ] **Step 4:** rodar os comandos dos Global Constraints.
- [ ] **Step 5: Foto** `49_em_breve.jpg`: antes e depois das zonas 6 a 8, vistas da zona 5 e de cima. **Commit:** "avenida: the 'coming soon' zones look finished".

### Task 6: Fechamento do acabamento

**Files:**
- Modify:
  - `avenida/LEIA-ME.md`: a lista de teste no jogo, com o que mudou e a conferência no celular com "gráficos baixos";
  - `avenida/docs/decisoes-e-pendencias.md`;
  - o `folhas_fase3.py` e o `album_fase3.pdf`, com as páginas da parte E.

- [ ] **Step 1:** rodar os comandos dos Global Constraints, mais o `game_check.py`, o `guards_check.py` e o `terrain_check.py`, todos com 0 falhas.
- [ ] **Step 2:** fazer a folha final `50_acabamento.jpg` e o álbum; mandar ao dono.
- [ ] **Step 3:** perguntar ao dono se pode publicar. Com o "sim", publicar como nas partes anteriores e conferir no ar.
- [ ] **Step 4: Commit:** "avenida: map finishing closed (checks, docs, photos)".
