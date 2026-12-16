# Prévia do mapa (three.js)

Tira fotos do mapa gerado sem abrir o Studio, para julgar o visual (Task 20). Não é o Roblox: é uma
aproximação com as mesmas peças, cores, materiais (aspereza por material, Neon brilhando, Glass
translúcido), sol e névoa do `Config.Lighting` e, em cada zona, a luz daquela zona (`Config.Zones[i].Light`).

## Uso

A partir de `/home/user/apggroup`:

Precisa do Lune (`~/.local/bin/lune`) para o chão de terreno.

```sh
cd avenida/tools/preview && npm install && cd -     # uma vez (só o three)
python3 avenida/builder/build.py
python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json
node avenida/tools/preview/render.mjs /tmp/m.json avenida/tools/preview/out/depois
python3 avenida/tools/preview/sheet.py avenida/tools/preview/out/depois avenida/art/preview_depois.jpg
```

`render.mjs` grava 12 imagens de 1280 × 720: `spawn`, `praca`, `bases`, `base_perto`, `zona1`, `zona2`, `praia`
(da areia olhando o mar), `zona3` … `zona5`, `obras` e `aereo`. Quase todas na altura do jogador (5 a 11 studs),
menos `aereo`. Para outras câmeras, passe os nomes no fim: `loja_<Id>` (a fachada de cada estabelecimento de
perto), `topo_<Id>` (a fachada vista de um pouco mais alto, com o que tem no telhado) e `topo_oeste` (a praça e
as bases vistas de cima, para conferir o chão de terreno), por exemplo
`node avenida/tools/preview/render.mjs /tmp/m.json /tmp/lojas loja_Pastelaria topo_Joalheria`.

Para comparar com uma versão antiga: `git show <commit>:avenida/place/AvenidaDoAssalto.rbxlx > /tmp/antes.rbxlx`
e rode o export e o render nela (`out/antes`).

## Arquivos

- `export.py`: lê o `.rbxlx` e escreve o JSON (peças visíveis, PointLights ligadas, textos de SurfaceGui,
  `Lighting`, a luz de cada zona lida do `Config` embutido, pontos de referência para as câmeras e o chão de
  terreno). O chão sai do mesmo plano que o servidor monta: o `TerrainPlan` e o `Config` **embutidos no lugar**
  rodam no Lune (`terrain.luau`). O chão reserva (`FallbackGround`, atributo `EditOnly`) fica de fora, porque o
  servidor apaga quando monta o terreno.
- `terrain.luau` (Lune): `lune run terrain.luau <Config.luau> <TerrainPlan.luau> <saída.json>` escreve o terreno
  visto de cima (colunas de 4 studs: superfície do sólido, material, superfície da água) e as cores do
  `Config.Terrain`. As alturas já são as que aparecem no Roblox (o sólido sobe `SurfaceLift`, o cilindro arredonda
  para o voxel; medido num servidor). O pytest usa o mesmo script para conferir que nenhum piso liso fica em cima de
  grama animada. A conferência no motor de verdade é `avenida/tools/smoke/terrain_check.py`.
- `index.html` + `main.js`: a cena (InstancedMesh por forma e material, céu em degradê com nuvens, sol com
  sombra, hemisfério com o `OutdoorAmbient`/`Ambient`, névoa pela `Atmosphere`, bloom só no Neon e o
  `ColorCorrection` pelo CSS do canvas) e as câmeras (`views()`).
- `render.mjs`: sobe um servidor http local (o Chromium não carrega módulos de `file://`), abre a página
  no Chromium do Playwright (WebGL por software) e tira os screenshots.
- `sheet.py`: junta as imagens numa folha de contato JPEG.
- `node_modules/` e `out/` ficam fora do git.

## Limites

- Os terrenos aparecem vazios: casa, cerca, farm e pistões são montados pelo servidor durante o jogo.
- O chão de terreno é uma malha de colunas de 4 studs com a altura média nos cantos (o Roblox também arredonda
  os degraus entre voxels) e a cor do material com um grão de ruído; sem a grama animada, sem as ondas e sem os
  reflexos da água do Roblox (a água fica mais transparente no raso e mais cheia no fundo).
- Sem texturas de material nas peças, sem as nuvens do Terrain e sem a névoa exata da `Atmosphere`; o sol segue a
  `ClockTime` com a `GeographicLatitude` padrão (41,73), nascendo em +X.
