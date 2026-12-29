# Prévia do mapa (three.js)

Tira fotos do mapa gerado sem abrir o Studio, para julgar o visual (Task 20). Não é o Roblox: é uma
aproximação com as mesmas peças, cores, materiais (aspereza por material, Neon brilhando, Glass
translúcido), sol e névoa do `Config.Lighting` e, em cada zona, a luz daquela zona (`Config.Zones[i].Light`).

## Uso

A partir de `/home/user/apggroup`:

Precisa do Lune (`~/.local/bin/lune`) para o chão de terreno e para as bases.

```sh
cd avenida/tools/preview && npm install && cd -     # uma vez (só o three)
python3 avenida/builder/build.py
python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json
node avenida/tools/preview/render.mjs /tmp/m.json avenida/tools/preview/out/depois
python3 avenida/tools/preview/sheet.py avenida/tools/preview/out/depois avenida/art/preview_depois.jpg
```

`render.mjs` grava 17 imagens de 1280 × 720: `spawn` (do terreno 1, o Barraco sem cerca), `praca`, `bases`,
`base_perto`, `zona1`, `calcada` (a calçada da zona 1), `zona2`, `praia` (de cima da água, olhando a areia e a
roda-gigante), `zona3`, `deserto` (o posto com a cobertura e a placa alta), `zona4`, `neon_rua` (a rua de neon), `zona5`,
`nobre` (as mansões e o obelisco), `obras`, `aereo` e `marcos` (os marcos das zonas em fila, de meia altura). Quase
todas na altura do jogador (5 a 11 studs), menos `aereo` e `marcos`. A folha de contato da Task 25 junta essas 17 e
`topo_oeste`. Qualquer outro ponto de vista: `cam:x,y,z:alvoX,alvoY,alvoZ[:zona]` (a zona escolhe a luz). Para outras câmeras, passe os nomes no fim: `loja_<Id>` (a fachada de cada estabelecimento de
perto), `topo_<Id>` (a fachada vista de um pouco mais alto, com o que tem no telhado) e `topo_oeste` (a praça e
as bases vistas de cima, para conferir o chão de terreno), por exemplo
`node avenida/tools/preview/render.mjs /tmp/m.json /tmp/lojas loja_Pastelaria topo_Joalheria`.
A porta da frente de cada loja (Task 19) sai fechada; `--portas <Id>=<estado>,...` abre a de cada loja pedida, `aberta`
(para dentro) ou `fora` (aberta para fora), por exemplo
`node avenida/tools/preview/render.mjs /tmp/m.json /tmp/portas --portas Joalheria=aberta,Posto=fora loja_Pastelaria loja_Joalheria loja_Posto`
(cada folha é a âncora `PortaLojaFolha` na dobradiça; o `export.py` dá o giro dela em `swaps[].door`).

A placa FECHADA da porta de cada loja (parte D, Task 1: a peça `FechadoSign`) fica apagada no lugar e só o servidor a acende,
quando a loja fica sem estoque na rodada; o `export.py` a guarda acesa em `closed` (a SurfaceGui desligada fica fora da foto,
como no Roblox) e `--fechada=<Id>,...` posa essas lojas FECHADAS (a placa e a luz vermelha acesas), por exemplo
`node avenida/tools/preview/render.mjs /tmp/m.json /tmp/fechada --fechada=Pastelaria "cam:195,6,4:195,10,24:1"`.

As fotos saem limpas, sem texto (Task 36a); `--debug` escreve o nome da câmera (ou o `cam:...`) no canto de baixo de
cada uma, para achar a câmera depois.

Para comparar com uma versão antiga: `git show <commit>:avenida/place/AvenidaDoAssalto.rbxlx > /tmp/antes.rbxlx`
e rode o export e o render nela (`out/antes`).

### Folhas de fotos para o dono (Task 36a)

`sheet.py` monta a folha no estilo do jogo: fundo azul-marinho em degradê, título e subtítulo (`--titulo`, `--subtitulo`), cada
foto num cartão arredondado com sombra e a legenda embaixo (o número numa bolinha amarela, turquesa ou vermelha; no rótulo,
`Título|descrição` põe uma linha menor embaixo), `--destaque` (a 1ª foto ocupa duas colunas e duas linhas), `--colunas <n>`
(3), `--nota "<título>|<linha>|..."` (um cartão largo depois das fotos) e o rodapé com "Avenida do Assalto · Fase 3" e a data.
Fontes Inter (Inter Display Black no título, Inter SemiBold nas legendas; DejaVu Sans Bold de reserva). JPEG qualidade 93,
1800 px de largura por padrão; `--pdf` grava também o PDF da folha (uma página). `--rotulos` continua igual (a vírgula pode
aparecer no texto). `sheet.py --album <saida.pdf> <folha.jpg> ...` junta as folhas num PDF com uma capa (a lista das folhas,
cada uma com a 1ª foto, o título e o subtítulo que o `sheet.py` grava no comentário do JPEG).

```sh
python3 avenida/tools/preview/sheet.py /tmp/clima avenida/art/fase3/24_clima.jpg --titulo "Clima das zonas" \
  --subtitulo "Cada zona com o seu" --rotulos "zona1=Bairro: folhas caindo,praia=Praia: sem clima,deserto=Deserto: poeira" --pdf
```

`folhas_fase3.py` refaz as folhas da fase 3 das tarefas 29 a 35 (`23_ceu` a `29_pedestres`, com as câmeras, as opções e as
legendas de cada uma) a partir do lugar atual, em `out/fase3/<folha>/`, e o álbum `avenida/art/fase3/album_fase3.pdf`;
`folhas_fase3.py 28_bichinhos` refaz só essa (o álbum junta as que existem), `--sem-fotos` só remonta. O cartão dos modelos
(o semáforo e a placa; os 4 bichinhos) usa a prévia do Blender de cada modelo, renderizada na hora pelo script dele (bpy) numa
pasta de trabalho. A `23_ceu` era "antes e depois": o antes não sai do lugar atual, então ela mostra o céu de agora nas três horas.

### Alarme com cara de filme (parte D, Task 9)

No jogo, a tela de cada jogador (o `Siren` do `StarterPlayerScripts/FX`) pinta de vermelho as luzes da loja com alarme, gira um
farol em cima da peça `Alarm` e mostra a borda vermelha da tela de quem está dentro (`ShopAlarmEdge`). O `export.py` guarda em
`alarms` as luzes de cada loja, a peça `Alarm` (com a luz dela, apagada no lugar) e os números do `Config.FX.Siren` embutido;
`render.mjs --alarme=<Id>[,<Id>]` **posa** o alarme tocando nessas lojas: as luzes da loja na cor do `Tint`, a luz do `Alarm`
acesa e o farol (a cúpula, o espelho e os dois fachos, como o `FX` monta com gráficos bons) parado no ângulo `--giro=<graus>` (35
sem a opção). A borda da tela não sai da prévia: a folha `37_alarme` (`folhas_fase3.py 37_alarme`) a desenha no Pillow por cima
de uma foto de dentro, com os números do `Config.FX.ScreenEdge`.

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/alarme --alarme=Pastelaria --giro=125 --clock=21 "cam:165,8,35:200,6,55:1" "cam:212,29,66:233,25,90:1"
```

### Segurando E com cara de filme (parte D, Task 8)

No jogo, a tela de quem está perto (`StarterPlayerScripts/RobberyFX`) mexe os braços de quem segura E, abre a gaveta do modelo
`Caixa` (que o `Shops` põe no lugar do `Register`), solta as notas da gaveta para a mão e gira um anel em volta do caixa ou do
item. O `export.py` guarda em `robbery` o `Register` de cada loja (e as peças em blocos que o modelo esconde), os `LootSpot` e os
números do `Config` embutido; `render.mjs --caixa=<Id>[,<Id>]` **posa** o segurar no caixa dessas lojas (o modelo com a gaveta
aberta, um boneco de blocos no papel do jogador com os braços na pose do `RobberyRules.ArmPose`, as notas no meio do voo e o anel
aceso até `--progresso=<0 a 1>`, 0,6 sem a opção; com 0, só o modelo com a gaveta fechada) e `--anel=<Id>:<lugar>,...` o anel
em volta de um item, na cor da raridade. A folha `36_caixa` junta essas fotos e um desenho do Pillow de um segurar E inteiro.

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/caixa --caixa=Pastelaria --anel=Pastelaria:3 "cam:186,11,40:195,6.5,50:1" "cam:182,9.5,61:187,4.4,69.5:1"
```

### O gesto de cada botão de segurar (pacote 28)

No jogo, quem está com o dedo num botão faz o gesto daquele lugar na hora em que aperta, sem esperar o servidor, parado ou andando, e os outros o veem fazer
(`StarterPlayerScripts/RobHands`; os desenhos ficam em `Shared/RobGestures`, um por chave de texto do botão, e o que não tem o dele ganha o `Mexe`; o
aviso para a tela dos outros é o `Game/Hands`). A cena do caixa e das vitrines continua no `RobberyFX`: ela toma o lugar do gesto quando o servidor responde.

`gesto.py` fotografa e filma esses gestos com o código do jogo de verdade: o `telamaos.luau` monta uma tela e um servidor de mentira (o relógio, a rede e o
dedo) e o `gesto.luau` anota, quadro a quadro, onde está cada pedaço do corpo e cada peça.

```sh
python3 avenida/tools/preview/gesto.py /tmp/m.json /tmp/gestos cofre 0.3 1.5 2.9 --estudio      # a folha de um lugar (sem --estudio: na cena de verdade)
python3 avenida/tools/preview/gesto.py /tmp/m.json /tmp/gestos --filme=roubo cofre porta malote caixa --antes=90bb03e   # antes e agora, lado a lado
```

Um botão de segurar novo não precisa de nada para funcionar. Para ele ter um gesto só dele: o desenho e a linha dele no `Shared/RobGestures`, e o lugar no
`tests/roubo_gesto_spec.luau`, que passa por todos os botões do jogo e avisa quando aparece um que ele não conhece. `tools/smoke/roubo_check.py --gestos`
repete a conferência num servidor do Roblox, com um R15 de verdade.

### Dia e noite (Task 22)

`render.mjs ... --clock=<hora>` (0 a 24) tira todas as fotos na hora dada, como o ciclo do jogo: o sol e o céu seguem a hora e, de
18,5 às 6,5, é noite: as luzes dos postes (atributo `NightLight`) e as janelas (atributo `NightGlow`, nas peças em blocos e nas
peças `Janela_...` dos modelos) acendem. A Cidade Neon (zona com `FixedClock`) mantém o fim de tarde no céu. Sem a opção, cada zona
usa a hora dela, como antes. De noite aparecem também as poças de luz embaixo dos postes (`NightPool`) e a lua do jogo
(`art/ceu/lua.png`), no caminho medido num servidor do Roblox; `--leve` mostra os gráficos baixos (postes sem luz, poças acesas). As
plaquinhas escritas à mão pedem a fonte: `AVENIDA_HAND_FONT=/caminho/PermanentMarker.ttf` (sem ela, sai a letra comum).

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/dia --clock=14 zona1 nobre aereo
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/noite --clock=23 zona1 nobre aereo
```

### O que cada gráfico desenha

`--grafico=normal`, `leve` ou `maisleve` tira a foto só com o que o celular desenha dali: o jogo normal (sem o miúdo de longe), os
gráficos leves dos Ajustes (300 studs) e o segundo degrau do automático (200). É a mesma regra do jogo (`Shared/CullRules` e
`StarterPlayerScripts/ModelCull`), com a loja inteira sumindo junto da fachada. Sem a opção, o mapa inteiro aparece.

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/leve --grafico=leve zona1 nobre
```

### Céu de desenho (Task 29)

O fundo da prévia é o céu de verdade do jogo: as 6 faces de `avenida/art/ceu` (`make.py`; o render serve a pasta em `/ceu/`), em três
horas como o `DayCycle.SkyPhase` (dia, tarde de 17h30 às 19h30 e de 5h30 às 7h30, noite), por isso `--clock=22` dá o céu azul-marinho.
O sol do Roblox continua (um brilho somado por cima; a imagem não tem sol).

### Vida no mapa (Task 24)

No jogo, a tela de cada jogador (`StarterPlayerScripts/WorldLife`) cria os jatos do chafariz e as gaivotas. O `export.py` lê do
lugar o que o gerador marca (os Attachments `Jato` do chafariz e as peças `Gaivotas`, com os números do `Config.WorldLife`
embutido) em `life`, e o `main.js` desenha uma foto parada: as gotas como pontos e o fio d'água como um tubo, no mesmo arco do
`WorldLifeRules.Jet`, e as gaivotas com as mesmas peças e contas (`GullPlan`, `Gull`, `GullWing`) no instante 6,2 s. O que
pisca, balança e gira (neon, varais, bandeirinhas, barcos, marcos, relógio) não aparece mexendo numa foto.

### Mar mais vivo (Task 31)

A espuma da Praia é uma peça branca meio transparente (Transparency 0,6: a faixa de espuma) com uma `Texture` na face de
cima (a renda). O `export.py` marca a Texture de peça transparente com `part` (a Transparency da peça) e a prévia desenha
essa imagem (`avenida/art/checker/espuma.png`) com o alfa do PNG, depois da água; a Texture de peça opaca (o ladrilho) sai
como antes. No Roblox, não se sabe ao certo se a Texture apaga junto com a peça; a faixa vale de um jeito ou de outro. No jogo a faixa vai e volta; na foto fica parada no lugar. Os peixes e o golfinho, que no jogo a tela faz
saltar de vez em quando (`StarterPlayerScripts/WorldLife`, atributos `Fish` e `Dolphin`), saem do `export.py` em `life.leaps`
(as peças de saltos e os pontos `Salto`) e `life.sea` (os números do `Config.WorldLife.Fish` e `.Dolphin` embutido); o
`main.js` **posa** um cardume (os peixes do `School`, cada um de uma das `Colors`) e um golfinho no meio do salto, no ponto
de cada peça de saltos mais perto do meio dela, indo para +X, com as mesmas contas (`WorldLifeRules.Leap`, `School`,
`LeapSurface`) e os respingos de quando saíram da água. O FBX vem de `art/blender/out` (`Peixe.fbx`, `Golfinho.fbx`).

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/mar "cam:335,4.5,70:352,2.5,150:2" "cam:348.5,2.6,107:348.5,2.2,120:2"
```

### Pedestres (Task 34)

No jogo, a tela de cada jogador (`StarterPlayerScripts/Pedestrians`) põe bonecos R15 de verdade andando nas pistas do mapa (as
peças fantasmas `Lane` da pasta `Map.Walkways`). O `export.py` roda o `WalkPlan` e o `Config` **embutidos no lugar** no Lune
(`pedestrians.luau`) e guarda em `pedestrians` as pistas e, para quem está em cada zona (0 a 5), onde cada pedestre começa (o
`WalkPlan.Spawn`) e as cores da roupa dele. `render.mjs --pedestres[=<zona>]` (1 sem número) desenha um marcador por pedestre
de quem está na zona (a cápsula na cor da camisa, a calça embaixo, a cabeça na cor da pele com o cabelo, virada para onde ele
anda) e as pistas como uma faixa amarela fina no chão; sem a opção, nada muda nas outras fotos.

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/pedestres --pedestres=1 calcada zona1 praca
```

### Rua com mais detalhe (Task 32)

Os semáforos das faixas (âncoras `Semaforo` com o atributo `Traffic`, a fase) saem do `export.py` com `traffic` na troca e os
números do `Config.WorldLife.Traffic` embutido em `life.traffic`; o `main.js` acende só a lâmpada da vez (as mesmas contas do
`WorldLifeRules.TrafficLamp`) e deixa as outras de plástico escuro da cor delas, como a tela do jogo. `render.mjs
--semaforo=<s>` escolhe o instante do ciclo (sem a opção, 0 s: os dois de cada faixa, na mesma fase, no verde; aos 4 s no
amarelo, aos 6 s no vermelho). As placas de rua (`PlacaRua`) têm duas linhas de texto na mesma face (o nome do jogo em cima, o da
rua embaixo): cada `TextLabel` sai no pedaço da face que o `Position` e o `Size` dele pegam.

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/rua --semaforo=8 "cam:196,6,-2:187.5,8.5,-10:1" "cam:52,7.6,16:59.5,7.8,23.45:1"
```

### Bichinhos (Task 35)

No jogo, a tela de cada jogador (`StarterPlayerScripts/Critters`) põe os pombos nos bandos da praça, os caranguejos nos trechos de
areia da Praia (as peças fantasmas `Pombos` e `Areia` da pasta `Map.Critters`) e um cachorro ou um gato com 1 em cada 4 pedestres.
O `export.py` roda o `CritterRules`, o `WalkPlan` e o `Config` **embutidos no lugar** no Lune (`critters.luau`) e guarda em
`critters` uma foto parada: os pombos bicando o chão (o 1º bando subindo, porque um jogador chegou perto dele), os caranguejos na
areia e, para quem está em cada zona, o bicho de cada pedestre que tem um, ao lado dele (no lado da pista com mais espaço, o
atributo `PetSide` da peça `Lane`; perto dos trechos de `PetBlocks` ele espera no lado ou vai atrás do dono). `render.mjs --bichos[=<zona>]` (1 sem número) põe os
FBX do Blender (`Pombo`, `Caranguejo`, `Cachorro`, `Gato`) nesses lugares (as asas do pombo abertas pelo giro do voo, o corpo
inclinado quando bica), o jogador que espantou o bando como uma cápsula azul e os marcadores dos pedestres da zona (as pistas só
com `--pedestres`); sem a opção, nada muda. A folha da Task 35 (`avenida/art/fase3/28_bichinhos.jpg`) sai de câmeras `cam:` de
perto e do `sheet.py --rotulos`; desde a Task 36a, de `folhas_fase3.py 28_bichinhos` (as câmeras e as legendas estão lá).

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/bichos --bichos=1 "cam:-4.5,2.6,-32:0.5,0.6,-38.5:0" "cam:276,2.6,-58:276.5,0.3,-66:2"
```

### Clima das zonas (Task 30)

No jogo, a tela de cada jogador (`StarterPlayerScripts/Weather`) liga partículas que seguem a câmera conforme a zona: folhas (Bairro e
Bairro Nobre), poeira (Deserto), neve (Montanha Nevada) e cinzas (Vulcão); Praia, Cidade Neon, Centro Financeiro e a praça ficam sem.
De noite (`--clock`), o Bairro troca as folhas pelos vagalumes (`Config.Weather.Night`).
O `export.py` roda o `Config` e o `WeatherRules` **embutidos no lugar** no Lune (`weather.luau`) e guarda em `weather` a caixa em
volta da câmera e o efeito de cada zona. `render.mjs --clima` desenha, na zona de cada câmera, as partículas como pontos soltos na
caixa (tantos quanto o emissor tem vivos); sem a opção, nada muda. A folha de contato leva os textos de `sheet.py ... --rotulos`.

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/clima --clima zona1 praia deserto "cam:1290,6,-8:1380,14,8:7" "cam:1500,6,-8:1590,16,8:8"
```

### As bases (Task 22)

O `export.py` monta as 7 bases com o `PlotBuilder` **embutido no lugar** (o mesmo código que o servidor roda,
no Lune, por `plots.luau`), cada terreno num nível: 1 Barraco sem cerca, 2 Casa de Madeira com cerca de madeira,
3 Casa de Tijolo com alambrado, 4 Sobrado com muro e farm 10, 5 a 7 misturados, e o 6 **sendo invadido** (porta
girada, travas recolhidas e portão arrombado, com as contas do `Invasion` e do `GateRules`). `--sem-bases` deixa os terrenos
vazios. Um lugar antigo (outro `PlotBuilder`) também serve: é assim que sai a foto "antes".

```sh
python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/bases bases base_perto casa1 casa2 casa3 casa4 portao cercas farm cofre bases_cima aberta portao_aberto
python3 avenida/tools/preview/sheet.py /tmp/bases avenida/art/bases_depois.jpg
```

Câmeras das bases (só pelo nome): `casa1` … `casa4` (o terreno N com a casa do nível N, de dentro do terreno),
`base_perto` (a porta e as travas do Sobrado, também na lista padrão), `portao` (o portão de grade de fora),
`cercas` (o alambrado e a cerca de madeira), `farm` (as 3 máquinas), `cofre` (de dentro da casa),
`bases_cima` (o terreno 4 do alto), `aberta` e `portao_aberto` (o terreno 6 sendo invadido).

### Modelos do Blender (as âncoras)

Cada Model com o atributo `Model3D` (uma âncora, ver `builder/swap.py`) vira, na prévia, o FBX `avenida/art/blender/out/<Model3D>.fbx`:
o `export.py` lista as âncoras em `swaps` (`name`, `model`, `pos`, `yaw`, `scale` (número, ou `[x, y, z]` por eixo do modelo), `colors`) e marca (índice 20 de cada peça) as
peças que estão dentro do Model; o `main.js` carrega o FBX (`/models/` do `render.mjs`), pinta cada malha pelo nome
(`<Rótulo>_<RRGGBB>[_<Material>]`: `Neon` emissivo, `Glass` translúcido), repinta as malhas `<Rótulo>_...` pelos `Color_<Rótulo>` da âncora e deixa transparentes as dos `Alpha_<Rótulo>` (como o `Swaps`), põe no `pos`, no `yaw` e na escala da âncora e
**esconde as peças em blocos dessa âncora**. A malha `Pivot` não aparece; a origem do FBX é o ponto da âncora. FBX que não
existe: a versão em blocos fica. Como o importador do Roblox, a prévia gira o FBX 180 graus no eixo vertical (o `lowpoly`
exporta os modelos do mapa girados ao contrário, e eles aparecem como foram desenhados).

```sh
node avenida/tools/preview/render.mjs /tmp/m.json /tmp/chk --check-models
```

`--check-models` não tira fotos: imprime, para cada FBX usado, a caixa carregada contra a do `art/blender/out/models.json`
e sai com 1 se algum eixo (min, max ou tamanho) diferir mais de 5% do tamanho (mínimo 0,02 stud), ou se o FBX não carregar.

### A cena de abertura, quadro a quadro

`abertura.py` tira as fotos de estudo do `Config.Opening`: a mesma câmera, os mesmos atores, modelos, fumaça e luzes que o jogo põe em cada
instante (o `abertura.luau` faz as contas com o `OpeningRules` e o `Config` de verdade; o `poses.luau`, as poses do `BodyClips`), em cima do
mapa do `export.py`. Sem nada depois da pasta, saem dois instantes de cada quadro; `7:1.6` é o segundo 1,6 do quadro 7. A hora é a do
`Config.Opening.Clock`; `--hora=` troca.

Os policiais são os do jogo (`Config.Opening.Crew`): o `abertura_elenco.py` monta o corpo de cada um no Blender, uma malha por membro, e o `abertura.luau` põe cada
membro no lugar com a corrida dele (`PoliceClips`) e o ritmo e a piscada da cena (`OpeningRules.Beat` e `Blink`). Com `--elenco=<pasta>` eles ficam guardados de uma
vez para a outra; sem isso, o Blender os faz de novo a cada chamada.

```sh
python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json
python3 avenida/tools/preview/abertura_elenco.py /tmp/elenco
python3 avenida/tools/preview/abertura.py /tmp/m.json /tmp/abertura --elenco=/tmp/elenco --folha=/tmp/abertura.jpg
python3 avenida/tools/preview/abertura.py /tmp/m.json /tmp/empe 7:1.6 --elenco=/tmp/elenco --tamanho=390x844
for p in 1 2 3; do python3 avenida/tools/preview/abertura.py /tmp/m.json /tmp/filme --elenco=/tmp/elenco --filme=20 --parte=$p/3 & done; wait   # a cena inteira
ffmpeg -framerate 20 -i /tmp/filme/%05d.png -pix_fmt yuv420p /tmp/abertura.mp4
```

É estudo de composição: o ladrão é um boneco de peças redondas (no jogo, o próprio avatar de quem joga) e a luz é a da prévia. Por baixo ele usa o `render.mjs --quadros=<arquivo.json>`, que
monta o mapa uma vez só e tira uma foto por quadro (o formato está no `main.js`, em "quadros de cena"). A prova no motor é o
`avenida/tools/smoke/entrada_check.py --cena`.

### A obra do próximo nível

`andaime.py` põe a obra no alto da base de cada terreno, na etapa pedida (de 0 a 6), com as contas do `Shared/ScaffoldRules`. Cada par é nível:etapa do terreno 1,
2, 3... `--pecas` mostra o plano B (`Shared/ScaffoldLook`), sem os modelos do Blender.

```sh
python3 avenida/tools/preview/andaime.py /tmp/obra 3:1,8:3,16:6,26:3 praca1 praca3 perto4      # da praça, e o alto de perto
python3 avenida/tools/preview/andaime.py /tmp/obra 3:1,8:6 porta2 quintal2 coroa2 --pecas       # o palete do lado da porta; a coroa em cima da obra
```

### O portão da base

`portao.py` desenha o portão abrindo, fechando e sendo arrombado: a tela de verdade (`GateFX`, com as pessoas e o relógio de mentira do
`telaportao.luau`, o mesmo do `portao_tela_spec`) diz o ângulo de cada folha e onde está o cadeado.

```sh
python3 avenida/tools/preview/portao.py /tmp/m.json /tmp/portao                    # fechado, abrindo, aberto e arrombado, nos três cercados
python3 avenida/tools/preview/portao.py /tmp/m.json /tmp/portao --filme --fps=20    # o filme, com os sons do jogo
```

A prova no motor é o `avenida/tools/smoke/portao_check.py`.

### As armas na mão

`golpes.py` tira as fotos e faz o filme de estudo dos golpes: sacar, os golpes A, B e C e o nocaute de cada arma, num policial, na Praia. O
`armas.luau` faz as contas com o `WeaponMoves` e o `HitShow` de verdade (as mesmas poses, luas, estrelas e poeiras que o jogo desenha) e mistura as
camadas como o `BodyAnim`; a arma e as peças são as do Blender (`art/blender/out`).

```sh
python3 avenida/tools/preview/golpes.py /tmp/m.json /tmp/armas --folha                      # armas.jpg: hoje x novo, uma linha por arma
python3 avenida/tools/preview/golpes.py /tmp/m.json /tmp/armas --filme                      # armas.mp4: de lado e na câmera de quem joga, com os sons do jogo
python3 avenida/tools/preview/golpes.py /tmp/m.json /tmp/armas --fotos Chinelo              # os quadros de uma arma
python3 avenida/tools/preview/golpes.py /tmp/m.json /tmp/armas --instantes=A-0.02,C+0.03T,K+0.4 Soco  # segundos em volta da pancada; T = por trás
python3 avenida/tools/preview/golpes.py /tmp/m.json /tmp/armas --pecas                      # as peças do golpe, uma por uma
```

`--fundo=<pasta>` guarda as fotos do mapa atrás de cada tomada: na segunda vez só os bonecos são desenhados (`render.mjs --atores`). Os movimentos
nascem no Blender (`art/blender/Golpes.py` escreve o `Shared/WeaponClips.luau`). É estudo: o boneco é de blocos. A prova no motor é o
`avenida/tools/smoke/armas_check.py`.

## Arquivos

- `export.py`: lê o `.rbxlx` e escreve o JSON (peças visíveis, PointLights ligadas, textos de SurfaceGui,
  `Lighting`, a luz de cada zona lida do `Config` embutido, pontos de referência para as câmeras e o chão de
  terreno). O chão sai do mesmo plano que o servidor monta: o `TerrainPlan` e o `Config` **embutidos no lugar**
  rodam no Lune (`terrain.luau`). O chão reserva (`FallbackGround`, atributo `EditOnly`) fica de fora, porque o
  servidor apaga quando monta o terreno.
- `plots.luau` (Lune): `lune run plots.luau <lugar.rbxlx> <saída.json> [<pasta dos FBX>]` monta as bases com o
  `PlotBuilder` e o `Config` embutidos no lugar e escreve as peças e luzes no formato do `export.py` (o `export.py` chama
  sozinho, com `art/blender/out`). Cada `Casa<n>.fbx` que existir entra como modelo de mentira em `Models3D`: a base sai
  como no jogo com a casa do Blender (estrutura em blocos quase invisível, luzes da planta) e o JSON ganha `swaps` com a
  casa no frame da âncora Door, que a prévia põe como as outras âncoras. Task 27: o mesmo com `Cerca1..3`, `Farm` e
  `Esteira` (cada troca no frame em que o `PlotBuilder` pôs o modelo; a
  tela do alambrado e o portão de um terreno invadido o alpha deles). Parte D (Task 6): a tela da esteira (o SurfaceGui
  `TreadmillScreen`, na placa em cima do painel) sai **posada** em português, com a esteira e o nível de cada terreno do
  `LEVELS` (no jogo quem escreve é a tela de cada jogador); cada quadro e texto dela vai para `texts` com `bg`, `radius`,
  `stroke`, `textStroke` e `layer`, que o `main.js` desenha (o quadro arredondado com o contorno, e o texto por cima).
- `plotshim.luau` (Lune): roda o `PlotBuilder` de verdade fora do Roblox (`@lune/roblox` para Instance, CFrame,
  Color3 e Enum; `ReplicatedStorage.Shared` falso que resolve o `require` pelo texto dos módulos; âncoras com
  `WorldPosition`). O teste `avenida/tests/plotbuilder_spec.luau` usa o mesmo shim.
- `pedestrians.luau` (Lune): `lune run pedestrians.luau <lugar.rbxlx> <saída.json>` roda o `WalkPlan` e o `Config` embutidos
  no lugar nas peças `Lane` do `Map.Walkways` e escreve as pistas e onde começam os pedestres de quem está em cada zona (o
  `export.py` chama sozinho; lugar sem `WalkPlan`: sem pedestres).
- `critters.luau` (Lune): `lune run critters.luau <lugar.rbxlx> <saída.json>` roda o `CritterRules`, o `WalkPlan` e o `Config`
  embutidos no lugar nas peças de `Map.Critters` e nas pistas e escreve onde ficam os pombos, os caranguejos e os bichos dos pedestres
  numa foto parada (o `export.py` chama sozinho; lugar sem `CritterRules`: sem bichinhos).
- `bichos.py` + `bichos.luau`: os sete bichos com juntas (`Config.CritterLook`) no mapa, com as poses do `CritterMoves` do jogo:
  `python3 bichos.py <mapa.json> <pasta> retratos` (cada um de perto), `antes` (o de hoje e o novo no mesmo lugar, com a mesma
  câmera), `filme` (oito quadros do passo, do voo e do salto), `manias` (o que cada um faz além de andar) ou `natal` (de gorro);
  `--so=Pombo,Gato` faz só alguns. O cardume usa o campo `tones` de um modelo da cena (`{ "FF8E1E": "46AAFF" }`), que o `main.js` usa para pintar
  as peças pela cor escrita no nome delas.
- `onca.py` + `onca.luau`: a fera da polícia (`Config.BeastLook`, `art/blender/Onca.py`) no fundo liso, nas poses do `BeastClips` do jogo:
  `python3 avenida/tools/preview/onca.py foto.png Run@0.3:75 Fly@0.3:60 --aceso` (clipe@segundo:giro; `--aceso` = viu o ladrão). A tropa nova
  sai pelo `ladroes.py --turma=tropa --patente=Rua|Tropa|Elite [--aceso]`.
- `weather.luau` (Lune): `lune run weather.luau <Config.luau> <WeatherRules.luau> <saída.json>` escreve a caixa e o efeito de cada zona com clima
  (o `export.py` chama sozinho).
- `terrain.luau` (Lune): `lune run terrain.luau <Config.luau> <TerrainPlan.luau> <saída.json>` escreve o terreno
  visto de cima (colunas de 4 studs: superfície do sólido, material, superfície da água) e as cores do
  `Config.Terrain`. As alturas já são as que aparecem no Roblox (o sólido sobe `SurfaceLift`, o cilindro arredonda
  para o voxel; medido num servidor). O pytest usa o mesmo script para conferir que nenhum piso liso fica em cima de
  grama animada. A conferência no motor de verdade é `avenida/tools/smoke/terrain_check.py`.
- `index.html` + `main.js`: a cena (InstancedMesh por forma e material, céu em degradê com nuvens, sol com
  sombra, hemisfério com o `OutdoorAmbient`/`Ambient`, névoa pela `Atmosphere`, bloom só no Neon e o
  `ColorCorrection` pelo CSS do canvas) e as câmeras (`views()`). O bloom só pega o neon claro (limiar de luminância
  0,15): o neon escuro das janelas acesas da Cidade Neon não brilha, como no Roblox com o `Threshold` 1,6.
- `render.mjs`: sobe um servidor http local (o Chromium não carrega módulos de `file://`), abre a página
  no Chromium do Playwright (WebGL por software) e tira os screenshots.
- `sheet.py`: junta as imagens numa folha de fotos JPEG no estilo do jogo (e o PDF da folha, e o álbum em PDF).
- `folhas_fase3.py`: tira as fotos e monta as folhas `23_ceu` a `29_pedestres` da fase 3 (e as da parte D, como a
  `34_esteira`, a `36_caixa` e a `37_alarme`, com um desenho do Pillow do que só aparece na tela do jogo) e o álbum.
- `guardas.py` + `guardas.luau`: os guardas da casa (os cinco cachorros em cada jeito, a chegada na caixa, os seguranças vestidos, o voo do ladrão pela
  porta e a cena inteira em filme com os sons), pelas mesmas contas do jogo (`DogMoves`, `DogBox`, `KeeperActs`, `TossActs`).
- `telacorre.luau`: a pessoa correndo pela avenida com o mapa de verdade e o `ModelCull` de verdade; conta o que aparece ou some de repente na vista e o
  trabalho do pior quadro (o `corre_tela_spec` usa; aceita o texto de outra versão do script, para comparar antes e depois).
- `telas.luau` + `telacao.luau`: os dublês do Roblox para montar uma tela inteira no Lune (o painel dos guardas) e tirar a árvore dela para a foto.
- `telaabertura.luau`: a cena de abertura de verdade (o `Opening`, o `BodyAnim`, o `ClipCook` e os corpos do servidor) em cima dessas peças de mentira: quem são os
  policiais, onde pisa cada pé e o rosto de quem faz a reserva (é o que o `abertura_spec` confere).
- `node_modules/` e `out/` ficam fora do git.

## Limites

- As bases da prévia são as do `PlotBuilder` com níveis escolhidos (`plots.luau`); no jogo cada uma segue o save do
  dono, e terreno sem dono fica vazio. A porta aberta e as travas recolhidas do terreno 6 são as contas do
  `Invasion` aplicadas na hora da foto (no Roblox, a solda leva os enfeites junto com a porta e a trava).
- O chão de terreno é uma malha de colunas de 4 studs com a altura média nos cantos (o Roblox também arredonda
  os degraus entre voxels) e a cor do material com um grão de ruído; sem a grama animada, sem as ondas e sem os
  reflexos da água do Roblox (a água fica mais transparente no raso e mais cheia no fundo).
- Sem texturas de material nas peças (a `Texture` da face de cima aparece, tingida pelo `Color3`, quando a imagem está
  no `Shared/AssetIds` embutido e em `avenida/art/checker/`: o ladrilho da calçada), sem as nuvens do Terrain e sem a
  névoa exata da `Atmosphere`; o sol segue a `ClockTime` com a `GeographicLatitude` padrão (41,73), nascendo em +X.
