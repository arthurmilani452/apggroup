#!/usr/bin/env python3
"""
As folhas de fotos da fase 3 que vão para o dono (Task 36a), refeitas no estilo do jogo, e o álbum em PDF.

    python3 avenida/tools/preview/folhas_fase3.py                  # todas as folhas e o álbum
    python3 avenida/tools/preview/folhas_fase3.py 28_bichinhos     # só essa folha (o álbum junta as que existem)
    python3 avenida/tools/preview/folhas_fase3.py --sem-fotos ...  # monta com as fotos já tiradas (para mexer só nos textos)

Exporta o lugar atual (avenida/place/AvenidaDoAssalto.rbxlx) e tira as fotos de cada folha com o render.mjs (sem o carimbo
da câmera), nas câmeras das tarefas 29 a 35, em avenida/tools/preview/out/fase3/<folha>/; monta cada folha com o sheet.py
em avenida/art/fase3/<folha>.jpg (o mesmo nome de antes) e junta todas, com uma capa, em avenida/art/fase3/album_fase3.pdf.
O cartão dos modelos (o semáforo e a placa; os 4 bichinhos) usa a prévia do Blender de cada modelo, renderizada na hora com o
script do modelo (precisa do bpy; sem ele, usa a de avenida/art/blender/out, se existir).

A folha 23_ceu era "antes e depois": o antes (as nuvens do código) não sai do lugar atual, então a folha mostra só o céu de
agora, nas três horas.

As folhas da parte D começam na 31_estoque (Task 1): a porta das lojas com estoque e FECHADA. A placa FECHADA só o servidor
acende, então as fotos dela são quadros posados (render.mjs --fechada=<Id>), ditos na legenda.
A 32_relogio (Task 2) mostra o chip do relógio e do estoque no topo da tela: a tela do jogo não sai da prévia 3D, então os
quadros são desenhos do Pillow do chip, nos tamanhos do Config.UI.Stock e nas cores do Config.UI.Colors (uma folha com
"desenhos" em vez de câmeras: a função desenha os quadros 1280 x 720 em vez do render.mjs).
A folha 34_esteira (parte D, Task 6) junta as fotos da esteira de uma base (a tela em cima do painel sai posada pelo
plots.luau: no jogo é a tela de cada jogador que escreve) e um desenho do Pillow do que só aparece na tela do jogo (o aviso do
nível novo e a linha Esteira do painel MINHA BASE), com os textos do Strings.luau e as cores do Config.UI.Colors.

A folha 36_caixa (parte D, Task 8) mostra o segurar E com cara de filme POSADO no caixa da Pastelaria (render.mjs --caixa: a gaveta
aberta, um boneco de blocos no papel do jogador com os braços na pose do RobberyRules.ArmPose, as notas no meio do voo e o anel aceso
até 60%; --progresso=0, a mesma caixa solta) e num item (--anel), e um desenho do Pillow de um segurar E inteiro (os quatro
tchachings, as notas e os braços indo e voltando), com os números do Config.

A folha 37_alarme (parte D, Task 9) mostra o alarme com cara de filme POSADO na Pastelaria (render.mjs --alarme, de noite para a luz
vermelha aparecer, o farol parado num ângulo) e um desenho do Pillow da borda vermelha da tela de quem está dentro da loja, por cima
de uma foto de dentro, com os números do Config.FX.ScreenEdge (no pico do pulso).
A folha 39_postos (parte C, Task 3) mostra a viatura de cada zona com polícia, com o giroflex POSADO aceso (render.mjs --sirene=<1|2>: o
halo e a luz de um dos dois, como o Siren do WorldLife.luau na tela; no jogo eles trocam a cada 0,5 s); o corpo é o de blocos, o modelo
do Blender (Task 7) ainda não chegou.
A folha 40_patrulha (parte C, Task 4) mostra os policiais da zona POSADOS com o boneco de blocos (render.mjs --policia=<zona>[:c]: na
patrulha, ou o primeiro correndo atrás de um carregador, com os contornos vermelho e dourado) e um desenho do Pillow com a velocidade
da polícia e a esteira para fugir de cada zona (Config).
A folha 41_recupera (parte C, Task 5) mostra, em desenhos do Pillow POSADOS (a prévia 3D não tem gente nocauteada), o que acontece
quando a polícia nocauteia quem carrega: o malote do assalto some, o da invasão volta para o cofre de quem foi roubado e o item volta
para a vitrine dele, se ainda for a mesma rodada. Os avisos são os textos do Strings.luau; os valores, os do exemplo.
A folha 43_seguranca (parte C, Task 8) mostra os seguranças com a farda nova como o servidor os monta: o guards_check.py --pose
monta cada um num servidor do Roblox (o GuardBody de verdade, com as peças do Blender em Models3D, e sem elas a roupa de código) e
devolve cada peça no lugar e no tamanho dela; a foto refaz isso no Blender (o corpo do R15 em caixas redondas, as peças da farda
com o Fardas.py), POSADO. O resultado fica em out/fase3/43_seguranca/guardas.json (apague para pedir de novo).
A folha 38_parte_d (parte D, Task 11) resume a parte D: cinco fotos das folhas 31 a 37 (as posadas marcadas com Posado*) e um
desenho do Pillow com uma linha por folha e os números do Config.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
AVENIDA = os.path.join(ROOT, "avenida")
PLACE = os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx")
ART = os.path.join(AVENIDA, "art", "fase3")
BLENDER = os.path.join(AVENIDA, "art", "blender")
WORK = os.path.join(HERE, "out", "fase3")
sys.path.insert(0, HERE)

import sheet  # noqa: E402

ALBUM = os.path.join(ART, "album_fase3.pdf")
SEMAFORO = "cam:199,7,5.5:211,8.8,10.4:1"
PORTA_PASTELARIA = "cam:195,6,4:195,10,24:1"  # a porta da Pastelaria de frente, da calçada (31_estoque)
# Task 9 (o alarme da Pastelaria, posado): de dentro, do farol no telhado e da avenida; ALARME = as opções do render.mjs
ALARME_DENTRO = "cam:165,8,35:200,6,55:1"
ALARME_BORDA = "cam:225,8,40:190,6,60:1"
ALARME_FAROL = "cam:212,29,66:233,25,90:1"
ALARME_RUA = "cam:236,30,-8:214,20,70:1"
ALARME = ["--alarme=Pastelaria", "--giro=125"]
# Task 7 (a cutscene do primeiro roubo, posada): a volta em volta do jogador, que na prévia não existe: o ponto é onde o ladrão fica, de frente
# para o caixa da Pastelaria (o balcão vermelho com o caixa amarelo em cima, em z = 50). Na foto o raio é 7 (no jogo, 12, o que atravessaria
# a parede e o balcão da loja pequena) e a altura 9 (para o caixa caber no quadro), em três instantes da volta; a câmera mira o caixa.
ASSALTO_CENTRO = (195, 0, 43)
ASSALTO_ALVO = (195, 6, 50)
CAIXA_PARADA = ["--caixa=Pastelaria", "--progresso=0"]  # o modelo 3D do Caixa (com teclado e gaveta fechada) no lugar do bloco amarelo


def _assalto_cam(graus):
    import math

    cx, cy, cz = ASSALTO_CENTRO
    a = math.radians(graus)
    return f"cam:{cx + 7 * math.cos(a):.1f},{cy + 9:.1f},{cz + 7 * math.sin(a):.1f}:{ASSALTO_ALVO[0]},{ASSALTO_ALVO[1]},{ASSALTO_ALVO[2]}:1"

# Task 8 (o segurar E no caixa da Pastelaria e no Raro dela, posado): de frente na diagonal, de cima, de lado e o item
CAIXA = "cam:186,11,40:195,6.5,50:1"
CAIXA_CIMA = "cam:195,13.5,43:195,6.5,51:1"
CAIXA_LADO = "cam:183,8.5,46:195,6,48.5:1"
CAIXA_ITEM = "cam:182,9.5,61:187,4.4,69.5:1"

# cada foto: (arquivo, câmera, opções do render.mjs, legenda); "modelos": o cartão das prévias do Blender
FOLHAS = [
    dict(
        nome="23_ceu", titulo="Céu de desenho", destaque=True,
        subtitulo="As seis faces do céu agora são desenhadas, em três horas: dia, fim de tarde e noite. O sol do Roblox "
                  "continua, e as nuvens 3D do terreno ficaram bem mais finas (de 0,5 para 0,15).",
        fotos=[
            ("aereo", "aereo", [], "Vista aérea de dia: azul macio e nuvens brancas com sombra lilás"),
            ("zona1", "zona1", [], "Bairro de dia"),
            ("praia", "praia", [], "Praia de dia, com a roda-gigante"),
            ("tarde", "zona1", ["--clock=18.5"], "Fim de tarde (das 17h30 às 19h30): rosa e lilás"),
            ("neon", "neon_rua", [], "Cidade Neon: sempre no fim de tarde"),
            ("noite", "zona1", ["--clock=22"], "Noite (22 h): azul-marinho e nuvens apagadas"),
        ]),
    dict(
        nome="24_clima", titulo="Clima das zonas",
        subtitulo="Cada zona com o seu: folhas caindo no Bairro e no Bairro Nobre, poeira no Deserto, neve na Montanha "
                  "Nevada e cinzas no Vulcão. A praça, a Praia, a Cidade Neon e o Centro Financeiro ficam sem.",
        fotos=[
            ("bairro", "zona1", ["--clima"], "Bairro: folhas caindo"),
            ("praia", "praia", ["--clima"], "Praia: sem clima"),
            ("deserto", "deserto", ["--clima"], "Deserto: poeira"),
            ("montanha", "cam:1290,6,-8:1380,14,8:7", ["--clima"], "Montanha Nevada: neve"),
            ("vulcao", "cam:1500,6,-8:1590,16,8:8", ["--clima"], "Vulcão: cinzas"),
        ]),
    dict(
        nome="25_mar", titulo="Mar mais vivo", destaque=True,
        subtitulo="Espuma na beira da areia que vai e volta, peixinhos pulando e um golfinho que salta de vez em quando. "
                  "A água continua igual: só entrou o que fica em cima dela.",
        fotos=[
            ("areia", "cam:335,4.5,70:352,2.5,150:2", [], "Da areia: a espuma na beira, os peixes e o golfinho lá longe"),
            ("espuma", "cam:328,5,74:342,-0.6,82:2", [], "A espuma de perto: renda branca na linha da água"),
            ("peixes", "cam:348.5,2.6,107:348.5,2.2,120:2", [], "Peixes saltando em arco: até 3, cada um de uma cor*"),
            ("golfinho", "cam:350,4.6,176:351,4.4,192:2", [], "O golfinho saltando, longe da areia*"),
            ("cima", "cam:420,42,50:335,0,150:2", [], "A Praia de cima: espuma nos dois lados do píer"),
        ],
        nota="O que se mexe no mar"
             "|Espuma: na beira da areia, vai e volta a cada 5,5 s e fica mais branca quando sobe na areia."
             "|Peixes: a cada 5 a 10 s, de 1 a 3 saltam em arco num ponto sorteado do mar, cada um de uma cor."
             "|Golfinho: a cada 30 a 60 s, longe da areia. Respingos quando saem e quando voltam para a água."
             "|Os saltos ficam longe do cabo da tirolesa, do píer e dos barcos."
             "|Só na tela de cada jogador; com gráficos baixos, a espuma fica parada e há metade dos pontos de salto."
             "|* Na foto, os peixes e o golfinho foram posados no meio do salto; no jogo eles pulam de vez em quando."),
    dict(
        nome="26_rua_detalhe", titulo="Rua com mais detalhe",
        subtitulo="Semáforos nas faixas, os dois da faixa sempre na mesma cor (verde 4 s, amarelo 2 s, vermelho 6 s), "
                  "placas de rua com o nome do jogo e o da rua, e as casinhas do Bairro em fileiras, com caminhos de pedra.",
        fotos=[
            ("verde", SEMAFORO, [], "Semáforo da Pastelaria: verde"),
            ("amarelo", SEMAFORO, ["--semaforo=4"], "Aos 4 s: amarelo (por 2 s)"),
            ("vermelho", SEMAFORO, ["--semaforo=8"], "Aos 8 s: vermelho (por 6 s)"),
            ("outro_lado", "cam:196,6,-2:187.5,8.5,-10:1", ["--semaforo=8"], "O do outro lado também: vermelho"),
            ("esquina", "cam:166,7,-14:196,5,-2:1", [], "A esquina: semáforos e placas"),
            ("placa", "cam:52,7.6,16:59.5,7.8,23.45:1", ["--semaforo=8"], "Placa: nome do jogo e Rua do Pastel"),
            ("casinhas", "cam:120,55,-8:160,0,-85:1", [], "Casinhas alinhadas e as ruazinhas"),
            ("carro", "cam:105,9,-6:80,3,-28:1", [], "Carro parado no gramado da frente"),
        ],
        modelos=dict(arquivo="modelos", script="Sinalizacao", nomes=[("Semaforo", "Semáforo"), ("PlacaRua", "Placa de rua")],
                     legenda="Os modelos do Blender: semáforo e placa de rua")),
    dict(
        nome="27_obras", titulo="Obras: as zonas que vêm", destaque=True,
        subtitulo="No fim da zona 5, a barreira EM BREVE mostra a arte das zonas 6, 7 e 8. Atrás dela, cada zona está em "
                  "obra: tapume com a arte da zona, guindaste, andaime, operário e monte de terra.",
        fotos=[
            ("pista", "cam:1019,5,3:1044,4.4,0:5", [], "Da pista da zona 5: as zonas que vêm"),
            ("barreira", "obras", [], "A barreira no fim da zona 5"),
            ("aereo", "aereo", [], "Vista aérea"),
            ("tapume6", "cam:1128,8,-14:1114,6,-44:6", [], "Tapume do Centro Financeiro (zona 6) e o operário"),
            ("tapume7", "cam:1288,7,8:1278,6.5,31.3:7", [], "Tapume da Montanha Nevada (zona 7)"),
            ("tapume8", "cam:1512,8,-20:1500,6.5,-46:8", [], "Tapume do Vulcão (zona 8)"),
            ("andaime", "cam:1072,17,48:1093,11,74:6", [], "Operário no alto do andaime e o monte de terra"),
            ("guindaste", "cam:1318,12,58:1338,9,84:7", [], "Andaime e guindaste com a viga pendurada (zona 7)"),
            ("predio", "cam:1175,22,40:1215,35,95:6", [], "Prédio em obra e guindaste (zona 6)"),
        ]),
    dict(
        nome="28_bichinhos", titulo="Bichinhos", destaque=True,
        subtitulo="Pombos nos bandos da praça, caranguejos na areia da Praia e um cachorro ou um gato com 1 em cada 4 "
                  "pedestres. Só na tela de cada jogador.",
        fotos=[
            ("pombos", "cam:-4.5,2.6,-32:0.5,0.6,-38.5:0", ["--bichos=1"], "Pombos bicando o chão da praça (bandos de 6)"),
            ("voa", "cam:-28,3,9:-38,7.5,0:0", ["--bichos=1"], "Jogador chegou a 8 studs: o bando voa (e volta)"),
            ("caranguejos", "cam:276,2.6,-58:276.5,0.3,-66:2", ["--bichos=1"], "Caranguejos andando de lado na areia da Praia"),
            ("cachorro", "cam:150,3.4,16.5:158,1.3,20.6:1", ["--bichos=1"], "Cachorro ao lado do dono (1 em cada 4 pedestres)"),
            ("gato", "cam:-9.5,3.2,-16:-14.4,1.2,-9:0", ["--bichos=1"], "E o gato ao lado do dono (aqui na praça)"),
        ],
        modelos=dict(arquivo="modelos", script="Bichinhos",
                     nomes=[("Pombo", "Pombo"), ("Caranguejo", "Caranguejo"), ("Cachorro", "Cachorro"), ("Gato", "Gato")],
                     legenda="Os 4 modelos do Blender (até 1.500 triângulos cada)")),
    dict(
        nome="29_pedestres", titulo="Pedestres nas calçadas", destaque=True,
        subtitulo="Gente andando na calçada e na praça, só na tela de cada jogador (sem colisão: não atrapalha ninguém).",
        fotos=[
            ("calcada", "calcada", ["--pedestres=1"], ("Calçada da zona 1|Cada boneco colorido é onde um pedestre começa "
             "(a cor da camisa dele); a faixa amarela no chão é a pista dele.")),
            ("zona1", "zona1", ["--pedestres=1"], ("Zona 1, Bairro|Pedestres nos dois lados da avenida. Ninguém anda na "
             "pista dos carros, dentro da loja ou na água.")),
            ("perto", "cam:58,6.5,25:200,3,18:1", ["--pedestres=1"], ("De perto, na calçada|O pedestre anda do lado da "
             "pista, entre o meio-fio e os postes; bancos, lixeiras e floreiras ficam livres.")),
            ("pastelaria", "cam:150,30,-50:165,0,14:1", ["--pedestres=1"], ("A Pastelaria vista de cima|A pista para antes "
             "da porta da loja: a folha da porta abre para fora e nunca bate em pedestre.")),
            ("praca", "cam:-30,70,70:10,0,0", ["--pedestres=1"], ("A praça|O quadrado em volta do chafariz e o hexágono "
             "de fora, longe do Ferro-Velho, da pilha de carros e do Spawn.")),
        ],
        nota="No jogo"
             "|São bonecos R15 de verdade, com 8 roupas diferentes (camisa, calça, cabelo ou boné), andando e parando um pouco "
             "na ponta da pista. Aqui a prévia mostra um marcador por pedestre."
             "|Quantos: 12 por jogador (6 com gráficos baixos), na zona dele, nas vizinhas e na praça; trocam quando ele muda "
             "de zona."
             "|Alarme: quando toca o alarme de uma loja, quem está a até 60 studs da porta corre para longe por 6 segundos."
             "|Pistas: 26 no mapa, 10 na praça e 3 ou 4 em cada zona de 1 a 5, cortadas longe de postes, móveis, portas e "
             "enfeites."),
    dict(
        nome="30_parte_a", titulo="Parte A: o mapa inteiro", destaque=True,
        subtitulo="As 17 vistas padrão da prévia, com tudo da parte A junto: lojas maiores, modelos redondos, chão em xadrez, "
                  "céu, mar, rua com detalhe, obras e bichinhos. As lojas, uma a uma, estão na folha seguinte.",
        fotos=[
            ("aereo", "aereo", [], "Vista aérea do mapa inteiro"),
            ("spawn", "spawn", [], "Nascimento: o Barraco"),
            ("praca", "praca", [], "A praça com o chafariz"),
            ("bases", "bases", [], "As bases dos jogadores"),
            ("base_perto", "base_perto", [], "Uma base de perto"),
            ("zona1", "zona1", [], "Zona 1: o Bairro"),
            ("calcada", "calcada", [], "A calçada da zona 1"),
            ("zona2", "zona2", [], "Zona 2: a Praia"),
            ("praia", "praia", [], "A Praia vista da água, com a roda-gigante"),
            ("zona3", "zona3", [], "Zona 3: o Deserto"),
            ("deserto", "deserto", [], "O posto do Deserto"),
            ("zona4", "zona4", [], "Zona 4: a Cidade Neon"),
            ("neon_rua", "neon_rua", [], "A rua de neon"),
            ("zona5", "zona5", [], "Zona 5: o Bairro Nobre"),
            ("nobre", "nobre", [], "As mansões e o obelisco"),
            ("obras", "obras", [], "A barreira das zonas que vêm"),
            ("marcos", "marcos", [], "Os marcos das zonas em fila"),
        ]),
    dict(
        nome="30b_parte_a_lojas", titulo="Parte A: as lojas",
        subtitulo="A fachada de cada loja de perto, já maiores e com os modelos redondos, as placas "
                  "e as portas.",
        fotos=[
            ("Pastelaria", "loja_Pastelaria", [], "Pastelaria (zona 1)"),
            ("Quiosque", "loja_Quiosque", [], "Quiosque (zona 2)"),
            ("Posto", "loja_Posto", [], "Posto (zona 3)"),
            ("Eletronicos", "loja_Eletronicos", [], "Eletrônicos (zona 4)"),
            ("Joalheria", "loja_Joalheria", [], "Joalheria (zona 5)"),
        ]),
    dict(
        nome="31_estoque", titulo="Estoque das lojas", destaque=True,
        subtitulo="A cada 5 minutos todas as lojas reabastecem. Cada loja aguenta 3 roubos por rodada, somando todos os "
                  "jogadores; depois do terceiro ela fica FECHADA até a rodada seguinte, com a placa e a luz vermelha na porta.",
        fotos=[
            ("fechada", PORTA_PASTELARIA, ["--fechada=Pastelaria"], ("Pastelaria FECHADA*|Depois do 3º roubo da rodada: a "
             "placa acende na porta, com a luz vermelha, e o botão de assaltar o caixa some.")),
            ("aberta", PORTA_PASTELARIA, [], ("Com estoque|A mesma porta numa rodada com estoque: a placa fica apagada "
             "(invisível).")),
            ("noite", "cam:192,5.5,6:195,9,24:1", ["--fechada=Pastelaria", "--clock=21"], "À noite: a luz vermelha da porta*"),
            ("rua", "loja_Pastelaria", ["--fechada=Pastelaria"], "Da rua: a placa no vão da porta*"),
            ("porta", "cam:203,7,9:195,9,24:1", ["--fechada=Pastelaria", "--portas", "Pastelaria=aberta"],
             "Fechada, a porta ainda abre: os seguranças continuam lá*"),
            ("joalheria", "cam:995,6,4:995,10,24:5", ["--fechada=Joalheria"], "Toda loja tem a sua (aqui, a Joalheria)*"),
        ],
        nota="Como funciona"
             "|Rodada: a cada 5 minutos, no relógio do servidor (um só para todo mundo), todas as lojas voltam a ter 3 roubos."
             "|FECHADA: o 3º roubo de caixa da rodada fecha a loja para todos até a rodada seguinte. Se dois jogadores chegam "
             "no último ao mesmo tempo, só um leva; o outro vê FECHADA e não perde nada."
             "|O \"Reabre\" de hoje continua: quem roubou espera o tempo dele naquela loja, mesmo que ela tenha estoque."
             "|Tutorial: a Pastelaria nunca fecha para quem está no tutorial."
             "|* Quadro posado na prévia: no jogo quem acende a placa é o servidor, quando a loja fica sem estoque. O relógio "
             "no topo da tela vem na próxima tarefa."),
    dict(
        nome="32_relogio", titulo="Relógio e estoque no topo da tela", destaque=True, desenhos="relogio",
        subtitulo="Um chip no topo do meio da tela mostra quando as lojas reabastecem. Dentro de uma zona ele ganha uma "
                  "segunda linha com a loja dela e as bolinhas do estoque; sem estoque vira FECHADA em vermelho.",
        fotos=[
            ("aberta", None, [], ("Dentro da zona 1*|A Pastelaria já levou 1 roubo da rodada: sobram 2 de 3 bolinhas "
             "cheias.")),
            ("fechada", None, [], ("Sem estoque*|O 3º roubo da rodada: as bolinhas viram FECHADA, em vermelho, até o "
             "relógio chegar a 0:00.")),
            ("cheia", None, [], "Rodada nova, loja cheia (zona 2)*"),
            ("praca", None, [], "Na praça só o relógio: nenhuma loja por perto*"),
            ("celular", None, [], "No celular (844 x 390): o chip cabe entre as duas colunas*"),
        ],
        nota="Como funciona"
             "|Relógio: conta até o fim da rodada de 5 minutos do servidor, o mesmo para todo mundo, e atualiza sozinho."
             "|Loja: a da zona onde o jogador está (zonas 1 a 5); some na praça. As bolinhas cheias são os roubos que "
             "sobram; a Pastelaria do tutorial segue sempre aberta."
             "|* Desenho do Pillow do chip do jogo (mesmas medidas e cores do Config.UI), sobre um fundo de cena: não é "
             "uma captura da tela do Roblox."),
    dict(
        nome="34_esteira", titulo="A esteira de verdade na base", destaque=True,
        subtitulo="Correndo na esteira da própria base, a barra enche e cada nível dá +0,2 de velocidade (de 16 até 32, no "
                  "nível 80). A lona roda contra quem corre, e a tela em cima do painel mostra a esteira, o nível e a barra.",
        fotos=[
            ("lona", "cam:-151,5.6,-24:-152,5.2,-15.8:0", [], ("Em cima da lona, olhando o painel|Esteira 3 no nível 12: "
             "velocidade 18,4 e a barra do nível pela metade. Texto da tela posado*")),
            ("base", "cam:-160,8,-30:-152,2.5,-19:0", [], ("A esteira no Sobrado|A tela flutua em cima do painel, virada para "
             "quem corre")),
            ("maximo", "cam:-117,7.2,-101:-123.7,4.8,-89.7:0", [], ("Esteira 5 no nível 80|Barra cheia e velocidade máxima, "
             "32. Texto da tela posado*")),
        ],
        desenho=dict(arquivo="painel", legenda=("Desenho: o aviso e o painel|O aviso de cada nível novo e a linha Esteira do "
                                                "painel MINHA BASE (a esteira 4 por $2.5M)")),
        nota="Como funciona"
             "|Só o dono enche a barra: em cima da própria lona e andando. Outros podem subir nela, mas não ganham nada."
             "|A barra enche 1 por segundo na esteira 1, e 1,5×, 2×, 3× e 4× nas esteiras 2 a 5 (compradas no painel da "
             "base). O nível n pede 30 × 1,08^n: o 1º leva 32 s na esteira 1; os 80 levam umas 53 h na 1 e 13 h na 5."
             "|Cada nível novo dá +0,2 de velocidade na hora, com o aviso \"Velocidade +0,2!\". Quem já tinha comprado "
             "Velocidade continua com a mesma."
             "|A lona roda contra a corrida, na velocidade do dono: ele corre parado. Parou, a lona para."
             "|* Na prévia não há ninguém correndo e o texto da tela foi posado (cada base numa esteira e num nível); no "
             "jogo a tela de cada jogador escreve, no idioma dele."),
    dict(
        nome="33_itens", titulo="Os itens das vitrines, por raridade", destaque=True,
        subtitulo="Os 26 itens das vitrines agora podem ser levados: segurar E tempo certo, ligar o alarme da loja e carregar o item "
                  "nas costas até a base. Quanto mais rara, mais demora e mais vale; o Lendário só aparece em 1 de cada 5 rodadas.",
        fotos=[
            ("pastelaria", "cam:182,9,45:182,3.5,70:1", [], ("Pastelaria|Comum, Raro e Épico lado a lado, cada um com o anel "
             "de luz da cor da raridade (verde, azul, roxo)")),
            ("quiosque", "cam:380,6.5,-44:405,4,-55:2", [], "Quiosque: o Raro com o brilho azul"),
            ("joalheria", "cam:975,6.5,50:1005,4,67:5", [], "Joalheria: as vitrines da loja mais cara"),
            ("lend_pastelaria", "cam:170,6.5,79:162,4.4,87:1", [], ("Lendário da Pastelaria|O Tacho de Ouro, na sala dos fundos, "
             "só aparece na rodada em que sai o sorteio")),
            ("lend_quiosque", "cam:378,7,-60:363,4.6,-69.5:2", [], "Lendário do Quiosque: o Coco Dourado"),
            ("lend_posto", "cam:600,6.5,82:603,4.4,90.4:3", [], "Lendário do Posto: o Galão Dourado"),
            ("lend_eletronicos", "cam:775,7,-77:762,4.6,-86:4", [], "Lendário dos Eletrônicos: o Robô de Ouro"),
            ("lend_joalheria", "cam:1010,7,78:1003,4.6,87:5", [], "Lendário da Joalheria: o Diamante Gigante"),
        ],
        desenho=dict(arquivo="raridades", legenda=("Desenho: as quatro raridades|O brilho, o tempo de segurar e quanto vale "
                                                    "(vezes o dinheiro do caixa da loja)")),
        nota="Como funciona"
             "|Cada item sai uma vez por rodada (a de 5 minutos do relógio do servidor), com estoque próprio: não gasta os 3 "
             "roubos de caixa da loja e não tem o \"Reabre\" de cada jogador. Na rodada seguinte todos voltam."
             "|Segurar E liga o alarme da loja e os seguranças vêm; o item vai nas costas como o malote (mesma velocidade, mesmo "
             "risco de cair) e só vale na entrega na base: Comum x0,5, Raro x1,5, Épico x4 e Lendário x12 do dinheiro do caixa."
             "|Lendário: a cada rodada, cada loja tem 20% de chance de ter o dela na sala dos fundos. Quando sai, o jogo avisa "
             "todo mundo na tela."
             "|Dois jogadores no mesmo item: só o primeiro leva; o outro vê que já foi levado e não perde nada."
             "|O desenho das raridades é do Pillow com os números do Config.Loot; as fotos são da prévia 3D (o brilho do jogo "
             "vem do mesmo anel e da luz da vitrine)."),
    dict(
        nome="35_assalto", titulo="O momento do assalto", destaque=True,
        subtitulo="Quando o malote vai para a mão, a tela grita ASSALTO!, a câmera dá um soco e chovem notas e confete. Na "
                  "primeira vez que você rouba uma loja, a câmera ainda dá uma volta rápida em volta de você.",
        fotos=[
            ("volta0", _assalto_cam(-140), CAIXA_PARADA, ("A volta de câmera: o começo|No jogo o raio é 12 e a altura 5; aqui o raio é 7, para "
             "caber na loja. Sem jogador na prévia. Posado*")),
            ("volta1", _assalto_cam(-90), CAIXA_PARADA, ("A volta, no meio|1,5 s no total, girando 200 graus. Posado*")),
            ("volta2", _assalto_cam(-40), CAIXA_PARADA, ("A volta, no fim|Depois a câmera volta para o jogador. Posado*")),
        ],
        desenho=dict(arquivo="titulo", fundo=("titulo_fundo", ALARME_DENTRO, [*ALARME, "--clock=21"]),
                     legenda=("Desenho: o ASSALTO! na tela|O texto grande, as notas e o confete do efeito Heist, por cima da "
                              "loja com o alarme tocando")),
        nota="Como funciona"
             "|O servidor decide: só depois que o malote saiu (no caixa ou num item da vitrine) ele marca a loja como roubada "
             "por você e avisa a sua tela. A volta de câmera só vale na primeira vez de cada loja, para sempre (fica no save)."
             "|A tela faz o ASSALTO! grande, o soco de câmera (o campo de visão abre e volta) e uma tremida. As notas e o confete "
             "caem no caixa ou no item para quem estiver perto, com o som do assalto; com gráficos baixos, metade das notas e "
             "sem confete. Um modelo Heist na pasta VFX do Studio toca no lugar."
             "|Nenhuma cutscene roda com você perseguido por segurança, nocauteado ou com o alarme de invasão da sua casa; "
             "se um deles começar no meio da volta, ela para sozinha."
             "|* Na prévia não há jogador: a volta foi posada em três instantes, sem o jogador (a câmera gira em volta do ponto onde ele estaria, olhando o caixa) e o "
             "ASSALTO! é um desenho do Pillow, não uma captura da tela do Roblox."),
    dict(
        nome="36_caixa", titulo="Segurando E com cara de filme", destaque=True,
        subtitulo="Enquanto alguém segura E no caixa, quem está perto vê os braços indo e voltando, a gaveta abrir, as notas "
                  "voarem para a mão e um anel girando que enche com o tempo; a cada quarto, tchaching! Nos itens, o anel na cor "
                  "da raridade e o tchaching.",
        fotos=[
            ("aberta", CAIXA, ["--caixa=Pastelaria"], ("No meio do segurar E|A gaveta aberta, as notas voando para a mão e o "
             "anel dourado aceso até 60%. Posado*")),
            ("cima", CAIXA_CIMA, ["--caixa=Pastelaria"], ("De cima|As notas da gaveta subindo para a mão e o anel em volta do "
             "caixa. Posado*")),
            ("lado", CAIXA_LADO, ["--caixa=Pastelaria"], ("De lado|As notas em arco, da gaveta para a mão, e os braços para a "
             "frente. Posado*")),
            ("item", CAIXA_ITEM, ["--anel=Pastelaria:3"], ("Num item|O anel na cor da raridade (o Raro, azul). Posado*")),
            ("solto", CAIXA, ["--caixa=Pastelaria", "--progresso=0"], ("Soltou o E|A gaveta volta para o lugar e o anel some")),
        ],
        desenho=dict(arquivo="tempo", legenda=("Desenho: um segurar E de 3 s|Os quatro tchachings com as notas e os braços "
                                               "indo e voltando, nos números do Config")),
        nota="Como funciona"
             "|Só na tela de cada jogador e só perto (até 90 studs, onde os sons somem): o servidor só diz quem está segurando; "
             "o roubo continua decidido por ele, como antes."
             "|Braços: uma pegada por quarto do tempo (a mão direita e depois a esquerda), até uns 52° para a frente."
             "|Gaveta: abre com o som da gaveta e sai 0,8 do modelo, na escala do caixa (1,6 nas lojas grandes, 1,2 no Quiosque)."
             "|A cada quarto: tchaching! e 8 notas voando da gaveta para a mão (4 com gráficos baixos), com o som das notas. O tempo "
             "vem do botão: 3 a 10 s nos caixas, 1,5 a 6 s nos itens."
             "|Anel: gira e enche com o tempo, dourado no caixa e na cor da raridade nos itens."
             "|Soltou o E, acabou ou trocou de dono: os braços, a gaveta e o anel voltam na hora."
             "|* Na prévia o segurar foi posado: o boneco de blocos faz o papel do jogador, parado no meio de uma pegada; no jogo "
             "tudo se mexe e quem segura é o personagem de cada um."),
    dict(
        nome="37_alarme", titulo="Alarme com cara de filme", destaque=True,
        subtitulo="Quando o alarme de uma loja toca, as luzes dela ficam vermelhas, um farol vermelho gira no telhado e quem "
                  "está lá dentro vê a borda da tela pulsando em vermelho. Tudo volta ao normal quando o alarme acaba.",
        fotos=[
            ("dentro", ALARME_DENTRO, [*ALARME, "--clock=21"], ("Dentro da Pastelaria com o alarme tocando|As luzes da loja "
             "ficam vermelhas pelos 30 s do alarme. Posado*")),
            ("sem_alarme", ALARME_DENTRO, ["--clock=21"], ("A mesma loja sem alarme|No fim, cada luz volta à cor que tinha")),
            ("farol", ALARME_FAROL, [*ALARME, "--clock=21"], ("O farol no telhado|A cúpula vermelha, o espelho girando e os "
             "dois fachos de luz. Posado*")),
            ("farol_dia", ALARME_FAROL, ALARME, ("O farol de dia|Os fachos aparecem menos, a cúpula continua acesa. Posado*")),
            ("rua", ALARME_RUA, [*ALARME, "--clock=21"], ("Da avenida|O farol vermelho em cima da loja. Posado*")),
        ],
        desenho=dict(arquivo="borda", fundo=("borda_fundo", ALARME_BORDA, [*ALARME, "--clock=21"]),
                     legenda=("Desenho: a borda da tela|Só para quem está dentro da loja com alarme: pulsa e some ao sair "
                              "ou quando o alarme acaba")),
        nota="Como funciona"
             "|Só na tela de cada jogador: o servidor liga o alarme (30 s) como antes; nada muda no jogo, só o visual."
             "|Luzes da loja: ficam vermelhas e, no fim, voltam à cor que tinham (até a que outra coisa trocou no meio do "
             "alarme). Quem acende e apaga as luzes de noite continua mandando nelas."
             "|Farol: gira uma volta por segundo, com a luz girando e dois fachos. Com gráficos baixos, só a cúpula e o "
             "espelho, sem luz nem fumaça. Um modelo Siren na pasta VFX do Studio toca no lugar dele."
             "|Borda: conferida 4 vezes por segundo, só nas lojas com alarme; pulsa a cada 0,9 s e, com gráficos baixos, "
             "num pulso calmo de 2,4 s e mais fraca. Não pega toque nem clique, e o HUD fica por cima."
             "|* Na prévia o alarme foi posado: de noite, para a luz vermelha aparecer, e o farol parado num ângulo; no "
             "jogo ele gira, e o alarme toca de dia também."),
    dict(
        nome="38_parte_d", titulo="Parte D: o roubo com cara de filme", destaque=True,
        subtitulo="Resumo da parte D: as lojas têm estoque e fecham, os itens das vitrines podem ser roubados por raridade, o "
                  "assalto ganhou cena de filme (caixa, braços, gaveta, notas, anel, alarme) e a esteira de cada base "
                  "substituiu a melhoria de Velocidade. Tudo com sons.",
        fotos=[
            ("fechada", PORTA_PASTELARIA, ["--fechada=Pastelaria"], ("Loja FECHADA|Sem estoque na rodada: placa e luz vermelha "
             "na porta (folha 31). Posado*")),
            ("lendario", "cam:170,6.5,79:162,4.4,87:1", [], ("Item Lendário na vitrine|Sai em 20% das rodadas e vale 12 vezes o "
             "caixa (folha 33)")),
            ("caixa", CAIXA, ["--caixa=Pastelaria"], ("Segurando E no caixa|Gaveta aberta, notas voando e o anel aceso "
             "(folha 36). Posado*")),
            ("alarme", ALARME_FAROL, [*ALARME, "--clock=21"], ("Alarme com farol|Luzes vermelhas e o farol girando no telhado "
             "(folha 37). Posado*")),
            ("esteira", "cam:-160,8,-30:-152,2.5,-19:0", [], ("Esteira na base|Correndo, a barra enche e a velocidade sobe "
             "(folha 34)")),
        ],
        desenho=dict(arquivo="resumo", legenda=("Desenho: o que a parte D traz|As folhas 31 a 37 e os números do Config")),
        nota="Como funciona"
             "|Estoque (folhas 31 e 32): rodada de 5 minutos, 3 roubos de caixa por loja, depois FECHADA; um relógio no topo da tela "
             "mostra o tempo e o estoque da loja da zona onde você está."
             "|Itens (folha 33): 26 itens nas vitrines, cada um uma vez por rodada, por raridade (Comum, Raro, Épico, Lendário); o "
             "item vai nas costas como o malote e vale na base."
             "|Assalto (folhas 35 a 37): ASSALTO! na tela, soco de câmera, volta de câmera só no primeiro roubo e nunca com segurança "
             "perseguindo (a Pastelaria não bate, então ali a volta toca), braços, gaveta, notas e anel, e o alarme com farol."
             "|Esteira (folha 34): substitui a Velocidade; quem já tinha comprado Velocidade mantém a mesma velocidade."
             "|Sons: sirene em laço, tchaching, gaveta, notas, ASSALTO!, pegar item de cada raridade, Lendário, loja FECHADA, "
             "esteira e nível novo."
             "|* Na prévia não há jogador nem servidor: os quadros marcados com Posado* são montados na prévia 3D e o desenho é "
             "do Pillow, não capturas do Roblox rodando."),
    dict(
        nome="39_postos", titulo="Postos policiais e viaturas",
        subtitulo="Cada zona de 2 a 5 ganha um posto na calçada e uma viatura parada na rua, encostada no meio-fio. O giroflex "
                  "pisca vermelho e azul, a cada meio segundo. A viatura é o modelo redondinho do Blender.",
        fotos=[
            ("zona2", "cam:332,5.5,23:345,3.2,14.9:2", ["--sirene=1"], ("Praia (zona 2)|A viatura junto do meio-fio, com o "
             "giroflex vermelho aceso. Posado*")),
            ("zona3", "cam:532,5.5,-23:545,3.2,-14.9:3", ["--sirene=2"], ("Deserto (zona 3)|O azul aceso: o corpo é azul-escuro e "
             "branco. Posado*")),
            ("zona4", "cam:732,5.5,23:745,3.2,14.9:4", ["--sirene=1"], ("Cidade Neon (zona 4)|A zona é sempre no fim de tarde: o "
             "giroflex vermelho aceso. Posado*")),
            ("zona5", "cam:931,5.5,-23:944.3,3.2,-14.9:5", ["--sirene=2"], ("Bairro Nobre (zona 5)|Uma viatura por zona com "
             "polícia. Posado*")),
            ("noite_vermelho", "cam:334,4.5,20:345,3.4,14.9:2", ["--sirene=1", "--clock=22"], ("À noite, vermelho|A luz de 6 studs "
             "pinta a rua. Posado*")),
            ("noite_azul", "cam:334,4.5,20:345,3.4,14.9:2", ["--sirene=2", "--clock=22"], ("À noite, azul|Meio segundo depois: "
             "o outro giroflex. Posado*")),
            ("posto", "cam:352,8,6:345,0.5,19.5:2", ["--sirene=2"], ("A viatura vista da areia|O posto é uma peça fantasma no chão da calçada, ao lado: não aparece, só marca o ponto da patrulha. Posado*")),
        ],
        nota="Como funciona"
             "|Postos: um por zona de 2 a 5, no meio de uma pista dos pedestres, num trecho livre de porta e poste; a viatura "
             "fica na rua ao lado, sem cobrir nenhuma pista. Nada na zona 1 (a do tutorial) nem na praça."
             "|Giroflex: duas peças de 0,5 stud no teto. A tela de cada jogador pisca um de cada vez (o relógio do servidor, "
             "todos veem o mesmo) com neon e uma luz da cor; com gráficos baixos, só a cor troca, sem luz."
             "|A viatura é o modelo do Blender, trocado no lugar como os carros parados; se ele não carregar, fica por baixo um "
             "corpo de blocos de reserva."
             "|* Na prévia não há jogador: o giroflex foi posado em um dos dois instantes (no jogo troca a cada 0,5 s) e a "
             "viatura é o modelo do Blender, como no jogo."),
    dict(
        nome="40_patrulha", titulo="Policiais patrulhando e perseguindo", destaque=True,
        subtitulo="Policiais a pé andam pelas calçadas das zonas 2 a 5 e correm atrás de quem carrega malote ou item, "
                  "mais rápido a cada zona. Na zona 1 (a do tutorial), na praça e nas bases não tem polícia, e quem ainda "
                  "está no tutorial não é perseguido.",
        fotos=[
            ("praia", "cam:351,5.2,28:344,4.2,19.5:2", ["--policia=2"], ("Praia (zona 2): um policial|Anda de ponta a ponta "
             "do trecho da calçada, com uma pausa em cada ponta. Posado*")),
            ("deserto", "cam:539,5.2,-27:547,4.2,-19.5:3", ["--policia=3"], ("Deserto (zona 3): dois policiais|Cada zona de 3 a 5 "
             "tem dois, um atrás do outro. Posado*")),
            ("persegue_deserto", "cam:552,6,-34:552,3.8,-19.5:3", ["--policia=3:c"], ("Perseguição no Deserto|O contorno "
             "vermelho é de quem persegue, o dourado de quem carrega. Posado*")),
            ("persegue_neon", "cam:752,6,34:752,3.8,19.5:4", ["--policia=4:c"], ("Perseguição na Cidade Neon|Corre a 17 por "
             "segundo, bem mais que quem carrega sem treino. Posado*")),
            ("nobre", "cam:938,5.2,-27:946,4.2,-19.5:5", ["--policia=5"], ("Bairro Nobre (zona 5)|O mais rápido: a 19 por "
             "segundo. Posado*")),
        ],
        desenho=dict(arquivo="tabela", legenda=("Desenho: a velocidade da polícia em cada zona|E a esteira que quem carrega "
                                                "precisa ter para fugir correndo")),
        nota="Como funciona"
             "|Patrulha: cada policial anda de ponta a ponta de um trecho da calçada da zona dele, sem atravessar a rua, parando um pouco em cada ponta."
             " Quando não tem jogador na zona nem nas vizinhas, ficam parados no posto, para não pesar no servidor."
             "|Persegue quem carrega malote ou item até 50 studs de distância; no alarme de uma loja, vai atrás de quem está "
             "segurando o caixa ou o item, e um policial da zona do lado vem ajudar e persegue quem está segurando. Se a porta da loja estiver fechada, ele empurra."
             "|Desiste depois de 15 s sem chegar perto, ou se o alvo entra na praça ou numa base (lá é seguro) ou sai da zona dele."
             " Não persegue quem ainda está no tutorial."
             "|Bate com o cassetete (12 de fôlego, a cada 1,2 s), sem arma de fogo e sem sangue. Se apanhar até a vida acabar, "
             "fica tonto por 20 s, com estrelinhas, e volta inteiro para o posto. Quem bate num policial vira o alvo dele."
             "|Entre um golpe e outro ele não para: continua correndo atrás de quem foge, então quem anda só um pouco mais devagar "
             "acaba nocauteado."
             "|* Na prévia não tem gente andando: os policiais e o carregador são bonecos de blocos posados no meio da corrida, "
             "com a cor da farda, o quepe e o cassetete; as peças 3D da farda (distintivo, rádio, colete) estão nas folhas 42 e 43. "
             "A viatura é o modelo do Blender, como no jogo."),
    dict(
        nome="41_recupera", titulo="A polícia recupera o que foi roubado", destaque=True, desenhos="recupera",
        subtitulo="Quando um policial nocauteia quem está carregando, o que ele levava não cai no chão: o malote do assalto some, "
                  "o dinheiro da invasão volta para o cofre de quem foi roubado e o item volta para a vitrine da loja.",
        fotos=[
            ("assalto", None, [], ("O malote do assalto some|O policial nocauteia, o malote desaparece e o jogador recebe o aviso. "
             "Posado*")),
            ("invasao", None, [], ("O dinheiro da invasão volta para o cofre|Quem foi roubado ganha o aviso com o valor. Posado*")),
            ("vitrine", None, [], ("O item volta para a vitrine|Só se ainda for a mesma rodada da loja. Posado*")),
        ],
        nota="Como funciona"
             "|Só vale para o nocaute dado pela polícia. Se o nocaute for de outro jogador ou de um segurança, o malote cai no "
             "chão por 20 segundos, como sempre."
             "|Malote do assalto: some. Invasão: o dinheiro volta para o cofre de quem foi roubado (o que não couber vai para a "
             "carteira dele). Item: volta para a vitrine, e o policial não deixa nada no chão."
             "|Item e rodada: se a loja já reabasteceu quando o policial pega o item, a vitrine já voltou cheia, então o item só "
             "some. O Lendário que não saiu naquela rodada nunca volta."
             "|* Na prévia não tem gente nocauteada: as cenas são desenhos posados, com os avisos do jogo e valores de exemplo."),
    dict(
        nome="42_fardas", titulo="Fardas novas e a viatura", destaque=True, desenhos="fardas",
        subtitulo="As peças da farda dos seguranças e a viatura da polícia, feitas no Blender: quepe, capacete, coletes, "
                  "distintivo, rádio, cassetete, óculos e ponto para a polícia; chapéu, avental, apito e boia para o pasteleiro "
                  "e o salva-vidas. Tudo redondo, como os bichinhos.",
        fotos=[
            ("fila", None, [], ("Os cinco seguranças com as peças novas|Policial, tropa de choque, agente do FBI, pasteleiro e "
             "salva-vidas, num boneco R15 de desenho. Posado*")),
            ("policial", None, [], ("Policial (Posto e a patrulha)|Quepe com distintivo, distintivo no peito, rádio e "
             "cassetete. Posado*")),
            ("choque", None, [], ("Tropa de choque (Eletrônicos)|Capacete com a viseira escura e o colete preto com "
             "ombreiras. Posado*")),
            ("fbi", None, [], ("Agente do FBI (Joalheria)|Colete azul, óculos escuros e o ponto no ouvido. Posado*")),
            ("pasteleiro", None, [], ("Pasteleiro (Pastelaria)|Chapéu de cozinheiro fofo e o avental cor de pastel. "
             "Posado*")),
            ("salva_vidas", None, [], ("Salva-vidas (Quiosque)|O apito no cordão e a boia nas costas. Posado*")),
            ("viatura", None, [], ("A viatura|Azul-escura e branca, com o brasão, o quebra-mato e o giroflex no teto. "
             "Luzes acesas: posado*")),
            ("viatura_noite", None, [], ("A viatura de noite|O giroflex vermelho e azul, que pisca na tela de cada jogador. "
             "Posado*")),
        ],
        nota="Como funciona"
             "|Cada peça é um modelo do Blender no tamanho de um R15 padrão, com a Pivot no ponto onde ela encosta no membro "
             "(o topo ou o rosto da cabeça, o peito, o pescoço, as costas, a mão direita). A Task 8 solda as peças nos "
             "seguranças e escala cada uma pelo tamanho do membro deles."
             "|As letras POLÍCIA e FBI não estão no colete: são texto do jogo por cima dele (Task 8), em português e em inglês."
             "|Viatura: uma parada no posto policial de cada zona com polícia (2 a 5). As duas luzes do giroflex são peças "
             "próprias, que a tela de cada jogador pisca em vermelho e azul (com luz; com gráficos baixos, só a cor)."
             "|Limites: até 400 triângulos por peça e 1.500 na viatura. Todas as 14 já estão no grupo do jogo (Config.Models)."
             "|* Posado: o boneco R15 de desenho foi montado só para a foto (não é modelo do jogo), as letras do colete foram "
             "postas na foto e as luzes da viatura acesas; no jogo, os seguranças são os R15 de hoje com as peças (Task 8)."),
]


FOLHAS.append(dict(
    nome="43_seguranca", titulo="Seguranças com a farda nova", destaque=True, desenhos="seguranca",
    subtitulo="O policial do Posto (e o da patrulha), a tropa de choque dos Eletrônicos e o agente do FBI da Joalheria vestem "
              "as peças novas, e o pasteleiro e o salva-vidas ganham chapéu, avental, apito e boia. Cada peça fica do tamanho "
              "de quem a veste.",
    fotos=[
        ("fila", None, [], ("Os seis, como o jogo monta|Policial do Posto, tropa de choque, agente do FBI, pasteleiro, "
         "salva-vidas e o policial da patrulha. Posado*")),
        ("policial", None, [], ("Policial (Posto e patrulha)|Farda azul-escura de manga comprida, quepe, distintivo, rádio, "
         "cinto e cassetete. Posado*")),
        ("choque", None, [], ("Tropa de choque (Eletrônicos)|Capacete com viseira, colete preto escrito POLÍCIA e luva "
         "preta. Posado*")),
        ("fbi", None, [], ("Agente do FBI (Joalheria)|Terno preto, colete azul com FBI em amarelo, óculos escuros e "
         "ponto no ouvido. Posado*")),
        ("pasteleiro", None, [], ("Pasteleiro (Pastelaria)|O mais gordinho: o chapéu e o avental crescem com ele. "
         "Posado*")),
        ("salva_vidas", None, [], ("Salva-vidas (Quiosque)|Apito no pescoço e a boia nas costas; a viseira vermelha "
         "continua. Posado*")),
        ("reserva", None, [], ("Se uma peça nova não carregar|Fica a roupa simples de antes no lugar dela: ninguém aparece "
         "sem farda. Posado*")),
        ("ingles", None, [], ("Para quem joga em inglês|O colete diz POLICE; FBI é igual nas duas línguas. Posado*")),
    ],
    nota="Como funciona"
         "|Cada peça nova é presa no corpo do segurança e anda junto com ele: o quepe e o capacete na cabeça, os coletes, o "
         "distintivo, o rádio, o avental, o apito e a boia no peito ou nas costas, e o cassetete na mão direita, com a ponta "
         "para baixo."
         "|Cada peça cresce ou diminui com o corpo de quem a veste: o pasteleiro é mais largo e o agente do FBI é maior, e as "
         "peças deles acompanham, sem sobrar nem flutuar."
         "|As peças não batem em nada e não pesam: o segurança anda, corre e briga como antes."
         "|As letras POLÍCIA e FBI são texto do jogo por cima do colete: aparecem em português ou em inglês, conforme o "
         "jogador."
         "|Se uma peça nova não carregar, aquela parte fica com a roupa simples de antes (boné, distintivo, rádio, colete com "
         "faixa, óculos, chapéu de cozinheiro...)."
         "|* Posado: as fotos são do programa de desenho 3D, não do jogo rodando. As peças e os tamanhos são os que o servidor "
         "do jogo montou de verdade; o corpo foi desenhado com caixas redondas no lugar do boneco do Roblox."),
)

FOLHAS.append(dict(
    nome="44_parte_c", titulo="Parte C: a polícia", destaque=True,
    subtitulo="Resumo da parte C: policiais patrulham as calçadas das zonas 2 a 5 ao lado de uma viatura com o giroflex piscando, "
              "perseguem quem carrega malote ou item e, se nocautearem o carregador, recuperam o que ele levava. Os seguranças "
              "ganharam fardas novas.",
    fotos=[
        ("posto", "cam:332,5.5,23:345,3.2,14.9:2", ["--sirene=1"], ("Posto e viatura|Uma viatura parada por zona de 2 a 5, "
         "na rua ao lado da calçada (folha 39). Posado*")),
        ("noite", "cam:334,4.5,20:345,3.4,14.9:2", ["--sirene=2", "--clock=22"], ("O giroflex de noite|Vermelho e azul, "
         "alternando a cada meio segundo (folha 39). Posado*")),
        ("persegue", None, [], ("Perseguição no Deserto|O contorno vermelho é de quem persegue, o dourado de quem "
         "carrega (folha 40). Posado*")),
        ("recupera", None, [], ("O dinheiro volta para o cofre|Na invasão, a polícia devolve o dinheiro a quem foi roubado "
         "(folha 41). Posado*")),
        ("fardas", None, [], ("Fardas novas|Policial, tropa de choque, agente do FBI, pasteleiro e salva-vidas (folhas 42 e "
         "43). Posado*")),
    ],
    desenho=dict(arquivo="resumo", legenda=("Desenho: o que a parte C traz|As folhas 39 a 43 e os números principais")),
    nota="Como funciona"
         "|Postos (folha 39): um por zona de 2 a 5, com a viatura parada na rua e o giroflex piscando em vermelho e azul. "
         "Nada na zona 1 (a do tutorial), na praça nem nas bases."
         "|Patrulha (folha 40): policiais andam pelas calçadas e correm atrás de quem carrega malote ou item, mais rápido a cada "
         "zona. Para fugir correndo é preciso ter treinado na esteira, e quem está no tutorial não é perseguido. Quando ninguém "
         "está por perto, ficam parados no posto."
         "|Recuperação (folha 41): se um policial nocauteia quem carrega, o malote do assalto some, o dinheiro da invasão volta "
         "para o cofre de quem foi roubado e o item volta para a vitrine (se a rodada da loja for a mesma)."
         "|Fardas (folhas 42 e 43): peças novas de 3D para o policial, a tropa de choque e o agente do FBI, e também chapéu, "
         "avental, apito e boia para o pasteleiro e o salva-vidas."
         "|* Na prévia não tem gente andando nem jogando: as fotos são cenas montadas (posadas) e o desenho é do programa de "
         "imagens, não capturas do Roblox rodando."),
)


def _run(cmd):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)


def _config_ui():
    """As medidas e cores do chip, lidas do Config.luau (a fonte única): (Stock, cores em RGB)."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        text = f.read()
    stock = {k: int(v) for k, v in re.findall(r"(\w+) = (\d+)", re.search(r"\tStock = \{([^}]*)\}", text).group(1))}
    block = re.search(r"Config\.UI = \{\s*Colors = \{(.*?)\n\t\},", text, re.S).group(1)
    cores = {k: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for k, h in re.findall(r'(\w+) = "(#[0-9A-Fa-f]{6})"', block)}
    return stock, cores


def desenhos_relogio(pasta):
    """Os quadros da 32_relogio: o chip desenhado no Pillow, em 1280 x 720 (a escala de referência da tela), sobre um fundo
    de cena (céu em degradê e uma calçada). O texto do chip é o do jogo (Strings.luau, pt)."""
    stock, cor = _config_ui()
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Strings.luau"), encoding="utf-8") as f:
        pt = f.read().split("pt = {", 1)[1].split("\n\ten = {", 1)[0]
    texto = lambda k: re.search(rf'\b{k} = "([^"]*)"', pt).group(1)  # noqa: E731
    pen = sheet._Pen(sheet.find_fonts(), 1)

    def fundo(w, h):
        img = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(img)
        for y in range(h):
            t = y / h
            d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((88, 140, 215), (232, 188, 160))))
        d.rectangle([0, int(h * 0.72), w, h], fill=(86, 92, 110))
        d.rectangle([0, int(h * 0.72), w, int(h * 0.72) + 10], fill=(150, 156, 172))
        for x in range(0, w, 160):
            d.rectangle([x + 20, int(h * 0.55), x + 120, int(h * 0.72)], fill=(70, 84, 120))
        return img

    def chip(img, cx, topo, escala, loja, tempo="4:32"):
        """loja: None (praça) ou (nome, bolinhas ou FECHADA, fechada?)."""
        d = ImageDraw.Draw(img)
        w = stock["W"] * escala
        h = (stock["TimerH"] + stock["Pad"] * 2 + (stock["ShopH"] if loja else 0)) * escala
        x0, y0 = cx - w / 2, topo
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=10 * escala, fill=cor["Painel"], outline=cor["Borda"],
                            width=max(2, int(3 * escala)))
        f1 = pen("label", int(stock["TimerH"] * 0.62 * escala))
        d.text((cx, y0 + (stock["Pad"] + stock["TimerH"] / 2) * escala), texto("HUD_STOCK_TIMER").replace("{time}", tempo),
               font=f1, fill=cor["TextoSuave"], anchor="mm", stroke_width=max(1, int(escala)), stroke_fill=cor["Borda"])
        if loja:
            nome, estoque, fechada = loja
            ym = y0 + (stock["Pad"] + stock["TimerH"] + stock["ShopH"] / 2) * escala
            f2 = pen("label", int(stock["ShopH"] * 0.62 * escala))
            d.text((x0 + 12 * escala, ym), nome, font=f2, fill=cor["Texto"], anchor="lm", stroke_width=max(1, int(escala)),
                   stroke_fill=cor["Borda"])
            d.text((x0 + w - 12 * escala, ym), estoque, font=f2, fill=cor["Vermelho" if fechada else "Dinheiro"],
                   anchor="rm", stroke_width=max(1, int(escala)), stroke_fill=cor["Borda"])

    fecha = texto("SHOP_FECHADA")
    quadros = {
        "aberta": ((1280, 720), 2.0, ("Pastelaria", "●●○", False), "4:32"),
        "fechada": ((1280, 720), 2.0, ("Pastelaria", fecha, True), "1:07"),
        "cheia": ((1280, 720), 2.0, ("Quiosque", "●●●", False), "5:00"),
        "praca": ((1280, 720), 2.0, None, "2:48"),
    }
    os.makedirs(pasta, exist_ok=True)
    for nome, (tam, escala, loja, tempo) in quadros.items():
        img = fundo(*tam)
        chip(img, tam[0] / 2, 58 * escala / 2 + 8, escala, loja, tempo)
        img.save(os.path.join(pasta, f"{nome}.png"))
    # o celular deitado (844 x 390): a tela é redimensionada para 1280 x 720 como as outras; o chip fica na escala mínima
    # (0,55) entre as colunas da esquerda (260) e da direita (170), com a margem da barra do Roblox no topo
    cel = fundo(844, 390)
    esc = 0.55
    chip(cel, 844 / 2, 58 + 8 * esc, esc, ("Pastelaria", "●●○", False))
    d = ImageDraw.Draw(cel)
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        hud = {k: int(v) for k, v in re.findall(r"(\w+) = (\d+)", re.search(r"\tHud = \{([^}]*)\}", f.read()).group(1))}
    m = hud["Margin"]
    d.rounded_rectangle([m, 58 + m, m + hud["ChipW"] * esc, 58 + m + (hud["WalletH"] + hud["IncomeH"]) * esc], radius=6,
                        fill=cor["Painel"], outline=cor["Borda"], width=2)
    d.rounded_rectangle([844 - m - hud["CounterW"] * esc, 58 + m, 844 - m, 58 + m + hud["CounterH"] * esc], radius=6,
                        fill=cor["Painel"], outline=cor["Borda"], width=2)
    d.rectangle([0, 0, 844, 58 * 0.85], fill=(30, 30, 34))  # a barra do Roblox
    cel.resize((1280, 592), Image.LANCZOS).save(os.path.join(pasta, "celular.png"))


DESENHOS = {"relogio": desenhos_relogio}


def tirar_fotos(folha, scene):
    """Uma rodada do render.mjs por conjunto de opções; cada foto copiada para <pasta>/<arquivo>.png."""
    pasta = os.path.join(WORK, folha["nome"])
    if folha.get("desenhos"):  # quadros desenhados no Pillow, sem render.mjs
        DESENHOS[folha["desenhos"]](pasta)
        return
    grupos = {}
    for arquivo, cam, opts, _ in folha["fotos"]:
        if cam is None:  # a foto vem de outro lugar (recorte de outra folha, desenhada em desenho=)
            continue
        grupos.setdefault(tuple(opts), []).append((arquivo, cam))
    fundo = folha.get("desenho", {}).get("fundo")  # a foto embaixo do desenho (a 37_alarme): tirada, mas sem cartão
    if fundo:
        grupos.setdefault(tuple(fundo[2]), []).append((fundo[0], fundo[1]))
    for k, (opts, fotos) in enumerate(grupos.items()):
        cru = os.path.join(pasta, "cru", str(k))
        cams = list(dict.fromkeys(cam for _, cam in fotos))
        _run(["node", os.path.join(HERE, "render.mjs"), scene, cru, *opts, *cams])
        for arquivo, cam in fotos:
            shutil.copyfile(os.path.join(cru, f"{cam}.png"), os.path.join(pasta, f"{arquivo}.png"))


def _previas(script, nomes, pasta):
    """As prévias do Blender (PNG 420 x 420) e os triângulos de cada modelo: renderizadas agora pelo script do modelo, numa
    pasta de trabalho (o art/blender/out fica como está); sem o bpy, as que já existem no art/blender/out."""
    destino = os.path.join(pasta, "blender")
    os.makedirs(destino, exist_ok=True)
    tris = {}
    try:
        sys.path.insert(0, BLENDER)
        import importlib

        import lowpoly

        for row in lowpoly.run(importlib.import_module(script).build, out_dir=destino):
            tris[row["name"]] = row["triangles"]
    except ImportError as e:
        print(f"sem o Blender como módulo ({e}): uso as prévias de avenida/art/blender/out")
        import json

        with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
            tris = {row["name"]: row["triangles"] for row in json.load(f)}
        destino = os.path.join(BLENDER, "out")
    return {nome: (os.path.join(destino, f"{nome}.png"), tris.get(nome)) for nome, _ in nomes}


def cartao_modelos(modelos, pasta):
    """Uma imagem 16:9 com a prévia do Blender de cada modelo num quadro arredondado (cortada perto do modelo), o nome e os
    triângulos: até 2 modelos lado a lado com o texto embaixo; 3 ou 4 numa grade 2 x 2 com o texto ao lado. As letras são
    grandes porque a folha diminui o cartão (1280 px viram uns 540)."""
    previas = _previas(modelos["script"], modelos["nomes"], pasta)
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    n = len(modelos["nomes"])
    f1, f2 = pen("title", 60), pen("sub", 42)

    def quadro(nome, x, y, lado):
        with Image.open(previas[nome][0]) as im:
            m = im.width // 10  # a prévia tem bastante fundo em volta do modelo
            pic = im.convert("RGB").crop((m, m, im.width - m, im.height - m)).resize((lado, lado), Image.LANCZOS)
        img.paste(pic, (x, y), sheet._rounded_mask((lado, lado), 26))

    for i, (nome, rotulo) in enumerate(modelos["nomes"]):
        tris = previas[nome][1]
        if n <= 2:
            lado, gap = 440, 60
            x = (W - (lado * n + gap * (n - 1))) // 2 + i * (lado + gap)
            y = 40
            quadro(nome, x, y, lado)
            draw.text((x + lado / 2, y + lado + 26), rotulo, font=f1, fill=sheet.BRANCO, anchor="ma")
            if tris:
                draw.text((x + lado / 2, y + lado + 26 + f1.size + 16), f"{tris} triângulos", font=f2,
                          fill=sheet.APAGADO, anchor="ma")
        else:
            lado = 290
            cx, cy = 36 + (i % 2) * 622, 46 + (i // 2) * (lado + 38)
            quadro(nome, cx, cy, lado)
            tx, mid = cx + lado + 28, cy + lado / 2
            room = cx + 600 - tx  # até o começo da outra coluna (ou a borda)
            size = 60
            while pen("title", size).getlength(rotulo) > room:
                size -= 2
            draw.text((tx, mid - 6), rotulo, font=pen("title", size), fill=sheet.BRANCO, anchor="ls")
            if tris:
                draw.text((tx, mid + 14), f"{tris}", font=f1, fill=sheet.AMARELO, anchor="lt")
                draw.text((tx, mid + 14 + f1.size + 6), "triângulos", font=f2, fill=sheet.APAGADO, anchor="lt")
    img.save(os.path.join(pasta, f"{modelos['arquivo']}.png"))


def _strings_pt():
    """Os textos em português do Strings.luau (a tabela pt vem antes da en: a primeira de cada chave)."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Strings.luau"), encoding="utf-8") as f:
        text = f.read()
    out = {}
    for key, value in re.findall(r'^\t\t(\w+) = "((?:[^"\\]|\\.)*)",', text, re.M):
        out.setdefault(key, value)
    return out


def _fill(text, **args):
    return re.sub(r"\{(\w+)\}", lambda m: str(args.get(m.group(1), m.group(0))), text)


def desenho_esteira(desenho, pasta):
    """O que só aparece na tela do jogo (Task 6), desenhado no Pillow em 1280 x 720: o aviso do nível novo (o toast \"good\":
    o quadro do painel com a borda verde) e a linha Esteira do painel MINHA BASE na esteira 3 (o ícone ES, \"Esteira · Nv. 3\",
    o próximo tier e o preço com o botão MELHORAR), no tamanho do Config.UI (vezes K) e nas cores do Config.UI.Colors."""
    t = _strings_pt()
    W, H, K = 1280, 720, 1.85  # a folha diminui o cartão (1280 px viram uns 500): tudo grande
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    painel, linha, borda = (22, 33, 62), (31, 45, 82), (11, 18, 38)  # Painel, PainelClaro, Borda
    suave, ouro, verde, azul = (184, 196, 224), (255, 200, 61), (61, 220, 107), (61, 139, 255)

    def texto(xy, txt, font, fill, anchor, stroke=3):
        draw.text(xy, txt, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=borda)

    # o aviso no topo da tela (Config.UI.Toast: 440 x 44, canto 10, borda de 3 na cor do tipo)
    tw, th = round(440 * K), round(44 * K)
    tx, ty = (W - tw) // 2, 96
    draw.text((W / 2, ty - 22), "o aviso, a cada nível novo", font=pen("sub", 40), fill=sheet.APAGADO, anchor="md")
    draw.rounded_rectangle((tx, ty, tx + tw, ty + th), radius=round(10 * K), fill=painel, outline=verde, width=round(3 * K))
    texto((W / 2, ty + th / 2), _fill(t["TREADMILL_LEVEL_UP"], per="0,2"), pen("title", 50), sheet.BRANCO, "mm")
    # a linha Esteira do painel MINHA BASE (Config.UI.Panel.Base: 84 de altura, ícone 56, coluna do botão 160, botão 38)
    rw, rh = round(640 * K), round(84 * K)
    rx, ry = (W - rw) // 2, 330
    draw.text((W / 2, ry - 22), "a linha Esteira do painel MINHA BASE", font=pen("sub", 40), fill=sheet.APAGADO, anchor="md")
    draw.rounded_rectangle((rx, ry, rx + rw, ry + rh), radius=round(14 * K), fill=linha, outline=borda, width=round(3 * K))
    icon = round(56 * K)
    ix, iy = rx + round(12 * K), ry + (rh - icon) // 2
    draw.rounded_rectangle((ix, iy, ix + icon, iy + icon), radius=round(12 * K), fill=azul, outline=borda, width=round(2 * K))
    texto((ix + icon / 2, iy + icon / 2), t["BASE_ICON_Treadmill"], pen("title", 46), sheet.BRANCO, "mm")
    left = ix + icon + round(12 * K)
    nivel = t["BASE_ROW_Treadmill"] + " · " + _fill(t["BASE_LEVEL"], n=3)
    texto((left, ry + round(23 * K)), nivel, pen("title", 46), sheet.BRANCO, "lm")
    proximo = _fill(t["BASE_NEXT"], what=_fill(t["BASE_NEXT_Treadmill"], tier=4, rate=3))
    texto((left, ry + round(56 * K)), proximo, pen("label", 30), suave, "lm", 2)
    aw = round(160 * K)
    ax = rx + rw - round(12 * K) - aw
    texto((ax + aw / 2, ry + round(22 * K)), "$2.5M", pen("title", 42), ouro, "mm")
    by, bh = ry + round(40 * K), round(38 * K)
    draw.rounded_rectangle((ax, by, ax + aw, by + bh), radius=round(10 * K), fill=verde, outline=borda, width=round(2 * K))
    texto((ax + aw / 2, by + bh / 2), t["BASE_UPGRADE"], pen("title", 40), sheet.BRANCO, "mm")
    # os preços das esteiras 2 a 5, embaixo
    texto((W / 2, ry + rh + 84), "esteiras 2 a 5:  $25K · $250K · $2.5M · $25M", pen("title", 44), ouro, "mm")
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["34_esteira"] = desenho_esteira  # junta ao registro de cima (o relógio, Task 2)


def desenho_itens(desenho, pasta):
    """O que só aparece nas regras (Task 4), desenhado no Pillow em 1280 x 720: as quatro raridades, cada uma com o brilho de
    Config.Loot.Glow, o tempo de segurar (Hold) e o valor (Value, vezes o dinheiro do caixa), lidos do Config.luau."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        block = re.search(r"Config\.Loot = \{(.*?)\n\}", f.read(), re.S).group(1)

    def tabela(nome):
        corpo = re.search(nome + r" = \{([^}]*)\}", block).group(1)
        return dict(re.findall(r"(\w+) = ([\d.]+)", corpo))

    hold, valor = tabela("Hold"), tabela("Value")
    glow = {k: tuple(int(c) for c in v.split(",")) for k, v in re.findall(r"(\w+) = \{ (\d+, \d+, \d+) \}", block)}
    nomes = {"Comum": "Comum", "Raro": "Raro", "Epico": "Épico", "Lendario": "Lendário"}
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    f1, f2, f3 = pen("title", 64), pen("title", 50), pen("sub", 42)
    draw.text((160, 56), "Raridade", font=f3, fill=sheet.APAGADO, anchor="lm")
    cols = [150, 600, 820, 1080]
    for x, rot in zip(cols[1:], ("segurar E", "vale", "no Posto")):
        draw.text((x, 56), rot, font=f3, fill=sheet.APAGADO, anchor="mm")
    for i, chave in enumerate(("Comum", "Raro", "Epico", "Lendario")):
        y = 150 + i * 140
        cor = glow[chave]
        draw.rounded_rectangle((40, y - 52, W - 40, y + 52), radius=26, fill=(31, 36, 58), outline=cor, width=6)
        draw.ellipse((70, y - 30, 130, y + 30), fill=cor, outline=sheet.BRANCO, width=3)
        draw.text((160, y), nomes[chave], font=f1, fill=sheet.BRANCO, anchor="lm")
        draw.text((cols[1], y), f"{float(hold[chave]):g} s".replace(".", ","), font=f2, fill=sheet.BRANCO, anchor="mm")
        draw.text((cols[2], y), f"x{float(valor[chave]):g}".replace(".", ","), font=f2, fill=sheet.AMARELO, anchor="mm")
        # o exemplo: um item no Posto (caixa $1500)
        draw.text((cols[3], y), "$" + format(int(1500 * float(valor[chave])), ",").replace(",", "."), font=f2, fill=sheet.AMARELO,
                  anchor="mm")
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["33_itens"] = desenho_itens


def _screen_edge():
    """Os números do Config.FX.ScreenEdge (a borda vermelha da tela, Task 9), lidos do Config.luau."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        text = f.read()
    block = re.search(r"\bScreenEdge = \{(.*?)\},\n", text, re.S).group(1)
    out = {}
    for key, val in re.findall(r"(\w+) = (\{[^}]*\}|-?[\d.]+)", block):
        vals = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", val)]
        out[key] = vals if val.startswith("{") else vals[0]
    return out


def desenho_alarme(desenho, pasta):
    """A borda vermelha da tela de quem está dentro da loja com alarme (Task 9), desenhada no Pillow por cima de uma foto de
    dentro (a foto `fundo` da folha): as quatro faixas do ShopAlarmEdge, cada uma Width do lado menor da tela, em degradê da
    beira para o meio (as mesmas chaves do UIGradient: 0 na beira, 0,55 a 40%, 1 no fim), no pico do pulso (Bright); onde
    duas faixas se cruzam (os cantos), uma por cima da outra, como na tela."""
    import numpy as np

    E = _screen_edge()
    with Image.open(os.path.join(pasta, f"{desenho['fundo'][0]}.png")) as im:
        img = im.convert("RGB")
    W, H = img.size
    px = round(min(W, H) * E["Width"])
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    keep = np.ones((H, W), np.float32)  # quanto da foto aparece (1 - a soma das faixas)
    for dist in (ys, H - 1 - ys, xs, W - 1 - xs):
        t = np.clip(dist / px, 0, 1)
        grad = np.interp(t, [0, 0.4, 1], [0, 0.55, 1])  # a transparência do UIGradient
        keep *= 1 - (1 - E["Bright"]) * (1 - grad)
    red = np.array(E["Color"], np.float32)
    out = np.asarray(img, np.float32) * keep[..., None] + red * (1 - keep[..., None])
    img = Image.fromarray(out.clip(0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)

    def num(v):
        return f"{v:g}".replace(".", ",")

    texto = f"pulsa a cada {num(E['Period'])} s  ·  gráficos baixos: {num(E['LowPeriod'])} s, mais fraca"
    font = pen("title", 40)
    tw = font.getlength(texto)
    y = H - px - 70
    draw.rounded_rectangle((W / 2 - tw / 2 - 28, y - 34, W / 2 + tw / 2 + 28, y + 34), radius=24, fill=(11, 18, 38))
    draw.text((W / 2, y), texto, font=font, fill=sheet.BRANCO, anchor="mm")
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["37_alarme"] = desenho_alarme


def desenho_assalto(desenho, pasta):
    """O que só aparece na tela do jogo (Task 7), desenhado no Pillow por cima de uma foto de dentro da loja (a foto `fundo`):
    o ASSALTO! (a chave HEIST_TITLE do Strings.luau) em ouro com contorno escuro, no alto da tela, e as notas (retângulos
    verdes girados) e o confete (as três cores do Config.FX.Heist) caindo, no mesmo desenho do efeito."""
    import math
    import random

    t = _strings_pt()
    with Image.open(os.path.join(pasta, f"{desenho['fundo'][0]}.png")) as im:
        img = im.convert("RGB")
    W, H = img.size
    rng = random.Random(7)
    verde, borda = (70, 200, 100), (11, 18, 38)
    cores = [(255, 200, 61), (255, 90, 160), (90, 200, 255)]
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    for _ in range(26):  # notas: 1,1 x 0,55 studs, giradas
        x, y, ang = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0, math.pi)
        w, h = 46, 24
        pts = [(x + math.cos(ang) * px - math.sin(ang) * py, y + math.sin(ang) * px + math.cos(ang) * py)
               for px, py in ((-w, -h), (w, -h), (w, h), (-w, h))]
        d.polygon(pts, fill=verde + (235,), outline=(30, 110, 55, 255))
    for _ in range(90):  # confete
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(5, 11)
        d.ellipse((x - r, y - r, x + r, y + r), fill=rng.choice(cores) + (235,))
    img = Image.alpha_composite(img.convert("RGBA"), camada).convert("RGB")
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    font = pen("title", 230)
    xy = (W / 2, H * 0.3)
    draw.text((xy[0], xy[1] + 10), t["HEIST_TITLE"], font=font, fill=borda, anchor="mm", stroke_width=16, stroke_fill=borda)
    draw.text(xy, t["HEIST_TITLE"], font=font, fill=(255, 200, 61), anchor="mm", stroke_width=12, stroke_fill=borda)
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["35_assalto"] = desenho_assalto


def _robbery_numbers():
    """Os números do segurar E (Task 8), lidos do Config.luau: o Config.RobberyFX (Reach, Bills...), o Hold do caixa da
    Pastelaria e as cores (o dourado do FX.Highlights e as notas do FX.CashRain)."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        text = f.read()
    fx = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", re.search(r"^Config\.RobberyFX = \{(.*)\}$", text, re.M).group(1))}
    hold = float(re.search(r"^\tPastelaria = \{\n\t\t.*?\bHold = ([\d.]+)", text, re.M).group(1))

    def cor(linha, chave):
        m = re.search(rf"^\t{linha} = \{{.*\b{chave} = \{{ (\d+), (\d+), (\d+) \}}", text, re.M)
        return tuple(int(c) for c in m.groups())

    return fx, hold, cor("Highlights", "Gold"), cor("CashRain", "Color")


def desenho_caixa(desenho, pasta):
    """Um segurar E inteiro no caixa da Pastelaria (Task 8), desenhado no Pillow em 1280 x 720 com os números do Config: em cima,
    o anel enchendo a cada quarto; no meio, a linha do tempo com os quatro tchachings e as notas (Config.RobberyFX.Bills; gráficos
    baixos, metade); embaixo, o ângulo dos dois ombros (a conta do RobberyRules.ArmPose: uma pegada por quarto, a direita e depois a
    esquerda, de 0 ao Reach). As letras são grandes porque a folha diminui o cartão (1280 px viram uns 500)."""
    import math

    fx, hold, gold, nota = _robbery_numbers()
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    x0, x1 = 230, 1150
    reach, bills = fx["Reach"], int(fx["Bills"])
    graus = round(math.degrees(reach))

    def x(t):
        return x0 + (x1 - x0) * t / hold

    def num(v):
        return f"{v:g}".replace(".", ",")

    draw.text((W / 2, 46), f"Segurar E no caixa da Pastelaria: {num(hold)} s", font=pen("title", 60), fill=sheet.BRANCO, anchor="mm")
    # o anel a cada quarto (de 0 a cheio) e o tchaching em cada quarto
    dim = (70, 78, 104)
    for k in range(5):
        cx, cy, r = x(hold * k / 4), 145, 42
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=dim, width=14)
        if k:
            draw.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 90 * k, fill=gold, width=14)
            draw.text((cx, 232), "tchaching!", font=pen("title", 36), fill=sheet.AMARELO, anchor="mm")
    draw.text((40, 145), "anel", font=pen("title", 44), fill=sheet.BRANCO, anchor="lm")
    # a linha do tempo e as notas de cada quarto
    y = 290
    draw.line((x0, y, x1, y), fill=sheet.APAGADO, width=6)
    for k in range(5):
        t = hold * k / 4
        draw.line((x(t), y - 14, x(t), y + 14), fill=sheet.APAGADO, width=6)
        draw.text((x(t), y + 40), f"{num(t)} s", font=pen("label", 38), fill=sheet.APAGADO, anchor="mm")
        if k:
            for i in range(bills):
                bx, by = x(t) - 62 + (i % 4) * 32, y + 78 + (i // 4) * 26
                draw.rectangle((bx, by, bx + 26, by + 16), fill=nota, outline=(20, 60, 30), width=2)
    draw.text((40, y + 92), f"{bills} notas", font=pen("title", 40), fill=sheet.BRANCO, anchor="lm")
    draw.text((40, y + 132), f"({bills // 2} gráf. baixos)", font=pen("label", 30), fill=sheet.APAGADO, anchor="lm")
    # os ombros: uma pegada por quarto (a direita na 1ª metade, a esquerda na 2ª), de 0 (solto) ao Reach (no fundo da gaveta)
    top, bottom = 480, 640
    draw.line((x0, bottom, x1, bottom), fill=sheet.APAGADO, width=3)
    draw.line((x0, top, x1, top), fill=dim, width=2)
    draw.text((x0 - 16, top), f"{graus}°", font=pen("label", 38), fill=sheet.APAGADO, anchor="rm")
    draw.text((x0 - 16, bottom), "0°", font=pen("label", 38), fill=sheet.APAGADO, anchor="rm")
    draw.text((40, (top + bottom) / 2), "braços", font=pen("title", 44), fill=sheet.BRANCO, anchor="lm")

    def pose(t):
        u = (t * 4 / hold) % 1
        swing = lambda v: math.sin(math.pi * v) ** 2  # noqa: E731
        return (reach * swing(u * 2), 0.0) if u < 0.5 else (0.0, reach * swing((u - 0.5) * 2))

    for side, cor, nome in ((0, (61, 139, 255), "direito"), (1, (255, 111, 181), "esquerdo")):
        pts = [(x(t), bottom - (bottom - top) * pose(t)[side] / reach) for t in (hold * i / 400 for i in range(401))]
        draw.line(pts, fill=cor, width=7, joint="curve")
        lx = x0 + side * 250
        draw.line((lx, 690, lx + 44, 690), fill=cor, width=8)
        draw.text((lx + 56, 690), nome, font=pen("label", 38), fill=sheet.BRANCO, anchor="lm")
    draw.text((W - 40, 690), f"{graus}° = a mão na gaveta", font=pen("label", 36), fill=sheet.APAGADO, anchor="rm")
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["36_caixa"] = desenho_caixa


def desenho_resumo(desenho, pasta):
    """O resumo da parte D (Task 11), desenhado no Pillow em 1280 x 720: uma linha por folha (31 a 37) com o número do Config
    que mais importa em cada uma, lido do Config.luau (o estoque, o tempo e o valor dos itens, a esteira)."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        cfg = f.read()
    rodada = int(re.search(r"Config\.ShopStock = \{ Round = (\d+)", cfg).group(1))
    por = int(re.search(r"Config\.ShopStock = \{[^}]*PerRound = (\d+)", cfg).group(1))
    chance = int(float(re.search(r"LegendaryChance = ([\d.]+)", cfg).group(1)) * 100)
    nivel = int(re.search(r"Config\.Treadmill = \{[^}]*MaxLevel = (\d+)", cfg).group(1))
    linhas = [
        ("31", "Estoque", f"{por} roubos por loja a cada {rodada // 60} min"),
        ("32", "Relógio", "chip no topo: tempo e estoque"),
        ("33", "Itens", f"26 itens; Lendário em {chance}% das rodadas"),
        ("34", "Esteira", f"substitui a Velocidade: {nivel} níveis, de 16 a 32"),
        ("35", "ASSALTO!", "soco de câmera e volta no primeiro roubo"),
        ("36", "Caixa", "braços, gaveta, notas e anel ao segurar E"),
        ("37", "Alarme", "farol, luzes vermelhas e borda da tela"),
    ]
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    cores = [sheet.AMARELO, (61, 139, 255), (255, 111, 181), (70, 200, 100)]
    for i, (n, nome, texto) in enumerate(linhas):
        y = 62 + i * 94
        cor = cores[i % len(cores)]
        draw.rounded_rectangle((30, y - 38, W - 30, y + 38), radius=22, fill=(31, 36, 58), outline=cor, width=5)
        draw.text((70, y), n, font=pen("title", 50), fill=cor, anchor="lm")
        draw.text((160, y), nome, font=pen("title", 46), fill=sheet.BRANCO, anchor="lm")
        draw.text((440, y), texto, font=pen("label", 32), fill=sheet.APAGADO, anchor="lm")
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["38_parte_d"] = desenho_resumo


# ---------------------------------------------------------------------------- a 42_fardas (parte C, Task 7)

# cada segurança da folha: (o nome dele em Fardas.GUARDAS, o arquivo, o nome na folha, onde trabalha)
FARDAS = [
    ("Policial", "policial", "Policial", "Posto e a patrulha"),
    ("TropaDeChoque", "choque", "Tropa de choque", "Eletrônicos"),
    ("FBI", "fbi", "Agente do FBI", "Joalheria"),
    ("Pasteleiro", "pasteleiro", "Pasteleiro", "Pastelaria"),
    ("SalvaVidas", "salva_vidas", "Salva-vidas", "Quiosque"),
]
PECAS = {"Quepe": "Quepe", "Distintivo": "Distintivo", "Radio": "Rádio", "Cassetete": "Cassetete", "Capacete": "Capacete",
         "ColetePolicia": "Colete preto", "ColeteFBI": "Colete azul", "Oculos": "Óculos", "Ponto": "Ponto",
         "ChapeuChef": "Chapéu", "Avental": "Avental", "Apito": "Apito", "Boia": "Boia"}
CEU_DIA = ((104, 168, 240), (196, 186, 240))  # o degradê do fundo da foto: em cima e no horizonte (o céu do jogo)
CEU_NOITE = ((16, 22, 52), (58, 48, 104))


def _blender():
    """lowpoly, Fardas e Carros (precisam do bpy, o Blender como módulo)."""
    sys.path.insert(0, BLENDER)
    import Carros
    import Fardas
    import lowpoly

    return lowpoly, Fardas, Carros


def _foto(lp, model, path, cam, alvo, lente=50, tamanho=(1280, 720), amostras=48, noite=False, luzes=(), chao=(168, 184, 216)):
    """Renderiza o Model (coordenadas do Roblox) com um chão redondo, o céu em degradê atrás e três sóis (o principal do lado
    da câmera), numa câmera de perspectiva em `cam` olhando `alvo`. luzes: [(ponto, cor, força)] de luzes pontuais; os
    Giroflex_* acendem (emissão) quando há luzes."""
    import bpy
    from mathutils import Vector

    model.add("Chao", lp.rgb(*chao), lp.shape_cylinder, lp.place((0, -0.05, 0)), length=0.1, radius=60, segments=48)
    model.realize()
    scene = bpy.context.scene
    R = lp.ROBLOX_TO_BLENDER
    lin = lambda c: (*(lp._srgb_to_linear(x) for x in c), 1.0)  # noqa: E731
    data = bpy.data.cameras.new("Foto")
    data.lens = lente
    data.clip_end = 1000
    camera = bpy.data.objects.new("Foto", data)
    camera.location = R @ Vector(cam)
    camera.rotation_euler = (R @ Vector(alvo) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    toward_cam = (R.to_3x3() @ (Vector(cam) - Vector(alvo))).normalized()
    up = Vector((0, 0, 1))
    side = up.cross(toward_cam).normalized()
    k = 0.25 if noite else 1.0
    for nome, rumo, forca, abertura in (("Key", toward_cam + 1.3 * up + 0.8 * side, 3.0, 8),
                                        ("Fill", toward_cam - 1.0 * side + 0.3 * up, 1.2, 20),
                                        ("Rim", -toward_cam + 1.0 * up, 1.6, 10)):
        sol = bpy.data.objects.new(nome, bpy.data.lights.new(nome, "SUN"))
        sol.data.energy = forca * k
        sol.data.angle = math.radians(abertura)
        sol.rotation_euler = (-rumo.normalized()).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(sol)
    for i, (ponto, cor, forca) in enumerate(luzes):
        luz = bpy.data.objects.new(f"Luz{i}", bpy.data.lights.new(f"Luz{i}", "POINT"))
        luz.data.energy = forca
        luz.data.color = lin(cor)[:3]
        luz.data.shadow_soft_size = 0.3
        luz.location = R @ Vector(ponto)
        scene.collection.objects.link(luz)
    if luzes:
        for obj in scene.objects:
            if obj.type == "MESH" and obj.name.startswith("Giroflex"):
                bsdf = obj.data.materials[0].node_tree.nodes.get("Principled BSDF")
                bsdf.inputs["Emission Color"].default_value = bsdf.inputs["Base Color"].default_value
                bsdf.inputs["Emission Strength"].default_value = 6.0
    # o fundo: o degradê só para a câmera; a luz do céu, uma cor só
    world = bpy.data.worlds.new("Ceu")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    topo, horizonte = CEU_NOITE if noite else CEU_DIA
    coord, sep, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = lin(horizonte)
    ramp.color_ramp.elements[1].color = lin(topo)
    links.new(coord.outputs["Window"], sep.inputs[0])
    links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    fundo, ambiente = nodes.get("Background"), nodes.new("ShaderNodeBackground")
    links.new(ramp.outputs["Color"], fundo.inputs["Color"])
    ambiente.inputs["Color"].default_value = lin((60, 66, 110) if noite else (170, 180, 220))
    ambiente.inputs["Strength"].default_value = 0.9
    mix, raio = nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeLightPath")
    links.new(raio.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(ambiente.outputs[0], mix.inputs[1])
    links.new(fundo.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.get("World Output").inputs["Surface"])
    lp._enable_cycles()
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = amostras
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = tamanho
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def _miniatura(lp, peca, path):
    """A prévia do Blender da peça (lowpoly.render_preview, de onde a peça mostra mais), sem a Pivot."""
    peca.groups.pop((lp.PIVOT, ""), None)
    peca.realize()
    lp.render_preview(path, peca.view)


def _cartao_guarda(pasta, arquivo, frente, costas, titulo, onde, pecas):
    """1280 x 720: o boneco de frente e de costas e, do lado, o nome do segurança e cada peça (a prévia, o nome e os
    triângulos)."""
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    for k, foto in enumerate((frente, costas)):
        with Image.open(foto) as im:
            pic = im.convert("RGB").resize((330, 680), Image.LANCZOS)
        img.paste(pic, (20 + k * 346, 20), sheet._rounded_mask((330, 680), 26))
    x0 = 722
    draw.text((x0, 30), titulo, font=pen("title", 58), fill=sheet.BRANCO, anchor="la")
    draw.text((x0, 102), onde, font=pen("sub", 36), fill=sheet.APAGADO, anchor="la")
    topo = 162
    linha = min(196, (H - 20 - topo) // len(pecas))
    lado = linha - 16
    for i, (png, nome, tris) in enumerate(pecas):
        y = topo + i * linha
        with Image.open(png) as im:
            m = im.width // 8
            pic = im.convert("RGB").crop((m, m, im.width - m, im.height - m)).resize((lado, lado), Image.LANCZOS)
        img.paste(pic, (x0, y), sheet._rounded_mask((lado, lado), 20))
        draw.text((x0 + lado + 24, y + lado / 2 - 4), nome, font=pen("title", 44), fill=sheet.BRANCO, anchor="ls")
        draw.text((x0 + lado + 24, y + lado / 2 + 8), f"{tris} triângulos", font=pen("sub", 32), fill=sheet.AMARELO, anchor="lt")
    img.save(os.path.join(pasta, f"{arquivo}.png"))


def desenhos_fardas(pasta):
    """As fotos da 42_fardas (parte C, Task 7), renderizadas no Blender agora (precisa do bpy): os cinco seguranças com as
    peças num boneco R15 de desenho (Fardas.boneco, que não é modelo do jogo), um cartão por segurança (de frente, de costas
    e as peças dele) e a viatura de dia e de noite, com o giroflex aceso (posado). As letras do colete são o texto do jogo,
    postas só na foto."""
    lp, Fardas, Carros = _blender()
    os.makedirs(pasta, exist_ok=True)
    cru = os.path.join(pasta, "cru")
    os.makedirs(cru, exist_ok=True)
    # os cinco num arco (os do meio na frente), virados para o meio; na proporção do quadro de destaque da folha (1280 x 920:
    # o sheet.py corta o resto)
    fila = lp.Model("Fila", limit=10 ** 7, sharp=lp.ORGANIC_ANGLE)
    for i, (nome, *_) in enumerate(FARDAS):
        boneco = Fardas.boneco(nome, where=lp.place(((2 - i) * 3.7, 0, (0, 1.1, 2.8)[abs(i - 2)]), (0, (2 - i) * 12, 0)))
        for j, (key, g) in enumerate(boneco.groups.items()):
            fila.groups[(key[0], key[1], f"{nome}:{j}")] = g
    _foto(lp, fila, os.path.join(pasta, "fila.png"), (0, 5.2, -19.5), (0, 3.0, 1.2), lente=38, tamanho=(1280, 920))
    # um cartão por segurança
    tris = {m.name: m.stats()["triangles"] for m in Fardas.build()}
    for nome, arquivo, titulo, onde in FARDAS:
        vistas = []
        for k, cam in enumerate(((3.6, 5.6, -9.6), (-4.2, 5.6, 9.4))):
            path = os.path.join(cru, f"{arquivo}_{k}.png")
            _foto(lp, Fardas.boneco(nome), path, cam, (0, 3.05, 0), lente=40, tamanho=(340, 680), amostras=40)
            vistas.append(path)
        pecas = []
        for peca in Fardas.GUARDAS[nome]["pecas"]:
            path = os.path.join(cru, f"{peca}.png")
            _miniatura(lp, getattr(Fardas, Fardas.BUILDERS[peca])(), path)
            pecas.append((path, PECAS[peca], tris[peca]))
        _cartao_guarda(pasta, arquivo, *vistas, titulo, onde, pecas)
    # a viatura, de dia e de noite, com as luzes do giroflex acesas (no jogo elas piscam)
    giro = [((-0.74, 4.0, -0.6), (255, 40, 40), 60.0), ((0.74, 4.0, -0.6), (40, 90, 255), 60.0)]
    _foto(lp, Carros.viatura(), os.path.join(pasta, "viatura.png"), (11, 6.2, 12.5), (0, 1.8, 0.3), lente=45, luzes=giro)
    noite = [(p, c, 900.0) for p, c, _ in giro]
    _foto(lp, Carros.viatura(), os.path.join(pasta, "viatura_noite.png"), (-10.5, 4.8, 12), (0, 1.9, 0.3), lente=42, noite=True,
          luzes=noite, chao=(70, 76, 104))


DESENHOS["fardas"] = desenhos_fardas  # junta ao registro de cima (a 42_fardas, parte C, Task 7)


def _config_police():
    """Os números da polícia e da esteira, lidos do Config.luau: velocidade por zona, SpeedMult, Base e Per da esteira. O nível
    de esteira para fugir é a conta do PoliceRules.LevelToEscape (a menor esteira em que quem carrega é mais rápido)."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        cfg = f.read()
    speeds = dict((int(k), float(v)) for k, v in re.findall(r"\[(\d)\]\s*=\s*(\d+(?:\.\d+)?)", re.search(
        r"Config\.Police = \{.*?Speed = \{(.*?)\}", cfg, re.S).group(1)))
    mult = float(re.search(r"Config\.Carry = \{\s*SpeedMult = ([\d.]+)", cfg).group(1))
    tread = re.search(r"Config\.Treadmill = \{\s*Base = ([\d.]+),\s*Per = ([\d.]+)", cfg)
    base, per = float(tread.group(1)), float(tread.group(2))
    out = {}
    for zone, speed in sorted(speeds.items()):
        level = 0
        while mult * (base + per * level) <= speed + 1e-9:
            level += 1
        out[zone] = (speed, level, mult * (base + per * level))
    return out, mult * (base + per)


def desenho_patrulha(desenho, pasta):
    """O que só as regras mostram (Task 4), desenhado no Pillow em 1280 x 720: uma linha por zona com polícia (a zona, a
    velocidade do policial, a esteira que quem carrega precisa ter para fugir correndo e a velocidade dele nela), do Config."""
    numeros, parado = _config_police()
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    borda, ouro, suave = (11, 18, 38), (255, 200, 61), (184, 196, 224)
    azul, verde, painel = (61, 139, 255), (61, 220, 107), (31, 45, 82)

    def texto(xy, txt, font, fill, anchor, stroke=3):
        draw.text(xy, txt, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=borda)

    nomes = {2: "Praia", 3: "Deserto", 4: "Cidade Neon", 5: "Bairro Nobre"}
    texto((W / 2, 70), "Quanto precisa treinar para fugir", pen("title", 62), sheet.BRANCO, "mm")
    cols = (90, 330, 780, 1130)
    for x, txt in zip(cols, ("Zona", "O policial anda a", "Para fugir correndo", "Esteira")):
        texto((x, 150), txt, pen("label", 34), suave, "mm", 2)
    for k, (zone, (speed, level, dele)) in enumerate(numeros.items()):
        y = 190 + k * 118
        draw.rounded_rectangle((40, y, W - 40, y + 100), radius=18, fill=painel, outline=borda, width=3)
        texto((cols[0], y + 50), str(zone), pen("title", 64), ouro, "mm")
        texto((cols[1] - 190, y + 36), nomes[zone], pen("title", 40), sheet.BRANCO, "lm")
        texto((cols[1] - 190, y + 74), f"{speed:g} studs por segundo", pen("label", 32), suave, "lm", 2)
        texto((cols[2], y + 36), f"esteira {level} ou mais", pen("title", 44), verde, "mm")
        texto((cols[2], y + 74), f"quem carrega anda a {dele:.1f}", pen("label", 32), suave, "mm", 2)
        draw.rounded_rectangle((cols[3] - 70, y + 14, cols[3] + 70, y + 86), radius=14, fill=azul, outline=borda, width=3)
        texto((cols[3], y + 50), str(level), pen("title", 56), sheet.BRANCO, "mm")
    texto((W / 2, 690), f"Na esteira 1, quem carrega anda a {parado:.1f}: nas zonas altas só quem treinou foge",
          pen("label", 32), suave, "mm", 2)
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["40_patrulha"] = desenho_patrulha  # junta ao registro de cima (a 40_patrulha, parte C, Task 4)


# ---------------------------------------------------------------------------- a 43_seguranca (parte C, Task 8)

GUARDAS_JSON = os.path.join(WORK, "43_seguranca", "guardas.json")
# cada segurança da folha: (o tipo no Config.GuardLook, o arquivo do cartão, o nome na folha, onde trabalha, o que veste: (texto,
# peça nova do Blender?))
SEGURANCAS = [
    ("Posto", "policial", "Policial", "Posto e a patrulha", [("Quepe com distintivo", True), ("Distintivo no peito", True),
     ("Rádio no peito", True), ("Cassetete na mão", True), ("Cinto com fivela", False)]),
    ("Eletronicos", "choque", "Tropa de choque", "Eletrônicos", [("Capacete com viseira", True), ("Colete preto", True),
     ("Letras POLÍCIA", False), ("Luvas pretas", False), ("Cinto com fivela", False)]),
    ("Joalheria", "fbi", "Agente do FBI", "Joalheria", [("Colete azul", True), ("Óculos escuros", True),
     ("Ponto no ouvido", True), ("Letras FBI", False), ("Camisa e gravata", False)]),
    ("Pasteleiro", "pasteleiro", "Pasteleiro", "Pastelaria", [("Chapéu de cozinheiro", True), ("Avental", True),
     ("Lenço vermelho", False)]),
    ("SalvaVidas", "salva_vidas", "Salva-vidas", "Quiosque", [("Apito no cordão", True), ("Boia nas costas", True),
     ("Viseira", False)]),
]
FILA = ["Posto", "Eletronicos", "Joalheria", "Pasteleiro", "SalvaVidas", "Policial"]  # a foto de destaque, da esquerda
CORPO = {"Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm",
         "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"}
MATERIAIS = {"Neon", "Glass", "Metal"}


def _guardas():
    """Como o servidor monta cada segurança (avenida/tools/smoke/guards_check.py --pose, num servidor do Roblox de verdade):
    guardado em GUARDAS_JSON; sem ele, pede agora (precisa da rede e da chave do Open Cloud, que o proxy põe)."""
    if not os.path.exists(GUARDAS_JSON):
        os.makedirs(os.path.dirname(GUARDAS_JSON), exist_ok=True)
        _run([sys.executable, os.path.join(AVENIDA, "tools", "smoke", "guards_check.py"), "--pose", GUARDAS_JSON])
    with open(GUARDAS_JSON, encoding="utf-8") as f:
        return json.load(f)


def _cframe(c):
    """O CFrame do Roblox (x, y, z, R00 ... R22, de GetComponents) como matriz 4 x 4."""
    from mathutils import Matrix

    x, y, z, *r = c
    return Matrix(((r[0], r[1], r[2], x), (r[3], r[4], r[5], y), (r[6], r[7], r[8], z), (0, 0, 0, 1)))


def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _letras(lp, bm, texto, largura, altura, fonte):
    """As letras do colete numa fonte grossa (a do título da folha, perto da GothamBlack do jogo), de frente para -Z e no
    centro: altas como as maiúsculas do TextScaled numa caixa de `altura` e nunca mais largas que a caixa."""
    import bmesh
    import bpy
    from mathutils import Matrix

    curve = bpy.data.curves.new("letras", "FONT")
    curve.body = texto
    curve.font = bpy.data.fonts.load(fonte, check_existing=True)
    curve.size = 1.0
    curve.extrude = 0.012
    curve.resolution_u = 3
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    obj = bpy.data.objects.new("letras", curve)
    bpy.context.scene.collection.objects.link(obj)
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    tmp = bmesh.new()
    tmp.from_mesh(mesh)
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(mesh)
    bmesh.ops.remove_doubles(tmp, verts=tmp.verts, dist=1e-5)
    xs, ys = [v.co.x for v in tmp.verts], [v.co.y for v in tmp.verts]
    k = min(altura * 0.72 / (max(ys) - min(ys)), largura * 0.96 / (max(xs) - min(xs)))
    centro = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)
    bmesh.ops.translate(tmp, vec=(-centro[0], -centro[1], 0), verts=tmp.verts)
    bmesh.ops.transform(tmp, matrix=Matrix.Rotation(math.radians(180), 4, "Y") @ Matrix.Diagonal((k, k, 1, 1)), verts=tmp.verts)
    mesh = bpy.data.meshes.new("tmp")
    tmp.to_mesh(mesh)
    tmp.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def _boneco_servidor(lp, Fardas, dado, onde, ingles=None, fonte=None):
    """Um segurança refeito no Blender com o que o servidor montou (dado: uma entrada do guardas.json): cada membro do R15
    numa caixa redonda do tamanho dele (a cabeça redonda, com olhos e sorriso), cada pedaço do uniforme feito por código na
    forma dele (caixa, cilindro, bola) e cada peça do Blender (o Fardas.py) na Pivot e na escala que o servidor usou; as
    letras do colete com o texto em português (ou o de `ingles`: chave -> texto). onde: a matriz que põe o segurança na
    cena (o chão dele em y = 0)."""
    from mathutils import Matrix

    m = lp.Model("Seguranca", limit=10 ** 7, sharp=lp.ORGANIC_ANGLE)
    n = [0]

    def add(label, cor, builder, matriz, material="", **kw):
        n[0] += 1
        tmp = lp.Model("tmp", limit=10 ** 7)
        tmp.add(label, cor, builder, onde @ matriz, material, **kw)
        for key, g in tmp.groups.items():
            m.groups[(key[0], key[1], f"p{n[0]}")] = g

    for row in dado["parts"]:
        if row["gear"]:
            continue
        cf, (sx, sy, sz), cor = _cframe(row["cf"]), row["size"], _hex(row["color"])
        material = row["material"] if row["material"] in MATERIAIS else ""
        if row.get("text"):
            t = row["text"]
            texto = (ingles or {}).get(t["key"], t["pt"])
            add("Letras", _hex(t["color"]), lambda bm, **kw: _letras(lp, bm, **kw), cf @ Matrix.Translation((0, 0, -sz / 2 - 0.004)),
                texto=texto, largura=sx, altura=sy, fonte=fonte)
            continue
        if row["alpha"] >= 1:
            continue
        if row["name"] == "Head":
            perfil = [(0.0, -0.6), (0.44, -0.6), (0.56, -0.55), (0.6, -0.42), (0.6, 0.42), (0.56, 0.55), (0.44, 0.6), (0.0, 0.6)]
            escala = Matrix.Diagonal((sx / 1.2, sy / 1.2, sz / 1.2, 1))
            add("Pele", cor, lp.shape_lathe, cf @ escala, profile=perfil, segments=18)
            olho = (30, 30, 36)
            for lado in (-1, 1):
                add("Olho", olho, lp.shape_sphere, cf @ escala @ lp.place((lado * 0.21, 0.12, -0.545), scale=(0.75, 1.15, 0.5)),
                    radius=0.1, segments=10, rings=6)
                add("Brilho", (250, 250, 250), lp.shape_sphere, cf @ escala @ lp.place((lado * 0.21 - 0.03, 0.17, -0.59)),
                    radius=0.025, segments=6, rings=4)
            boca = [(0.2 * math.sin(math.radians(a)), -0.2 - 0.06 * math.cos(math.radians(a))) for a in (-70, -35, 0, 35, 70)]
            boca = [(x, y, -math.sqrt(max(0.0, 0.36 - x * x)) - 0.005) for x, y in boca]
            add("Olho", olho, lp.shape_tube, cf @ escala, points=boca, radius=0.03, segments=6, cap_rings=2)
        elif row["name"] in CORPO:
            add("Corpo", cor, lp.shape_box, cf, size=(sx, sy, sz), bevel=min(sx, sy, sz) * 0.22, segments=2)
        elif row["shape"] == "Cylinder":  # o cilindro do Roblox tem o eixo em X
            add("Codigo", cor, lp.shape_cylinder, cf, material, length=sx, radius=min(sy, sz) / 2, axis="X", segments=20)
        elif row["shape"] == "Ball":
            add("Codigo", cor, lp.shape_sphere, cf, material, radius=sx / 2, segments=12, rings=8)
        else:
            add("Codigo", cor, lp.shape_box, cf, material, size=(sx, sy, sz), bevel=min(0.03, min(sx, sy, sz) * 0.3), segments=1)
    for nome, g in (dado["gear"] or {}).items() if isinstance(dado["gear"], dict) else ():  # sem peça: o JSON traz []
        peca = getattr(Fardas, Fardas.BUILDERS[nome])()
        matriz = onde @ _cframe(g["pivot"]) @ Matrix.Diagonal((*g["k"], 1))
        for key, grupo in peca.groups.items():
            if grupo.get("exact") or grupo["label"] == lp.PIVOT:
                continue
            bm = grupo["bm"].copy()
            import bmesh

            bmesh.ops.transform(bm, matrix=matriz, verts=bm.verts)
            m.groups[(key[0], key[1], f"{nome}:{grupo['label']}")] = {
                "label": grupo["label"], "labels": {grupo["label"]}, "color": grupo["color"], "material": grupo["material"],
                "bm": bm}
    return m


def _juntar(lp, bonecos):
    """Um Model só com vários (os grupos de cada um com uma chave própria)."""
    todos = lp.Model("Fila", limit=10 ** 8, sharp=lp.ORGANIC_ANGLE)
    for i, b in enumerate(bonecos):
        for key, g in b.groups.items():
            todos.groups[(*key, i)] = g
    return todos


def _cartao_farda(pasta, arquivo, frente, costas, titulo, onde, itens):
    """1280 x 720: o segurança de frente e de costas e, do lado, o nome, onde trabalha e o que ele veste (bolinha amarela: peça
    nova, feita em 3D; cinza: peça simples do jogo, como antes)."""
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    for k, foto in enumerate((frente, costas)):
        with Image.open(foto) as im:
            pic = im.convert("RGB").resize((330, 680), Image.LANCZOS)
        img.paste(pic, (20 + k * 346, 20), sheet._rounded_mask((330, 680), 26))
    x0 = 722
    draw.text((x0, 30), titulo, font=pen("title", 58), fill=sheet.BRANCO, anchor="la")
    draw.text((x0, 102), onde, font=pen("sub", 36), fill=sheet.APAGADO, anchor="la")
    y = 176
    for texto, novo in itens:
        draw.ellipse((x0, y + 7, x0 + 30, y + 37), fill=sheet.AMARELO if novo else sheet.APAGADO)
        draw.text((x0 + 48, y + 22), texto, font=pen("label", 44), fill=sheet.BRANCO, anchor="lm")
        y += 70
    draw.text((x0, H - 112), "amarelo: peça nova em 3D", font=pen("label", 36), fill=sheet.AMARELO, anchor="la")
    draw.text((x0, H - 62), "cinza: peça simples, de antes", font=pen("label", 36), fill=sheet.APAGADO, anchor="la")
    img.save(os.path.join(pasta, f"{arquivo}.png"))


def desenhos_seguranca(pasta):
    """As fotos da 43_seguranca (parte C, Task 8), renderizadas no Blender agora (precisa do bpy) com o que o servidor montou
    (_guardas): os seis na fila, um cartão por segurança de loja (de frente e de costas), os cinco com a roupa de reserva
    (sem as peças do Blender) e os coletes em inglês."""
    lp, Fardas, _ = _blender()
    dados = _guardas()
    os.makedirs(pasta, exist_ok=True)
    cru = os.path.join(pasta, "cru")
    os.makedirs(cru, exist_ok=True)
    fonte = sheet.find_fonts()["title"]
    falhas = {k: v["error"] for grupo in ("kinds", "fallback") for k, v in dados[grupo].items() if "error" in v}
    if falhas:
        sys.exit(f"o servidor não montou: {falhas}")

    def fila(lista, grupo):
        """Os seguranças de `lista` num arco raso (os das pontas um pouco para trás), virados para o meio."""
        bonecos = []
        meio = (len(lista) - 1) / 2
        for i, kind in enumerate(lista):
            onde = lp.place(((meio - i) * 4.4, 0, 0.35 * (i - meio) ** 2), (0, (meio - i) * 7, 0))
            bonecos.append(_boneco_servidor(lp, Fardas, dados[grupo][kind], onde, fonte=fonte))
        return _juntar(lp, bonecos)

    # os seis na proporção do quadro de destaque (1280 x 920)
    _foto(lp, fila(FILA, "kinds"), os.path.join(pasta, "fila.png"), (0, 5.6, -24.5), (0, 3.0, 1.5), lente=36,
          tamanho=(1280, 920))
    # um cartão por segurança de loja
    for kind, arquivo, titulo, onde, itens in SEGURANCAS:
        vistas = []
        for k, cam in enumerate(((3.6, 5.7, -9.8), (-4.2, 5.7, 9.6))):
            path = os.path.join(cru, f"{arquivo}_{k}.png")
            _foto(lp, _boneco_servidor(lp, Fardas, dados["kinds"][kind], lp.place(), fonte=fonte), path, cam, (0, 3.1, 0),
                  lente=40, tamanho=(340, 680), amostras=40)
            vistas.append(path)
        _cartao_farda(pasta, arquivo, *vistas, titulo, onde, itens)
    # a reserva: os cinco de loja sem as peças do Blender (a roupa feita por código)
    _foto(lp, fila(FILA[:5], "fallback"), os.path.join(pasta, "reserva.png"), (0, 5.4, -21.5), (0, 3.0, 1.5), lente=34)
    # em inglês: a tropa de choque e o agente do FBI de perto
    ingles = {"GUARD_VEST_POLICIA": "POLICE", "GUARD_VEST_FBI": "FBI"}
    dupla = _juntar(lp, [_boneco_servidor(lp, Fardas, dados["kinds"][kind], lp.place((x, 0, 0), (0, ry, 0)), ingles=ingles,
                                          fonte=fonte) for kind, x, ry in (("Eletronicos", 2.3, 10), ("Joalheria", -2.3, -10))])
    _foto(lp, dupla, os.path.join(pasta, "ingles.png"), (0, 4.5, -11.5), (0, 3.55, 0), lente=42)


DESENHOS["seguranca"] = desenhos_seguranca  # junta ao registro de cima (a 43_seguranca, parte C, Task 8)


def desenhos_recupera(pasta):
    """Os três quadros da 41_recupera (parte C, Task 5), desenhados no Pillow em 1280 x 720: o policial (boneco de blocos),
    o jogador nocauteado com estrelinhas e o que acontece com o malote, o dinheiro da invasão e o item. Os avisos são os do
    Strings.luau (pt); os valores são de exemplo. Tudo posado."""
    t = _strings_pt()
    os.makedirs(pasta, exist_ok=True)
    W, H = 1280, 720
    pen = sheet._Pen(sheet.find_fonts(), 1)
    borda, ouro, suave = (11, 18, 38), (255, 200, 61), (184, 196, 224)
    azul, verde, vermelho, painel = (61, 139, 255), (61, 220, 107), (235, 70, 70), (22, 33, 62)

    def cena():
        img = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(img)
        for y in range(H):
            f = y / H
            d.line((0, y, W, y), fill=(round(60 + 90 * f), round(120 + 80 * f), round(200 + 30 * f)))
        d.rectangle((0, 520, W, H), fill=(120, 124, 138))
        d.rectangle((0, 520, W, 536), fill=(168, 170, 182))
        return img, d

    def texto(d, xy, txt, font, fill, anchor, stroke=3):
        d.text(xy, txt, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=borda)

    def aviso(d, txt, cor, y=40):
        w = 760
        d.rounded_rectangle(((W - w) // 2, y, (W + w) // 2, y + 84), radius=20, fill=painel, outline=cor, width=6)
        texto(d, (W / 2, y + 42), txt, pen("title", 46), sheet.BRANCO, "mm")

    def policial(d, x, y):  # boneco de blocos: x é o centro, y o chão
        d.rounded_rectangle((x - 44, y - 250, x + 44, y - 120), radius=14, fill=(30, 50, 110), outline=borda, width=4)
        d.rounded_rectangle((x - 36, y - 332, x + 36, y - 256), radius=16, fill=(236, 190, 150), outline=borda, width=4)
        d.rounded_rectangle((x - 44, y - 350, x + 44, y - 316), radius=10, fill=(22, 36, 90), outline=borda, width=4)
        d.rounded_rectangle((x - 40, y - 120, x - 4, y), radius=8, fill=(24, 40, 96), outline=borda, width=4)
        d.rounded_rectangle((x + 4, y - 120, x + 40, y), radius=8, fill=(24, 40, 96), outline=borda, width=4)
        d.rounded_rectangle((x + 44, y - 330, x + 62, y - 170), radius=8, fill=(20, 20, 28), outline=borda, width=3)  # cassetete
        d.ellipse((x - 14, y - 232, x + 14, y - 204), fill=ouro, outline=borda, width=3)  # distintivo

    def nocauteado(d, x, y):  # deitado, com estrelinhas
        d.rounded_rectangle((x - 130, y - 56, x + 50, y), radius=14, fill=(210, 120, 40), outline=borda, width=4)
        d.rounded_rectangle((x + 54, y - 64, x + 126, y + 4), radius=16, fill=(236, 190, 150), outline=borda, width=4)
        for k, (dx, dy) in enumerate(((60, -110), (100, -134), (140, -104))):
            texto(d, (x + dx, y + dy), "★", pen("title", 44), ouro, "mm", 2)

    def malote(d, x, y, cor=(150, 100, 52), tam=1.0):
        w, h = round(110 * tam), round(90 * tam)
        d.rounded_rectangle((x - w // 2, y - h, x + w // 2, y), radius=18, fill=cor, outline=borda, width=4)
        d.rectangle((x - w // 2 + 4, y - h + 16, x + w // 2 - 4, y - h + 30), fill=ouro)
        texto(d, (x, y - h // 2 + 14), "$", pen("title", round(44 * tam)), sheet.BRANCO, "mm", 2)

    def seta(d, a, b, cor=sheet.BRANCO):
        d.line((a[0], a[1], b[0] - 24, b[1]), fill=cor, width=12)
        d.polygon([(b[0], b[1]), (b[0] - 36, b[1] - 24), (b[0] - 36, b[1] + 24)], fill=cor, outline=borda)

    # 1) o malote do assalto some
    img, d = cena()
    aviso(d, t["POLICE_RECOVERED"], vermelho)
    policial(d, 300, 640)
    nocauteado(d, 680, 640)
    d.rounded_rectangle((900, 440, 1010, 530), radius=18, outline=suave, width=5)  # onde o malote estaria (tracejado de mentira)
    texto(d, (955, 485), "?", pen("title", 60), suave, "mm", 2)
    texto(d, (955, 580), "nada no chão", pen("label", 36), sheet.BRANCO, "mm", 3)
    texto(d, (W / 2, 690), "o malote do assalto some", pen("sub", 40), suave, "mm", 2)
    img.save(os.path.join(pasta, "assalto.png"))

    # 2) a invasão: o dinheiro volta para o cofre da vítima
    img, d = cena()
    aviso(d, t["POLICE_RECOVERED"], vermelho)
    policial(d, 200, 640)
    malote(d, 470, 470, tam=1.3)
    seta(d, (560, 420), (780, 420))
    d.rounded_rectangle((800, 280, 1100, 530), radius=22, fill=(70, 78, 98), outline=borda, width=6)  # o cofre
    d.ellipse((900, 340, 1000, 440), fill=(120, 128, 150), outline=borda, width=5)
    texto(d, (950, 390), "$", pen("title", 64), ouro, "mm", 3)
    texto(d, (950, 490), "cofre", pen("label", 36), sheet.BRANCO, "mm", 3)
    aviso(d, _fill(t["MALOTE_RETURNED"], amount="900"), verde, y=580)
    texto(d, (950, 250), "de quem foi roubado", pen("sub", 36), sheet.BRANCO, "mm", 3)
    img.save(os.path.join(pasta, "invasao.png"))

    # 3) o item: da mão de quem carregava para a vitrine dele (só na mesma rodada)
    img, d = cena()
    aviso(d, t["POLICE_RECOVERED_ITEM"], vermelho)
    policial(d, 170, 640)

    def vitrine(x, cheia, rotulo):
        d.rounded_rectangle((x - 150, 250, x + 150, 520), radius=22, fill=(40, 52, 90), outline=borda, width=6)
        d.rectangle((x - 130, 270, x + 130, 440), fill=(150, 190, 230), outline=borda, width=4)
        d.rectangle((x - 150, 440, x + 150, 456), fill=(120, 80, 50))
        if cheia:
            for r in (84, 62, 40):
                d.ellipse((x - r, 355 - r, x + r, 355 + r), outline=(255, 200, 80), width=3)
            d.rounded_rectangle((x - 40, 320, x + 40, 440), radius=16, fill=(220, 140, 50), outline=borda, width=4)  # a coxinha
        else:
            texto(d, (x, 360), "vazia", pen("label", 38), (60, 80, 120), "mm", 0)
        texto(d, (x, 560), rotulo, pen("label", 36), sheet.BRANCO, "mm", 3)

    vitrine(520, False, "depois do roubo")
    seta(d, (680, 370), (820, 370))
    vitrine(980, True, "volta para a vitrine")
    texto(d, (W / 2, 690), "se a loja ainda está na mesma rodada", pen("sub", 40), suave, "mm", 2)
    img.save(os.path.join(pasta, "vitrine.png"))


DESENHOS["recupera"] = desenhos_recupera  # junta ao registro de cima (a 41_recupera, parte C, Task 5)


# ---- 45_lojas_lados (parte E, Task 1): as laterais e os fundos das lojas, antes e depois
# O "antes" é o lugar do commit em que a tarefa começou (um worktree temporário, montado e removido aqui); o "depois", o de agora.
# Câmeras: a lateral esquerda da Joalheria, a lateral esquerda do Quiosque, a lateral direita do Posto e o fundo do Posto (com a
# porta dos fundos).
LOJAS_LADOS_ANTES = "7d25d7f"
LOJAS_LADOS = [
    ("joalheria", "cam:922,9,12:951,8,44:5"),
    ("quiosque", "cam:300,12,-50:351,8,-30:2"),
    ("posto_lado", "cam:690,11,64:639,8,44:3"),
    ("posto_fundo", "cam:560,10,124:600,8,96:3"),
]


def _cena_antes(pasta):
    """O m.json do lugar do commit LOJAS_LADOS_ANTES, num git worktree temporário (montado e apagado aqui)."""
    cena = os.path.join(pasta, "antes_m.json")
    if os.path.exists(cena):
        return cena
    import tempfile

    tmp = tempfile.mkdtemp(prefix="avenida_antes_")
    wt = os.path.join(tmp, "wt")
    _run(["git", "-C", ROOT, "worktree", "add", "--detach", wt, LOJAS_LADOS_ANTES])
    try:
        _run([sys.executable, os.path.join(wt, "avenida", "builder", "build.py")])
        _run([sys.executable, os.path.join(wt, "avenida", "tools", "preview", "export.py"),
              os.path.join(wt, "avenida", "place", "AvenidaDoAssalto.rbxlx"), cena])
    finally:
        _run(["git", "-C", ROOT, "worktree", "remove", "--force", wt])
        shutil.rmtree(tmp, ignore_errors=True)
    return cena


def desenhos_lojas_lados(pasta):
    os.makedirs(pasta, exist_ok=True)
    depois = os.path.join(pasta, "depois_m.json")
    _run([sys.executable, os.path.join(HERE, "export.py"), PLACE, depois])
    cams = [cam for _, cam in LOJAS_LADOS]
    for quando, cena in (("antes", _cena_antes(pasta)), ("depois", depois)):
        cru = os.path.join(pasta, "cru", quando)
        _run(["node", os.path.join(HERE, "render.mjs"), cena, cru, *cams])
        for nome, cam in LOJAS_LADOS:
            shutil.copyfile(os.path.join(cru, f"{cam}.png"), os.path.join(pasta, f"{quando}_{nome}.png"))


DESENHOS["lojas_lados"] = desenhos_lojas_lados  # junta ao registro de cima (a 45_lojas_lados, parte E, Task 1)

FOLHAS.append(dict(
    nome="45_lojas_lados", titulo="Laterais e fundos das lojas", desenhos="lojas_lados",
    subtitulo="As paredes dos lados e de trás das lojas eram grandes e lisas, parecendo caixas. Agora cada loja tem janelas, "
              "calhas, ar-condicionado, caixas de luz e cartazes, do seu jeito. A frente das lojas continua como era.",
    colunas=2,
    fotos=[
        ("antes_joalheria", None, [], "Joalheria, antes|O lado, todo branco e liso"),
        ("depois_joalheria", None, [], "Joalheria, depois|Janelas douradas, calha, caixas de luz e ar-condicionado"),
        ("antes_quiosque", None, [], "Quiosque, antes|O lado de tábuas, sem nada"),
        ("depois_quiosque", None, [], "Quiosque, depois|Janelas, cartaz cor-de-rosa, ar-condicionado e calhas"),
        ("antes_posto_lado", None, [], "Posto, antes (lado)|Só os dois painéis vermelhos"),
        ("depois_posto_lado", None, [], "Posto, depois (lado)|Janelas, cartaz e caixa de luz entre os painéis"),
        ("antes_posto_fundo", None, [], "Posto, antes (fundo)|Só parede laranja e a porta dos fundos"),
        ("depois_posto_fundo", None, [], "Posto, depois (fundo)|Janela grande, ar-condicionado, cartaz e caixa de luz; a porta dos fundos fica livre"),
    ],
    nota="O que entrou"
         "|Cinco tipos de enfeite, de pequenos (caixa de luz, cartaz) a bem grandes (as janelas), espalhados pelas laterais e pelo fundo "
         "das cinco lojas (a Pastelaria e os Eletrônicos também ganharam): janela com peitoril, calha, ar-condicionado, caixa de luz e cartaz. A moldura das janelas e o papel dos "
         "cartazes pegam a cor de cada loja."
         "|Ficam rentes à parede e não atrapalham nada: ninguém esbarra neles, e a porta da frente, a porta dos fundos e as "
         "vitrines continuam livres."
         "|Se um enfeite não carregar no celular, aparece no lugar dele uma versão simples, de caixinhas, e nada some."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando: a luz e as sombras do jogo de verdade são um pouco "
         "diferentes."),
)


# ---- 46_gramado (parte E, Task 2): o gramado em volta das bases e das zonas 1 e 5, antes e depois
# O "antes" é o lugar do commit em que a tarefa começou (um worktree temporário, montado e removido aqui, na pasta TMPDIR); o
# "depois", o de agora. Câmeras: o gramado atrás das bases, o gramado da zona 1 (o Bairro) e o da zona 5 (o Bairro Nobre).
GRAMADO_ANTES = "b9fdb8f"
GRAMADO = [
    ("bases", "cam:-30,9,-205:-72,5,-232:0"),
    ("zona1", "cam:150,8,-125:150,4,-102:1"),
    ("zona5", "cam:860,6,50:857,2,80:5"),
]


def _cena_do_commit(pasta, commit, nome):
    """O m.json do lugar do `commit`, num git worktree temporário (montado e apagado aqui); a cena fica em <pasta>/<nome>."""
    cena = os.path.join(pasta, nome)
    if os.path.exists(cena):
        return cena
    import tempfile

    tmp = tempfile.mkdtemp(prefix="avenida_antes_")
    wt = os.path.join(tmp, "wt")
    _run(["git", "-C", ROOT, "worktree", "add", "--detach", wt, commit])
    try:
        _run([sys.executable, os.path.join(wt, "avenida", "builder", "build.py")])
        _run([sys.executable, os.path.join(HERE, "export.py"), os.path.join(wt, "avenida", "place", "AvenidaDoAssalto.rbxlx"), cena])
    finally:
        _run(["git", "-C", ROOT, "worktree", "remove", "--force", wt])
        shutil.rmtree(tmp, ignore_errors=True)
    return cena


def desenhos_gramado(pasta):
    os.makedirs(pasta, exist_ok=True)
    depois = os.path.join(pasta, "depois_m.json")
    _run([sys.executable, os.path.join(HERE, "export.py"), PLACE, depois])
    cams = [cam for _, cam in GRAMADO]
    for quando, cena in (("antes", _cena_do_commit(pasta, GRAMADO_ANTES, "antes_m.json")), ("depois", depois)):
        cru = os.path.join(pasta, "cru", quando)
        _run(["node", os.path.join(HERE, "render.mjs"), cena, cru, *cams])
        for nome, cam in GRAMADO:
            shutil.copyfile(os.path.join(cru, f"{cam}.png"), os.path.join(pasta, f"{quando}_{nome}.png"))


DESENHOS["gramado"] = desenhos_gramado  # junta ao registro de cima (a 46_gramado, parte E, Task 2)

FOLHAS.append(dict(
    nome="46_gramado", titulo="Gramado com mais vida", desenhos="gramado",
    subtitulo="O gramado em volta das bases e nos bairros era um tapete liso, só o xadrez. Agora tem árvores altas, árvores "
              "floridas, tufos de flores e tocos bem maiores, cada um de um jeito, espalhados pelos cantos.",
    fotos=[
        ("antes_bases", None, [], "Atrás das bases, antes|Só o xadrez verde e as árvores redondas de sempre"),
        ("antes_zona1", None, [], "O Bairro, antes|Gramado liso atrás das casinhas"),
        ("antes_zona5", None, [], "O Bairro Nobre, antes|Gramado escuro e vazio ao lado da mansão"),
        ("depois_bases", None, [], "Atrás das bases, depois|Uma árvore alta e fina, e tocos de árvore"),
        ("depois_zona1", None, [], "O Bairro, depois|Tufos de flores e tocos maiores atrás das casinhas"),
        ("depois_zona5", None, [], "O Bairro Nobre, depois|Árvore florida lilás e tocos no gramado"),
    ],
    nota="O que entrou"
         "|Quatro enfeites novos: árvore alta e fina, árvore florida de copa rosa, branca, pêssego ou lilás, tufo de flores e "
         "toco de árvore com cogumelo. Cada um sai num tamanho e num giro diferentes, então nenhum vizinho parece cópia."
         "|Uma parte das árvores redondas que já existiam foi trocada por árvores altas e floridas (uma por uma, então quase não pesa mais "
         "no celular), e os tufos e tocos ficam grandes o bastante para a gente reparar."
         "|Só o tronco das árvores é duro. Tufos e tocos a gente atravessa, e nada fica em cima de calçada, caminho das bases, "
         "terreno, porta ou parede de loja."
         "|São poucos de propósito: o jogo precisa rodar leve no celular, e o mapa já estava perto do limite. Onde sobrava menos "
         "(o Bairro e as bases que ele enxerga) entraram mais tufos e tocos, que são baratos, e poucas árvores."
         "|Se um enfeite não carregar no celular, aparece no lugar dele uma versão simples, de caixinhas, e nada some."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando: a luz e as sombras do jogo de verdade são um pouco "
         "diferentes."),
)


# ---- 47_enfeites (parte E, Task 3): a caixa de correio, a trave, o balanço, a toalha, a bola de mato, o telão e a poça de lava, antes e depois
# O "antes" é o lugar do commit em que a tarefa começou (um worktree temporário, montado e removido aqui, na pasta TMPDIR); o "depois",
# o de agora. Uma câmera para cada enfeite.
ENFEITES_ANTES = "35f4b01"
ENFEITES = [
    ("caixa", "cam:131.5,4.4,67.5:135.6,3.6,72.7:1"),
    ("trave", "cam:106,4,-197:96,2.4,-189:1"),
    ("balanco", "cam:113,3.2,172.5:110.4,4.2,177.3:1"),
    ("toalha", "cam:373,3.5,36.5:380,0.5,43:2"),
    ("mato", "cam:498,2.4,-62.5:503.8,0.7,-67.5:3"),
    ("telao", "cam:763,25,62:763,28,83:4"),
    ("lava", "cam:1480,7,88:1481,0,74:8"),
]


def desenhos_enfeites(pasta):
    os.makedirs(pasta, exist_ok=True)
    depois = os.path.join(pasta, "depois_m.json")
    _run([sys.executable, os.path.join(HERE, "export.py"), PLACE, depois])
    cams = [cam for _, cam in ENFEITES]
    for quando, cena in (("antes", _cena_do_commit(pasta, ENFEITES_ANTES, "antes_m.json")), ("depois", depois)):
        cru = os.path.join(pasta, "cru", quando)
        _run(["node", os.path.join(HERE, "render.mjs"), cena, cru, *cams])
        for nome, cam in ENFEITES:
            shutil.copyfile(os.path.join(cru, f"{cam}.png"), os.path.join(pasta, f"{quando}_{nome}.png"))


DESENHOS["enfeites"] = desenhos_enfeites  # junta ao registro de cima (a 47_enfeites, parte E, Task 3)
FOLHAS.append(dict(
    nome="47_enfeites", titulo="Enfeites redondos", desenhos="enfeites",
    subtitulo="A caixa de correio, a trave, o balanço, a toalha, a bola de mato, o telão de neon e a poça de lava eram caixinhas "
              "retas. Agora são redondos, de desenho animado, e os que se repetem mudam de cor, de tamanho e de giro.",
    colunas=2,
    fotos=[
        ("antes_caixa", None, [], "Caixa de correio, antes|Uma caixinha vermelha e reta no poste"),
        ("depois_caixa", None, [], "Caixa de correio, depois|Redonda, com a bandeirinha azul"),
        ("antes_trave", None, [], "Trave, antes|Só três barras retas"),
        ("depois_trave", None, [], "Trave, depois|Barras redondas e uma rede por trás"),
        ("antes_balanco", None, [], "Balanço de pneu, antes|Um galho reto e um pneu liso"),
        ("depois_balanco", None, [], "Balanço de pneu, depois|Galho redondo, duas cordas e um pneu com furo"),
        ("antes_toalha", None, [], "Toalha de praia, antes|Um retângulo azul liso"),
        ("depois_toalha", None, [], "Toalha de praia, depois|Cantos redondos e listras"),
        ("antes_mato", None, [], "Bola de mato, antes|Uma bola lisa de uma cor só"),
        ("depois_mato", None, [], "Bola de mato, depois|Um emaranhado de tufos em três tons"),
        ("antes_telao", None, [], "Telão de neon, antes|Moldura reta e escura"),
        ("depois_telao", None, [], "Telão de neon, depois|Moldura redonda com um tubo de neon em volta"),
        ("antes_lava", None, [], "Poça de lava, antes|Um retângulo aceso"),
        ("depois_lava", None, [], "Poça de lava, depois|Contorno torto, sem cantos retos"),
    ],
    nota="O que entrou"
         "|Sete enfeites redondos no lugar dos de caixinha: 21 caixas de correio, 2 traves, 1 balanço de pneu, 5 toalhas de praia, "
         "10 bolas de mato, 4 telões de neon e 6 poças de lava. Estão nos mesmos lugares de antes."
         "|As caixas de correio das casinhas saem em seis cores, e as toalhas, as bolas de mato e as poças mudam de tamanho e de giro "
         "de uma para a outra, então os vizinhos não parecem cópia. As caixas das bases continuam na cor de cada base."
         "|Ninguém esbarra nelas: toalha, poça, bola de mato, caixa, balanço e telão são só para olhar. Só os postes das traves são "
         "duros, como já eram."
         "|São leves de propósito: o mapa já estava perto do limite do celular, então cada modelo é pequeno e o Bairro, que tem mais "
         "caixas de correio, usa só um pouco do que sobrava."
         "|Se um enfeite não carregar no celular, aparece no lugar dele a versão simples, de caixinhas, e nada some."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando: a luz e as sombras do jogo de verdade são um pouco "
         "diferentes."),
)


# ---- 48_deserto_praca (parte E, Task 4): o Deserto com ossada, placa e poste, o disco de nascer da praça e o sapê do Quiosque, antes e depois
# O "antes" é o lugar do commit em que a tarefa começou (um worktree temporário, como nas folhas de antes); o "depois", o de agora.
DESERTO_ANTES = "cb3a6c9"
DESERTO_PRACA = [
    ("ossada", "cam:571,3.2,-82:577,0.6,-89:3"),
    ("placa", "cam:468,4.2,26:462,3,34:3"),
    ("poste", "cam:482,5,38:473,4,48:3"),
    ("disco", "cam:0,6,40:0,0.4,28:0"),
    ("quiosque", "cam:345,16,-4:372,20,-28:2"),
]


def desenhos_deserto_praca(pasta):
    os.makedirs(pasta, exist_ok=True)
    depois = os.path.join(pasta, "depois_m.json")
    _run([sys.executable, os.path.join(HERE, "export.py"), PLACE, depois])
    cams = [cam for _, cam in DESERTO_PRACA]
    # o Quiosque do antes é o MESMO modelo (a FachadaQuiosque) com o sapê liso: a foto do antes usa uma cópia da pasta de FBX com o
    # FBX daquele commit no lugar do de agora (a prévia lê os FBX do art/blender/out)
    antigos = os.path.join(pasta, "fbx_antes")
    if not os.path.exists(antigos):
        shutil.copytree(os.path.join(BLENDER, "out"), antigos, ignore=shutil.ignore_patterns("*.png"))
        fbx = subprocess.run(["git", "-C", ROOT, "show", f"{DESERTO_ANTES}:avenida/art/blender/out/FachadaQuiosque.fbx"], check=True,
                             capture_output=True).stdout
        with open(os.path.join(antigos, "FachadaQuiosque.fbx"), "wb") as f:
            f.write(fbx)
    for quando, cena in (("antes", _cena_do_commit(pasta, DESERTO_ANTES, "antes_m.json")), ("depois", depois)):
        cru = os.path.join(pasta, "cru", quando)
        _run(["env", f"AVENIDA_MODELS_DIR={antigos}"] * (quando == "antes") + ["node", os.path.join(HERE, "render.mjs"), cena, cru, *cams])
        for nome, cam in DESERTO_PRACA:
            shutil.copyfile(os.path.join(cru, f"{cam}.png"), os.path.join(pasta, f"{quando}_{nome}.png"))


DESENHOS["deserto_praca"] = desenhos_deserto_praca  # junta ao registro de cima (a 48_deserto_praca, parte E, Task 4)
FOLHAS.append(dict(
    nome="48_deserto_praca", titulo="Deserto, ponto de nascer e Quiosque", desenhos="deserto_praca",
    subtitulo="O Deserto estava vazio entre as pedras e os cactos, o ponto de nascer era uma placa quadrada lisa e o telhado do Quiosque "
              "era uma capa lisa de palha. Agora tem ossada, placa velha e poste torto na areia, uma estrela dourada no chão onde o "
              "jogador nasce e o telhado do Quiosque em fileiras de palha.",
    colunas=2,
    fotos=[
        ("antes_ossada", None, [], "Deserto, antes|Só o chão laranja, com uma mesa de pedra ao fundo"),
        ("depois_ossada", None, [], "Deserto, depois|Uma ossada deitada na areia, com a caveira e as costelas"),
        ("antes_placa", None, [], "Deserto, antes|O arco de pedra e o chão vazio, com a praia ao fundo"),
        ("depois_placa", None, [], "Deserto, depois|Uma placa de seta velha, torta, com uma tábua quebrada pendurada"),
        ("antes_poste", None, [], "Deserto, antes|Só o arco de pedra e a casinha ao fundo"),
        ("depois_poste", None, [], "Deserto, depois|Um poste de luz torto, com um fio solto pendurado"),
        ("antes_disco", None, [], "Ponto de nascer, antes|Uma placa quadrada lisa no chão da praça"),
        ("depois_disco", None, [], "Ponto de nascer, depois|Um disco redondo, rente ao chão, com uma estrela dourada em relevo baixo"),
        ("antes_quiosque", None, [], "Quiosque, antes|O telhado de palha liso, uma capa só"),
        ("depois_quiosque", None, [], "Quiosque, depois|O telhado em fileiras de palha de tons diferentes, de franja em pontas"),
    ],
    nota="O que entrou"
         "|No Deserto: 6 ossadas, 6 placas velhas e 4 postes tortos, espalhados longe da avenida, das portas, das lojas e das pistas dos "
         "pedestres. A ossada é só para olhar; na placa e no poste só o pé bate, como num tronco de árvore."
         "|No ponto de nascer da praça: um disco com uma estrela dourada em relevo baixo, do mesmo tamanho e no mesmo lugar da placa "
         "quadrada de antes. O disco é só para olhar: ninguém esbarra nele, e ele fica rente ao chão, então os pés de quem pisa nele "
         "não afundam."
         "|No Quiosque: o telhado de palha ganhou fileiras, cada uma de um tom, uma por cima da outra."
         "|Se um modelo não carregar no celular, aparece no lugar dele a versão simples, de caixinhas, e nada some."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando: a luz e as sombras do jogo de verdade são um pouco "
         "diferentes."),
)


# ---- 49_em_breve (parte E, Task 5): as zonas 6 a 8 ("Em breve", fechadas) com o portal e as praças cheias, antes e depois
# O "antes" é o lugar do commit em que a tarefa começou (um worktree temporário, montado e removido aqui, na pasta TMPDIR); o "depois",
# o de agora. As câmeras: o portal visto da avenida (zona 5), as praças vistas por cima da barreira e de cima.
EM_BREVE_ANTES = "1cb3cd3"
EM_BREVE = [
    ("portal", "cam:1012,8,-4:1045,15,0:5"),  # da avenida, na zona 5, olhando a barreira
    ("cima", "cam:1000,70,-80:1200,0,20:6"),  # de cima do fim da zona 5, olhando as zonas 6 e 7
    ("zona6_arvores", "cam:1120,14,24:1170,4,70:6"),
    ("zona6_obra", "cam:1062,12,-24:1092,3,-48:6"),
    ("zona7", "cam:1350,16,26:1405,4,70:7"),
    ("zona8", "cam:1470,20,22:1520,2,75:8"),
]


def desenhos_em_breve(pasta):
    os.makedirs(pasta, exist_ok=True)
    depois = os.path.join(pasta, "depois_m.json")
    _run([sys.executable, os.path.join(HERE, "export.py"), PLACE, depois])
    cams = [cam for _, cam in EM_BREVE]
    for quando, cena in (("antes", _cena_do_commit(pasta, EM_BREVE_ANTES, "antes_m.json")), ("depois", depois)):
        cru = os.path.join(pasta, "cru", quando)
        _run(["node", os.path.join(HERE, "render.mjs"), cena, cru, *cams])
        for nome, cam in EM_BREVE:
            shutil.copyfile(os.path.join(cru, f"{cam}.png"), os.path.join(pasta, f"{quando}_{nome}.png"))


DESENHOS["em_breve"] = desenhos_em_breve  # junta ao registro de cima (a 49_em_breve, parte E, Task 5)
FOLHAS.append(dict(
    nome="49_em_breve", titulo="As zonas Em breve, bonitas e fechadas", desenhos="em_breve",
    subtitulo="As zonas 6, 7 e 8 continuam fechadas, mas deixaram de ser só chão. A barreira ganhou um portal com arco, letreiro e "
              "lâmpadas, e as três praças atrás dela ganharam árvores, canteiros, tocos, pedras e cerca de obra (e mais poças de lava no Vulcão, que esta foto não mostra).",
    colunas=2,
    fotos=[
        ("antes_portal", None, [], "A barreira, antes|Uma parede lisa com a placa EM BREVE e as três artes"),
        ("depois_portal", None, [], "A barreira, depois|Um arco amarelo com lâmpadas coloridas e o letreiro NOVAS ZONAS"),
        ("antes_cima", None, [], "As zonas 6 e 7 de cima, antes|Chão quadriculado vazio, só o prédio em obra e os tapumes"),
        ("depois_cima", None, [], "As zonas 6 e 7 de cima, depois|O arco na entrada e, no chão, árvores, tufos de flores e tocos"),
        ("antes_zona6_arvores", None, [], "Centro Financeiro, antes|Só o prédio em obra e o operário, no chão quadriculado"),
        ("depois_zona6_arvores", None, [], "Centro Financeiro, depois|Uma árvore alta e uma árvore de copa clara no chão"),
        ("antes_zona6_obra", None, [], "A obra do Centro Financeiro, antes|O prédio em obra sozinho, sem cerca"),
        ("depois_zona6_obra", None, [], "A obra do Centro Financeiro, depois|Cavaletes vermelhos e brancos e um cone na frente do prédio, flores no chão"),
        ("antes_zona7", None, [], "Montanha Nevada, antes|Neve lisa, só um monte de terra"),
        ("depois_zona7", None, [], "Montanha Nevada, depois|Uma árvore de folha escura e um toco na neve"),
        ("antes_zona8", None, [], "Vulcão, antes|O prédio em obra e poucas poças de lava, sem cerca"),
        ("depois_zona8", None, [], "Vulcão, depois|Cavaletes e cones na frente do prédio"),
    ],
    nota="O que entrou"
         "|Na barreira: um portal com dois pilares amarelos na calçada, um arco com 11 lâmpadas coloridas e o letreiro NOVAS ZONAS, "
         "em português e em inglês. A placa EM BREVE e as três artes continuam atrás dele, e a barreira de trás continua fechando a avenida: "
         "ninguém passa."
         "|Nas três praças: árvores altas e floridas, canteiros de flores, tufos, tocos e pedras (e, no Vulcão, foram postas mais poças de lava, que a foto não mostra), "
         "cada uma de um tamanho e num giro, sempre no maior espaço vazio que sobrava. A cerca de obra, de cavaletes vermelhos e brancos "
         "e cones, fica na frente dos prédios em obra."
         "|As zonas continuam fechadas: não tem loja, item, porta nem polícia lá, e dá para ver tudo isso só de longe, por cima da barreira."
         "|Só o tronco das árvores é duro; nada novo fica em cima das pistas dos pedestres e das calçadas."
         "|Se um modelo não carregar no celular, aparece no lugar dele a versão simples, de caixinhas, e nada some."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando: a luz e as sombras do jogo de verdade são um pouco "
         "diferentes."),
)


def montar(folha):
    pasta = os.path.join(WORK, folha["nome"])
    rotulos = {arquivo: legenda for arquivo, _, _, legenda in folha["fotos"]}
    if folha.get("modelos"):
        cartao_modelos(folha["modelos"], pasta)
        rotulos[folha["modelos"]["arquivo"]] = folha["modelos"]["legenda"]
    if folha.get("desenho"):
        os.makedirs(pasta, exist_ok=True)
        DESENHOS[folha["nome"]](folha["desenho"], pasta)
        rotulos[folha["desenho"]["arquivo"]] = folha["desenho"]["legenda"]
    faltam = [a for a in rotulos if not os.path.exists(os.path.join(pasta, f"{a}.png"))]
    if faltam:
        sys.exit(f"{folha['nome']}: faltam as fotos {faltam} (rode sem --sem-fotos)")
    sheet.sheet(pasta, os.path.join(ART, folha["nome"] + ".jpg"), cols=folha.get("colunas", 3), labels=rotulos, title=folha["titulo"],
                subtitle=folha["subtitulo"], hero=folha.get("destaque", False), note=folha.get("nota"))

# ---------------------------------------------------------------------------- a 44_parte_c (fechamento da parte C)

# os recortes das folhas 39 a 43 já prontas: (arquivo de saída, folha, caixa (esq, cima, dir, baixo) em pixels da folha)
CORTES_PARTE_C = [
    ("persegue", "40_patrulha", (1200, 835, 1740, 1138)),
    ("recupera", "41_recupera", (1202, 294, 1743, 598)),
    ("fardas", "43_seguranca", (56, 332, 1172, 1134)),
]


def recortes_parte_c(pasta):
    """Os recortes da 44_parte_c das folhas 40 a 43 (as que já existem em art/fase3); o posto e a viatura são renders novos."""
    os.makedirs(pasta, exist_ok=True)
    for arquivo, folha, caixa in CORTES_PARTE_C:
        origem = os.path.join(ART, folha + ".jpg")
        if not os.path.exists(origem):
            sys.exit(f"44_parte_c: falta a folha {folha}.jpg (rode as folhas 39 a 43 antes)")
        Image.open(origem).convert("RGB").crop(caixa).save(os.path.join(pasta, f"{arquivo}.png"))




def desenho_resumo_c(desenho, pasta):
    recortes_parte_c(pasta)
    """O resumo da parte C, no Pillow em 1280 x 720: uma linha por folha (39 a 43), com os números lidos do Config.luau."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        cfg = f.read()
    bloco = re.search(r"Config\.Police = \{(.*?)\n\}", cfg, re.S).group(1)
    vel = re.findall(r"\[(\d)\] = (\d+)", re.search(r"Speed = \{([^}]*)\}", bloco).group(1))
    velocidades = "/".join(v for _, v in vel)
    desiste = int(re.search(r"GiveUpAfter = (\d+)", bloco).group(1))
    nocaute = int(re.search(r"DownTime = (\d+)", bloco).group(1))
    linhas = [
        ("39", "Postos", "viatura com giroflex nas zonas 2 a 5"),
        ("40", "Patrulha", f"{velocidades} por segundo; desiste em {desiste} s"),
        ("41", "Recupera", f"o malote some; tonto por {nocaute} s"),
        ("42", "Fardas", "13 peças e a viatura do Blender"),
        ("43", "Seguranças", "farda por loja: policial, choque, FBI"),
    ]
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    cores = [sheet.AMARELO, (61, 139, 255), (255, 111, 181), (70, 200, 100)]
    for i, (n, nome, texto) in enumerate(linhas):
        y = 80 + i * 130
        cor = cores[i % len(cores)]
        draw.rounded_rectangle((30, y - 52, W - 30, y + 52), radius=22, fill=(31, 36, 58), outline=cor, width=5)
        draw.text((70, y), n, font=pen("title", 54), fill=cor, anchor="lm")
        draw.text((170, y), nome, font=pen("title", 48), fill=sheet.BRANCO, anchor="lm")
        draw.text((480, y), texto, font=pen("label", 32), fill=sheet.APAGADO, anchor="lm")
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["44_parte_c"] = desenho_resumo_c



# ---------------------------------------------------------------------------- a 50_acabamento (fechamento da parte E)
# Os quadros são renders novos (nada de recorte das folhas 45 a 49); o desenho resume as cinco folhas.
FOLHAS.append(dict(
    nome="50_acabamento", titulo="Parte E: o mapa mais bem acabado", destaque=True,
    subtitulo="Resumo da parte E: as lojas ganharam janelas e detalhes nas paredes, o gramado ganhou árvores e flores, os "
              "enfeites de caixinha ficaram redondos, o Deserto e o ponto de nascer ganharam detalhes e as zonas 6 a 8, que "
              "continuam fechadas, ganharam um portal e praças cheias.",
    fotos=[
        ("portal", "cam:1012,8,-4:1045,15,0:5", [], ("O portal NOVAS ZONAS|Na barreira do fim da zona 5, com as zonas "
         "6 a 8 ainda fechadas (folha 49)")),
        ("joalheria", "cam:922,9,12:951,8,44:5", [], ("Lado da Joalheria|Janelas, calha, caixas de luz e "
         "ar-condicionado na parede (folha 45)")),
        ("gramado", "cam:-30,9,-205:-72,5,-232:0", [], ("Gramado atrás das bases|Árvores e tocos no gramado (folha 46)")),
        ("balanco", "cam:113,3.2,172.5:110.4,4.2,177.3:1", [], ("Balanço de pneu|Galho redondo, duas cordas e um pneu com "
         "furo (folha 47)")),
        ("disco", "cam:0,6,40:0,0.4,28:0", [], ("Ponto de nascer|Um disco redondo com uma estrela dourada (folha 48)")),
    ],
    desenho=dict(arquivo="resumo", legenda=("Desenho: o que a parte E traz|As folhas 45 a 49, uma linha para cada")),
    nota="O que a parte E trouxe"
         "|Lojas (folha 45): janelas, calhas, ar-condicionado, caixas de luz e cartazes nas laterais e no fundo das cinco lojas."
         "|Gramado (folha 46): árvores altas e floridas, tufos de flores e tocos, cada um de um tamanho e num giro."
         "|Enfeites (folha 47): caixa de correio, trave, balanço, toalha, bola de mato, telão e poça de lava, antes de caixinhas, "
         "agora redondos."
         "|Deserto e ponto de nascer (folha 48): ossadas, placas e postes na areia, a estrela dourada no chão onde o jogador "
         "nasce e o telhado do Quiosque em fileiras."
         "|Em breve (folha 49): as zonas 6 a 8 continuam fechadas, com um portal na barreira e as praças cheias."
         "|O mapa chegou perto do limite do celular: para as próximas novidades vai ser preciso fazer uma limpeza antes."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando, e nenhuma é posada: a luz e as sombras do jogo de "
         "verdade são um pouco diferentes."),
)


# ---------------------------------------------------------------------------- as animações do corpo e a cena do bueiro (F-7)

PELE, CAMISA, CALCA, SAPATO = "FFCC99", "3D8BFF", "2B3350", "F4F4F8"
FARDA, FARDA_CALCA = "2C3E78", "1E2746"
# clipe: (nome na folha, os momentos em segundos, giro do boneco em graus, distância entre eles, o que ele segura)
CLIPES = [
    ("Punch", "Soco", (0.0, 0.1, 0.18, 0.26, 0.44), 40, 4.3, None),
    ("Melee", "Golpe de taco e pé de cabra", (0.0, 0.16, 0.24, 0.36, 0.62), 40, 5.6, "taco"),
    ("Throw", "Joga o chinelo", (0.0, 0.18, 0.28, 0.38, 0.56), 40, 4.6, "chinelo"),
    ("Shoot", "Tiro: estilingue e pistola", (0.0, 0.08, 0.14, 0.22, 0.36), 50, 4.6, "pistola"),
    ("Dizzy", "Tonto (repete)", (0.0, 0.45, 0.9, 1.35, 1.8), 15, 4.0, None),
    ("Carry", "Com o malote (repete)", (0.0, 0.2, 0.4, 0.6, 0.8), 35, 4.0, "malote"),
    ("GrabCash", "Pega o dinheiro (repete)", (0.0, 0.22, 0.45, 0.68, 0.9), 40, 4.2, None),
    ("ThrowSmoke", "Joga a bomba de fumaça", (0.0, 0.14, 0.24, 0.36, 0.6), 40, 4.4, "bomba"),
    ("DropBanana", "Larga a casca de banana", (0.0, 0.16, 0.28, 0.36, 0.55), -40, 4.2, "casca"),
    ("Slip", "O policial escorrega", (0.0, 0.16, 0.34, 0.8, 1.45), 78, 6.0, "policial"),
    ("SkateOn", "Sobe no skate", (0.0, 0.14, 0.28, 0.42, 0.6), 50, 4.8, "skate"),
    ("SkateRide", "Anda de skate (repete)", (0.0, 0.35, 0.7, 1.05, 1.4), 50, 4.6, "skate"),
    ("SkateFall", "Cai do skate e levanta", (0.0, 0.16, 0.36, 0.75, 1.22), 70, 5.2, None),
    ("HideJump", "Pula na lixeira ou no arbusto", (0.0, 0.14, 0.3, 0.42, 0.55), 60, 4.6, "pulo"),
    ("HideOut", "Sai do esconderijo", (0.0, 0.2, 0.36, 0.5, 0.75), 50, 4.4, None),
    ("SewerDown", "Desce no bueiro", (0.0, 0.16, 0.34, 0.48, 0.6), 30, 4.6, "buraco"),
    ("SewerUp", "Sai do bueiro", (0.12, 0.24, 0.4, 0.62, 0.9), 30, 4.6, "buraco"),
    ("Escaped", "Escapou!", (0.0, 0.25, 0.5, 0.85, 1.4), 20, 4.4, None),
    ("VipPose", "A pose do VIP", (0.24, 0.46, 0.64, 1.1, 2.2), 20, 4.8, None),
]
SOLA = 3.195  # da raiz à sola do boneco padrão (studs)


def _poses(pedidos, pasta):
    """O que o poses.luau responde: o corpo de cada momento, com os clipes do jogo (Shared/BodyClips)."""
    ida, volta = os.path.join(pasta, "pedido.json"), os.path.join(pasta, "poses.json")
    with open(ida, "w", encoding="utf-8") as f:
        json.dump(pedidos, f)
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    subprocess.run([lune, "run", "avenida/tools/preview/poses", ida, volta], cwd=ROOT, check=True)
    with open(volta, encoding="utf-8") as f:
        return json.load(f)


def _peca(nome, cf, tamanho, cor, forma="Block", material=""):
    """Uma peça no formato que o _boneco_servidor lê."""
    return dict(name=nome, cf=cf, size=tamanho, color=cor, gear=False, shape=forma, alpha=0, material=material)


def _corpo(pose, camisa=CAMISA, calca=CALCA, segura=None):
    """As peças do boneco na pose, com o que ele tem na mão (formas simples: no jogo entram os modelos)."""
    from mathutils import Matrix

    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        medidas = json.load(f)["parts"]
    pecas = []
    for nome, cf in pose["parts"].items():
        if nome == "HumanoidRootPart":
            continue
        cor = PELE if nome == "Head" or nome.endswith("Hand") or nome.endswith("LowerArm") else SAPATO if nome.endswith("Foot") else (
            calca if "Leg" in nome or nome == "LowerTorso" else camisa)
        pecas.append(_peca(nome, cf, medidas[nome], cor))

    def junto(de, x, y, z, tamanho, cor, forma="Block", giro=None):
        m = _cframe(pose["parts"][de]) @ Matrix.Translation((x, y, z))
        if giro:
            m = m @ Matrix.Rotation(math.radians(giro[0]), 4, giro[1])
        pecas.append(_peca("Coisa", [m[0][3], m[1][3], m[2][3]] + [m[r][c] for r in range(3) for c in range(3)], tamanho, cor, forma))

    mao = "RightHand"
    if segura == "taco":  # o cabo na mão e o taco para cima do punho (o -Z da mão)
        junto(mao, 0, -0.15, -1.9, (3.2, 0.52, 0.52), "B5763A", "Cylinder", (90, "Y"))
        junto(mao, 0, -0.15, -0.2, (1.0, 0.34, 0.34), "4A3226", "Cylinder", (90, "Y"))
    elif segura == "chinelo" and pose["t"] < 0.3:
        junto(mao, 0, -0.2, -0.8, (0.75, 0.22, 1.7), "FF6A5A")
    elif segura == "pistola":
        junto(mao, 0, -0.75, -0.45, (0.35, 1.5, 0.42), "FF8030")
        junto(mao, 0, -0.1, -0.1, (0.33, 0.4, 0.8), "3DC8C0")
    elif segura == "bomba" and pose["t"] < 0.24:
        junto(mao, 0, -0.6, 0, (1.1, 1.1, 1.1), "343C70", "Ball")
    elif segura == "casca" and pose["t"] < 0.3:
        junto(mao, 0, -0.35, 0, (0.8, 0.4, 0.8), "FFD628")
    elif segura == "malote":
        junto("UpperTorso", 0, 0, 1.05, (1.7, 1.7, 1.2), "8A5A32")
        junto("UpperTorso", 0, 1.0, 1.0, (0.7, 0.5, 0.6), "FFC83D")
    elif segura == "policial":
        junto("Head", 0, 0.55, 0, (1.35, 0.34, 1.35), FARDA_CALCA)
        junto("Head", 0, 0.42, -0.8, (1.1, 0.12, 0.5), "14182C")
    return pecas


def _cena_corpos(lp, corpos):
    """Um Model com cada (peças, matriz que põe na cena); a sola em y = 0."""
    _, Fardas, _ = _blender()
    return _juntar(lp, [_boneco_servidor(lp, Fardas, {"parts": pecas, "gear": {}}, onde) for pecas, onde in corpos])


def _parada(nome, x, y, z, tamanho, cor, forma="Block", eixo=None):
    """Uma peça solta da cena, em pé."""
    r = [0, -1, 0, 1, 0, 0, 0, 0, 1] if eixo == "Y" else [1, 0, 0, 0, 1, 0, 0, 0, 1]
    return _peca(nome, [x, y, z, *r], tamanho, cor, forma)


def desenhos_animacoes(pasta):
    """Uma foto por clipe: cinco momentos, da esquerda para a direita."""
    lp, _, _ = _blender()
    os.makedirs(pasta, exist_ok=True)
    so = [n for n in os.environ.get("CLIPES", "").split(",") if n]  # CLIPES=Punch,Slip: só refaz essas fotos
    poses = iter(_poses([{"clip": nome, "t": t} for nome, _, tempos, *_ in CLIPES for t in tempos] + [{"cloud": 16}], pasta))
    for nome, _, tempos, giro, passo, segura in CLIPES:
        corpos, altura = [], SOLA
        quadros = [next(poses) for _ in tempos]
        if so and nome not in so:
            continue
        for i, pose in enumerate(quadros):
            x = (2 - i) * passo
            sobe = 0.0
            if segura == "pulo":  # o arco que o EscapeFX dá à cópia do boneco (Config.FX.Escape.Hide)
                u = max(0.0, min(1.0, (pose["t"] - 0.165) / 0.385))
                sobe = 4 * u * (1 - u) * 2.6
            pecas = _corpo(pose, FARDA if segura == "policial" else CAMISA, FARDA_CALCA if segura == "policial" else CALCA, segura)
            if segura == "skate":  # o servidor já pôs o skate embaixo dele, que fica mais alto
                pecas = [dict(p, cf=[p["cf"][0], p["cf"][1] + 0.74, *p["cf"][2:]]) for p in pecas]
                pecas.append(_parada("Prancha", 0, 0.62 - SOLA, 0, (1.35, 0.2, 4.4), "FF6A5A"))
                pecas += [_parada("Roda", rx, 0.28 - SOLA, rz, (0.3, 0.5, 0.5), "2ED6C8", "Cylinder") for rx in (-0.5, 0.5) for rz in (-1.3, 1.3)]
            corpos.append((pecas, lp.place((x, altura + sobe, 0), (0, giro, 0))))
            solto = []
            if segura == "buraco":
                solto = [_parada("Aro", 0, 0.03, 0, (0.06, 3.1, 3.1), "A0A2AA", "Cylinder", "Y"), _parada("Fundo", 0, 0.05, 0, (0.06, 2.5, 2.5), "18181E", "Cylinder", "Y")]
            elif segura == "pulo" and i == 4:
                solto = [_parada("Lixeira", 0, 1.3, -1.45, (2.9, 2.6, 0.2), "3FA35A"), _parada("Lixeira", 1.4, 1.3, 0, (0.2, 2.6, 2.9), "3FA35A"),
                         _parada("Lixeira", -1.4, 1.3, 0, (0.2, 2.6, 2.9), "3FA35A"), _parada("Lixeira", 0, 1.3, 1.45, (2.9, 2.6, 0.2), "3FA35A")]
            elif segura == "bomba" and pose["t"] >= 0.24:
                solto = [_parada("Bomba", -1.2, 0.55 if i > 2 else 1.6, -2.0, (1.1, 1.1, 1.1), "343C70", "Ball")] if i < 4 else []
            elif segura in ("casca", "policial") and (segura == "policial" or pose["t"] >= 0.3):
                voa = (0.12, 1.6, 3.6, None, None)[i] if segura == "policial" else 0.12
                solto = [_parada("Casca", 0 if segura == "policial" else -0.8, voa, -0.2 if segura == "policial" else 1.6, (1.1, 0.24, 1.1), "FFD628")] if voa else []
            if solto:
                corpos.append((solto, lp.place((x, 0, 0), (0, 0 if segura == "buraco" else giro, 0))))
        _foto(lp, _cena_corpos(lp, corpos), os.path.join(pasta, f"{nome}.png"), (0, 4.8, -29.5 * passo / 4.4), (0, 2.9, 0), lente=42, tamanho=(960, 540), amostras=12)
    nuvem = next(poses)["balls"]
    if not so or "Smoke" in so:
        cores = ("C4BEDE", "E8E6F6", "FFFFFF")
        bolas = lp.Model("Nuvem", limit=10 ** 7, sharp=lp.ORGANIC_ANGLE)
        for b in nuvem:  # lisas, como as bolas do jogo (raio 11: Config.FX.Escape.Smoke)
            bolas.add(f"Bola{b['Layer']}", _hex(cores[b["Layer"] - 1]), lp.shape_sphere, lp.place((b["X"] * 11, b["Y"] * 11, b["Z"] * 11)),
                      radius=b["R"] * 11, segments=40, rings=24)
        pose = _poses([{"clip": "Punch", "t": 0.0}], pasta)[0]
        cena = _juntar(lp, [bolas, _cena_corpos(lp, [(_corpo(pose), lp.place((13.5, SOLA, -6), (0, 20, 0)))])])
        _foto(lp, cena, os.path.join(pasta, "Smoke.png"),
              (0, 9, -46), (1.5, 6, 0), lente=40, tamanho=(960, 540), amostras=12)


DESENHOS["animacoes"] = desenhos_animacoes  # junta ao registro de cima (a 56_animacoes)

# (arquivo, alpha da cena ou None = a saída, já com a câmera do jogo, legenda)
CENA_BUEIRO = [
    ("olha", 0.03, "0,1 s: a câmera sai de trás dele e a tampa desliza"), ("desce", 0.14, "0,3 s: ele pula, visto de trás e de cima"),
    ("escurece", 0.21, "0,4 s: a câmera entra atrás dele, e escurece"), ("tunel", 0.45, "0,9 s: o túnel, com os anéis e as gotas passando"),
    ("abre", 0.82, "1,6 s: abre na rua da saída"), ("sai", None, "2 s: a tampa salta e ele sai pulando"),
]


def desenhos_bueiro(pasta):
    """A cena do bueiro em seis quadros: o 3D no Blender, na câmera do Cutscenes.Sewer, e o escuro com os anéis no Pillow."""
    lp, _, _ = _blender()
    from mathutils import Vector  # só existe depois do bpy

    os.makedirs(pasta, exist_ok=True)
    cena = _poses([{"sewer": a} for _, a, _ in CENA_BUEIRO if a is not None], pasta)
    macio = lambda u: max(0.0, min(1.0, u)) ** 2 * (3 - 2 * max(0.0, min(1.0, u)))  # noqa: E731
    jogo, alvo_jogo = Vector((3.5, 8.2, 12.5)), Vector((0, 3.4, 0))  # a câmera do jogador, atrás dele (ele olha para -Z)
    for k, (arquivo, alpha, _) in enumerate(CENA_BUEIRO):
        q = cena[k] if alpha is not None else dict(part="sai", u=1, dark=0, rings=[], dive=None)
        cam, alvo = jogo, alvo_jogo
        if q["part"] == "dive":
            atras, altura, mira = q["dive"]
            m = macio(q["u"] * 2)
            cam, alvo = jogo.lerp(Vector((0, altura, atras + 0.01)), m), alvo_jogo.lerp(Vector((0, mira, 0)), m)
        elif q["part"] == "out":
            cam, alvo = Vector((0, 1.5, 6)).lerp(jogo, macio(q["u"])), Vector((0, 2.5, 0)).lerp(alvo_jogo, macio(q["u"]))
        path = os.path.join(pasta, f"{arquivo}.png")
        if q["part"] == "tunnel":
            img = Image.new("RGB", (1280, 720), (0, 0, 0))
        else:
            chao = [_parada("Aro", 0, 0.03, 0, (0.06, 2.8, 2.8), "A0A2AA", "Cylinder", "Y"), _parada("Fundo", 0, 0.05, 0, (0.06, 2.3, 2.3), "18181E", "Cylinder", "Y"),
                    _parada("Meio", 0, 0.02, 14, (0.5, 0.05, 6), "FFD65A"), _parada("Meio", 0, 0.02, -14, (0.5, 0.05, 6), "FFD65A"),
                    _parada("Calcada", 13, 0.2, 0, (8, 0.4, 60), "E4D8C8"), _parada("Calcada", -13, 0.2, 0, (8, 0.4, 60), "E4D8C8")]
            corpos = []
            if q["part"] == "dive":  # a cópia do boneco desce com o clipe, que começa junto com a cena
                corpos.append((_corpo(_poses([{"clip": "SewerDown", "t": alpha * 2}], pasta)[0]), lp.place((0, SOLA, 0))))
                chao.append(_parada("Tampa", 2.66 * macio(alpha * 2 / 0.2), 0.22, 0, (0.22, 2.8, 2.8), "8E929E", "Cylinder", "Y"))
            elif q["part"] == "sai":
                corpos.append((_corpo(_poses([{"clip": "SewerUp", "t": 0.42}], pasta)[0]), lp.place((0, SOLA, 0))))
                chao.append(_parada("Tampa", 2.2, 5.6, 0, (0.22, 2.8, 2.8), "8E929E", "Cylinder"))
                chao += [_parada("Gota", 2.3 * math.cos(i * 2.4), 0.7 + (i % 4) * 0.8, 2.3 * math.sin(i * 2.4), (0.45,) * 3, "5CBEEC", "Ball") for i in range(12)]
            else:
                chao.append(_parada("Tampa", 0, 0.22, 0, (0.22, 2.8, 2.8), "8E929E", "Cylinder", "Y"))
            _foto(lp, _cena_corpos(lp, [(chao, lp.place()), *corpos]), path, tuple(cam), tuple(alvo), lente=14.5, amostras=16, chao=(92, 96, 112))  # 70 graus na vertical, como no jogo
            img = Image.open(path).convert("RGB")
        img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), q["dark"])
        W, H = img.size
        if q["part"] == "tunnel":
            draw = ImageDraw.Draw(img, "RGBA")
            for r in sorted(q["rings"]):
                raio, grossura = (0.05 + r * 1.9) * H / 2, 2 + r * 34
                x, y = W * (0.5 + math.sin(q["u"] * 4) * 0.12 * (1 - r)), H * (0.5 + math.cos(q["u"] * 3) * 0.06 * (1 - r))
                forte = int(255 * (0.85 - 0.5 * r))
                draw.ellipse((x - raio, y - raio, x + raio, y + raio), outline=(74, 104, 120, forte), width=max(2, int(grossura)))
            for i in range(6):
                r = q["rings"][i]
                x, y, g = W * (0.5 + math.cos(i * 2.4) * r * 0.7), H * (0.5 + math.sin(i * 2.4) * r * 0.7), (0.008 + r * 0.04) * H / 2 + 2
                draw.ellipse((x - g, y - g, x + g, y + g), fill=(92, 190, 236, 200))
        if q["part"] != "sai":
            draw = ImageDraw.Draw(img)
            faixa = int(H * 0.11)
            draw.rectangle((0, 0, W, faixa), fill=(0, 0, 0))
            draw.rectangle((0, H - faixa, W, H), fill=(0, 0, 0))
            pen = sheet._Pen(sheet.find_fonts(), 1)
            draw.rounded_rectangle((W - 170, H - 62, W - 20, H - 14), radius=14, fill=(110, 116, 130))
            draw.text((W - 95, H - 38), "Pular ›", font=pen("label", 26), fill=(255, 255, 255), anchor="mm")
        img.save(path)


DESENHOS["bueiro"] = desenhos_bueiro  # junta ao registro de cima (a 56_bueiro)

FOLHAS.append(dict(
    nome="56_animacoes", titulo="O corpo se mexe", desenhos="animacoes",
    subtitulo="As 18 animações do corpo e a nuvem de fumaça. Cada foto mostra cinco momentos do mesmo movimento, da esquerda para a direita. "
              "Todas já tocam no jogo, e qualquer uma pode ser trocada por uma feita por você.",
    fotos=[(nome, None, [], f"{texto} ({nome})") for nome, texto, *_ in CLIPES] + [("Smoke", None, [], "A nuvem da bomba de fumaça (Smoke)")],
    nota="Como ler"
         "|São desenhos posados, com o boneco padrão do Roblox: não é o jogo rodando. As poses são as mesmas do jogo."
         "|O taco, o chinelo, a pistola, o malote, o skate, a bomba e a lixeira estão simplificados. No jogo entram os modelos de verdade."
         "|O nome entre parênteses é o que se usa para trocar a animação (guia: docs/animacoes-do-dono.md)."))
FOLHAS.append(dict(
    nome="56_bueiro", titulo="A viagem pelo bueiro", desenhos="bueiro",
    subtitulo="A cena de 2 segundos de quem foge pelo bueiro, em seis quadros. O botão Pular devolve a câmera na hora.",
    fotos=[(arquivo, None, [], legenda) for arquivo, _, legenda in CENA_BUEIRO],
    nota="Como ler"
         "|Quadros posados, com a rua simplificada: não é o jogo rodando. A câmera, os tempos e o túnel são os da cena."
         "|Com Menos movimento ligado, a tela só escurece e abre na saída."))


def desenho_resumo_e(desenho, pasta):
    """O resumo da parte E, no Pillow em 1280 x 720: uma linha por folha (45 a 49)."""
    linhas = [
        ("45", "Lojas", "janelas e detalhes nas paredes dos lados"),
        ("46", "Gramado", "árvores altas e floridas, flores e tocos"),
        ("47", "Enfeites", "sete enfeites de caixinha viraram redondos"),
        ("48", "Deserto", "ossadas, placas, postes e a estrela de nascer"),
        ("49", "Em breve", "portal NOVAS ZONAS e praças cheias"),
    ]
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    cores = [sheet.AMARELO, (61, 139, 255), (255, 111, 181), (70, 200, 100)]
    for i, (n, nome, texto) in enumerate(linhas):
        y = 70 + i * 645 // 5
        cor = cores[i % len(cores)]
        draw.rounded_rectangle((30, y - 48, W - 30, y + 48), radius=22, fill=(31, 36, 58), outline=cor, width=5)
        draw.text((70, y), n, font=pen("title", 50), fill=cor, anchor="lm")
        draw.text((170, y), nome, font=pen("title", 44), fill=sheet.BRANCO, anchor="lm")
        draw.text((430, y), texto, font=pen("label", 30), fill=sheet.APAGADO, anchor="lm")
    img.save(os.path.join(pasta, f"{desenho['arquivo']}.png"))


DESENHOS["50_acabamento"] = desenho_resumo_e  # junta ao registro de cima (a 50_acabamento, fechamento da parte E)


# ---- 57_modelos_fuga e 57b_modelos_angulos: as peças da fuga e do ranking (art/blender/Fuga.py e Ranking.py)
# Cada modelo como sai no FBX (sem as faces escondidas e com o verso das faces invisível, como no Roblox), rendido no Blender. No
# painel, a lista da tela é POSADA (no jogo quem escreve é a SurfaceGui da peça Screen).
# nome: (script, a câmera da frente, a do outro lado, quanto a câmera se afasta)
MODELOS_FUGA = {
    "BombaFumaca": ("Fuga", (0.3, 0.42, -1.4), (-1.2, 0.5, 0.9), 4.1), "CascaBanana": ("Fuga", (0.75, 0.6, -1.3), (-0.4, 1.5, 1.0), 4.4),
    "Skate": ("Fuga", (1.3, 0.75, -0.9), (-1.25, 0.12, -0.5), 3.4), "LixeiraEsconde": ("Fuga", (0.6, 0.4, -1.4), (-1.2, 0.6, 0.8), 3.8),
    "ArbustoEsconde": ("Fuga", (0.4, 0.4, -1.4), (-1.3, 0.5, 0.8), 3.8), "PainelRanking": ("Ranking", (0.5, 0.12, -1.4), (-0.7, 0.3, 1.3), 3.6),
    "Coroa": ("Ranking", (0.45, 0.45, -1.4), (-1.0, 1.1, 0.9), 3.8),
}


class _ComoNoRoblox:
    """Um ou mais modelos [(Model, x)] para o _foto: o realize() põe na cena o que vai para o FBX (sem as faces escondidas), com o
    verso das faces invisível e sem a Pivot, lado a lado no eixo X. O chão vem do _foto (add)."""

    def __init__(self, lp, modelos, posar=None):
        self.lp, self.modelos, self.posar, self.chao = lp, modelos, posar, None

    def add(self, label, color, *resto, **medidas):
        self.chao = color

    def realize(self):
        import bpy

        lp = self.lp
        malhas = []
        for modelo, x in self.modelos:
            objetos = modelo.realize()
            modelo.lighten(objetos)
            for obj in objetos:
                if obj.name != lp.PIVOT:
                    malhas.append((obj.name, [tuple(v.co) for v in obj.data.vertices], [tuple(q.vertices) for q in obj.data.polygons],
                                   [tuple(n.vector) for n in obj.data.corner_normals], x))
        extra = lp.Model("Posado")
        if self.posar:
            self.posar(lp, extra)
        extra.realize()  # limpa a cena e põe o que é só da foto
        for nome, pontos, faces, normais, x in malhas:
            malha = bpy.data.meshes.new(nome)
            malha.from_pydata([(px + x, py, pz) for px, py, pz in pontos], [], faces)
            malha.polygons.foreach_set("use_smooth", [True] * len(faces))
            malha.normals_split_custom_set(normais)
            partes = nome.split(".")[0].split("_")
            mat = lp.make_material(nome, tuple(int(partes[1][i:i + 2], 16) for i in (0, 2, 4)), partes[2] if len(partes) > 2 else "")
            nos, liga = mat.node_tree.nodes, mat.node_tree.links
            verso, vazio, mistura = nos.new("ShaderNodeNewGeometry"), nos.new("ShaderNodeBsdfTransparent"), nos.new("ShaderNodeMixShader")
            liga.new(verso.outputs["Backfacing"], mistura.inputs["Fac"])
            liga.new(nos.get("Principled BSDF").outputs[0], mistura.inputs[1])
            liga.new(vazio.outputs[0], mistura.inputs[2])
            liga.new(mistura.outputs[0], nos.get("Material Output").inputs["Surface"])
            malha.materials.append(mat)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(nome, malha))
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=90, fill_type="NGON")
        bpy.context.object.data.materials.append(lp.make_material("Chao", self.chao, ""))
        bpy.context.scene.view_settings.exposure = -0.4
        bpy.context.scene.cycles.max_bounces = 3


def _lista_posada(lp, extra):
    """A lista dos três primeiros na tela do painel, só para a foto: a medalha com o número, a barra do nome e a do dinheiro."""
    for k, (cor, largura) in enumerate((((255, 200, 61), 5.4), ((206, 214, 230), 4.6), ((226, 150, 96), 5.0))):
        y = 9.35 - 2.75 * k
        # quem olha de frente vê o +X à esquerda
        extra.cylinder("Medalha", lp.rgb(*cor), 0.1, 0.95, pos=(4.4, y, -0.5), axis="Z", segments=40)
        extra.text("Numero", lp.rgb(30, 36, 70), str(k + 1), 1.5, 0.05, pos=(4.4, y, -0.58))
        for texto, x, w, tom in (("Nome", -2.9, largura, (240, 244, 255)), ("Dinheiro", 3.2, 2.2, (92, 220, 130))):
            barra = lp.rounded_outline([(x, y - 0.42), (x + w, y - 0.42), (x + w, y + 0.42), (x, y + 0.42)], 0.4, steps=6)
            extra.prism(texto, lp.rgb(*tom), [(-u, v) for u, v in reversed(barra)], 0.06, pos=(0, 0, -0.5), plane="XY")


def _modelo(lp, nome):
    import importlib

    script = MODELOS_FUGA[nome][0] if nome in MODELOS_FUGA else {"Lixeira": "Rua", "Arbusto2": "Natureza"}[nome]
    return next(m for m in importlib.import_module(script).build() if m.name == nome)


def _enquadrar(caixas, rumo, longe):
    """A câmera e o alvo que põem a caixa inteira no quadro, olhando de `rumo`."""
    lo = [min(c[0][k] for c in caixas) for k in range(3)]
    hi = [max(c[1][k] for c in caixas) for k in range(3)]
    alvo = [(a + b) / 2 for a, b in zip(lo, hi)]
    n = math.sqrt(sum(v * v for v in rumo))
    d = math.dist(lo, hi) / 2 * longe
    return [a + v / n * d for a, v in zip(alvo, rumo)], alvo


FUGA_FOTO = dict(tamanho=(1120, 630), amostras=14, chao=(126, 150, 190))  # um pouco maior que o cartão da folha


def desenhos_modelos_fuga(pasta):
    lp, _, _ = _blender()
    os.makedirs(pasta, exist_ok=True)
    for nome, (_, frente, _, longe) in MODELOS_FUGA.items():
        m = _modelo(lp, nome)
        s = m.stats()
        cam, alvo = _enquadrar([(s["min"], s["max"])], frente, longe)
        _foto(lp, _ComoNoRoblox(lp, [(m, 0)], _lista_posada if nome == "PainelRanking" else None), os.path.join(pasta, f"{nome}.png"), cam, alvo,
              **FUGA_FOTO)
    # os esconderijos do lado do objeto de hoje, na mesma escala
    fila, caixas = [], []
    for nome, x in (("Lixeira", 3.2), ("LixeiraEsconde", 1.5), ("Arbusto2", -1.6), ("ArbustoEsconde", -5.4)):
        m = _modelo(lp, nome)
        s = m.stats()
        fila.append((m, x))
        caixas.append(([s["min"][0] + x, *s["min"][1:]], [s["max"][0] + x, *s["max"][1:]]))
    cam, alvo = _enquadrar(caixas, (0.05, 0.3, -1.4), 3.1)
    _foto(lp, _ComoNoRoblox(lp, fila), os.path.join(pasta, "troca.png"), cam, alvo, **FUGA_FOTO)


def desenhos_modelos_angulos(pasta):
    lp, _, _ = _blender()
    os.makedirs(pasta, exist_ok=True)
    for nome, (_, frente, outro, longe) in MODELOS_FUGA.items():
        for k, rumo in enumerate((frente, outro), 1):
            m = _modelo(lp, nome)
            s = m.stats()
            cam, alvo = _enquadrar([(s["min"], s["max"])], rumo, longe)
            _foto(lp, _ComoNoRoblox(lp, [(m, 0)]), os.path.join(pasta, f"{nome}_{k}.png"), cam, alvo, **FUGA_FOTO)


DESENHOS["modelos_fuga"] = desenhos_modelos_fuga
DESENHOS["modelos_angulos"] = desenhos_modelos_angulos
FOLHAS.append(dict(
    nome="57_modelos_fuga", titulo="Peças novas: a fuga e o ranking", desenhos="modelos_fuga", colunas=2,
    subtitulo="Sete modelos 3D novos, redondos, no estilo dos bichinhos e dos itens das lojas: cinco para fugir da polícia e dois para o ranking.",
    fotos=[
        ("BombaFumaca", None, [], "Bomba de fumaça|Redonda, com o pavio, a faísca acesa e uma nuvenzinha dos dois lados"),
        ("CascaBanana", None, [], "Casca de banana|Aberta em quatro gomos no chão, com as pontinhas marrons"),
        ("Skate", None, [], "Skate|Pontas viradas para cima, lixa com um raio e rodinhas turquesa; o boneco vai em cima"),
        ("LixeiraEsconde", None, [], "Lixeira de se esconder|A tampa entreaberta e dois olhinhos espiando lá de dentro"),
        ("ArbustoEsconde", None, [], "Arbusto de se esconder|Mais cheio, com um vão escuro no meio e florzinhas"),
        ("troca", None, [], "Antes e depois, na mesma escala|A lixeira e o arbusto de hoje, cada um com o novo à direita dele"),
        ("PainelRanking", None, [], "Painel do ranking (lista posada)|Moldura dourada, luzinhas e uma coroa no topo"),
        ("Coroa", None, [], "Coroa do primeiro lugar|Para usar na cabeça: cinco pontas de bolinha e pedras redondas"),
    ],
    nota="Sobre as fotos"
         "|As fotos são do programa que faz os modelos (Blender), não do jogo rodando: a luz do jogo é um pouco diferente."
         "|A lista na tela do painel é só para a foto: no jogo aparecem os jogadores de verdade."
         "|A lixeira e o arbusto novos têm quase o mesmo tamanho e ficam no mesmo lugar dos de hoje."
         "|Cada peça da fuga tem até 600 triângulos; o painel e a coroa, até 1.200: leves para o celular."),
)
FOLHAS.append(dict(
    nome="57b_modelos_angulos", titulo="Peças novas de dois lados", desenhos="modelos_angulos", colunas=2,
    subtitulo="Cada uma das sete peças da folha 57 vista de frente e do outro lado.",
    fotos=[(f"{nome}_{k}", None, [], f"{titulo}|{lado}")
           for nome, titulo in (("BombaFumaca", "Bomba de fumaça"), ("CascaBanana", "Casca de banana"), ("Skate", "Skate"),
                                ("LixeiraEsconde", "Lixeira de se esconder"), ("ArbustoEsconde", "Arbusto de se esconder"),
                                ("PainelRanking", "Painel do ranking"), ("Coroa", "Coroa do primeiro lugar"))
           for k, lado in ((1, "De frente"), (2, "Do outro lado"))],
))


# ---------------------------------------------------------------------------- 59 a 61: o ranking dos mais ricos
# A lista do canto da tela é do Roblox e as linhas dos painéis quem escreve é a tela de cada jogador: as duas saem POSADAS, com nomes de
# exemplo. O fundo da 59 é a tela de verdade do jogo montada pelo screens_check num servidor do Roblox (art/fase3/ui/15 e 16), e a
# lista por cima é um desenho. O boneco do primeiro lugar é um de blocos (no jogo, a roupa da conta), com a coroa do modelo.

RANKING_EXEMPLO = {
    "Board_Now": [("CapitaoTrovao", 1284000000), ("BiaDoMalote", 342700000), ("NinjaDaPraca", 98100000), ("Zeca_Turbo", 41500000),
                  ("LunaVeloz", 12500000), ("PipocaDoce", 8730000), ("ReiDaEsteira", 2100000), ("MestreCoxinha", 950400),
                  ("TatuSorrateiro", 412000), ("Gui_Foguete", 87300)],
    "Board_Week": [("LunaVeloz", 9800000), ("CapitaoTrovao", 7420000), ("PipocaDoce", 5100000), ("Gui_Foguete", 1950000),
                   ("BiaDoMalote", 1200000), ("TatuSorrateiro", 640000), ("ReiDaEsteira", 310500), ("Zeca_Turbo", 98200),
                   ("MestreCoxinha", 41000), ("NinjaDaPraca", 8900)],
}
RANKING_BONECO = dict(pele=(224, 172, 128), camisa=(58, 110, 230), calca=(44, 48, 78), tenis=(245, 245, 250), ouro=(255, 200, 61))


def _ranking_curto(n):
    """O RankingRules.Short."""
    for tamanho, letra in ((10 ** 9, "B"), (10 ** 6, "M"), (10 ** 3, "K")):
        if n >= tamanho:
            d = n * 10 // tamanho
            return f"${d // 10}" + (f",{d % 10}" if d % 10 else "") + letra
    return f"${n}"


def _cena_ranking(pasta):
    """A cena da prévia com as linhas de exemplo nos dois painéis (nos lugares e cores do builder/ranking.py) e o boneco do primeiro."""
    from PIL import ImageFont

    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import ranking

    with open(os.path.join(WORK, "m.json"), encoding="utf-8") as f:
        cena = json.load(f)
    fonte = ImageFont.truetype(next(p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",) if os.path.exists(p)), 100)
    cor = lambda c: (c[0] << 16) + (c[1] << 8) + c[2]  # noqa: E731
    cena["texts"] = [t for t in cena["texts"] if t.get("key") != "RANKING_LOADING"]
    s = ranking.SCALE
    for nome, _, _, x, z in ranking.BOARDS:
        r = math.radians(ranking.yaw(x, z))
        frente = (-math.sin(r), -math.cos(r))
        u = [-math.cos(r), 0.0, math.sin(r)]  # a direita de quem olha a tela
        W, H = 12.0 * s, 9.0 * s

        def por(px, py, w, h, camada, **extra):  # um pedaço da tela, em frações dela
            d = 0.65 * s + 0.04 + 0.004 * camada
            dx, dy = (px + w / 2 - 0.5) * W, (0.5 - py - h / 2) * H
            cena["texts"].append(dict(c=[x + frente[0] * d + u[0] * dx, ranking.FLOOR + 6.5 * s + dy, z + frente[1] * d + u[2] * dx],
                                      u=u, v=[0.0, 1.0, 0.0], w=w * W, h=h * H, layer=camada, key=None, **extra))

        def escreve(texto, px, py, w, h, c, lado):
            alto = 0.86 * h * H  # a altura da letra na prévia (main.js, textMesh)
            largo = w if lado == "m" else min(w, fonte.getlength(texto) / 100 * alto / W / 0.95)
            por(px + dict(e=0, m=(w - largo) / 2, d=w - largo)[lado], py, largo, h, 2, text=texto, color=cor(c))

        for k, (quem, valor) in enumerate(RANKING_EXEMPLO[nome]):
            y0 = 0.155 + 0.083 * k
            por(0.03, y0, 0.94, 0.075, 1, text="", color=0, bg=cor((36, 44, 84)), radius=0.17)
            medalha = ranking.MEDALS[k] if k < len(ranking.MEDALS) else ranking.SOFT
            escreve(str(k + 1), 0.04, y0 + 0.006, 0.10, 0.063, medalha, "m")
            escreve(quem, 0.16, y0 + 0.006, 0.52, 0.063, ranking.WHITE, "e")
            escreve(_ranking_curto(valor), 0.69, y0 + 0.006, 0.26, 0.063, ranking.MONEY, "d")
        if nome != "Board_Now":
            continue
        # o boneco em cima do painel: 1 bloco, 2 cilindro (deitado no X), 0 bola; os pés no disco
        pe, B, c, sn = ranking.FLOOR + ranking.STATUE_Y * s, RANKING_BONECO, math.cos(r), math.sin(r)

        def peca(forma, dx, dy, dz, sx, sy, sz, tinta, em_pe=False, grupo=None):
            m = [0.0, -c, sn, 1.0, 0.0, 0.0, 0.0, sn, c] if em_pe else [c, 0.0, sn, 0.0, 1.0, 0.0, -sn, 0.0, c]
            linha = [forma, x + dx * c + dz * sn, pe + dy, z - dx * sn + dz * c, *m, sx, sy, sz, cor(tinta), "SmoothPlastic", 0.0, 0]
            cena["parts"].append(linha + ([grupo] if grupo else []))

        peca(2, 0, 0.2, 0, 0.4, 3.2, 3.2, B["ouro"], em_pe=True)
        for lado in (-1, 1):
            peca(1, lado * 0.52, 0.62, -0.08, 0.95, 0.44, 1.15, B["tenis"])
            peca(1, lado * 0.52, 1.62, 0, 0.92, 1.6, 0.95, B["calca"])
            peca(1, lado * 1.48, 3.75, 0, 0.88, 1.05, 0.92, B["camisa"])
            peca(1, lado * 1.48, 2.85, 0, 0.8, 0.8, 0.84, B["pele"])
            peca(0, lado * 0.24, 5.02, -0.56, 0.17, 0.17, 0.17, (30, 30, 40))
        peca(1, 0, 3.35, 0, 2.0, 1.9, 1.0, B["camisa"])
        peca(1, 0, 3.45, -0.52, 0.7, 0.7, 0.06, B["ouro"])
        peca(2, 0, 4.92, 0, 1.2, 1.2, 1.2, B["pele"], em_pe=True)
        cena["swaps"].append(dict(name="Coroa", model="Workspace/Map/Ranking/Statue/Crown", pos=[x, pe + 5.4, z], yaw=math.degrees(r),
                                  scale=1.15, colors={}, alphas={}))
    os.makedirs(pasta, exist_ok=True)
    saida = os.path.join(pasta, "cena.json")
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(cena, f)
    return saida


def _fotos_ranking(pasta, cameras, cena=None):
    """Tira {arquivo: (câmera, opções)} da cena posada (ou de outra)."""
    cena = cena or _cena_ranking(pasta)
    for opts in dict.fromkeys(tuple(o) for _, o in cameras.values()):
        cru = os.path.join(pasta, "cru", "_".join(opts).strip("-") or "dia")
        grupo = {arquivo: cam for arquivo, (cam, o) in cameras.items() if tuple(o) == opts}
        _run(["node", os.path.join(HERE, "render.mjs"), cena, cru, *opts, *dict.fromkeys(grupo.values())])
        for arquivo, cam in grupo.items():
            shutil.copyfile(os.path.join(cru, f"{cam}.png"), os.path.join(pasta, f"{arquivo}.png"))


def _lista_roblox(img, direita, topo, k, linhas):
    """A lista de jogadores do Roblox, posada: o painel escuro no canto, com a coluna do Config.Ranking.StatName."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        coluna = re.search(r'StatName = "([^"]*)"', f.read()).group(1)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    larg, alt, cab = round(300 * k), round(36 * k), round(30 * k)
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    x0, y1 = direita - larg, topo + cab + alt * len(linhas) + round(8 * k)
    d.rounded_rectangle((x0, topo, direita, y1), radius=round(10 * k), fill=(18, 20, 28, 215))
    pequena, nome_f = pen("sub", round(15 * k)), pen("label", round(17 * k))
    d.text((x0 + 14 * k, topo + cab / 2 + 2), "Pessoas", font=pequena, fill=(190, 196, 210, 255), anchor="lm")
    d.text((direita - 14 * k, topo + cab / 2 + 2), coluna, font=pequena, fill=(190, 196, 210, 255), anchor="rm")
    for i, (nome, valor, eu) in enumerate(linhas):
        y = topo + cab + alt * i
        if eu:  # cor já misturada com a do painel: o Pillow troca o alfa, não soma
            d.rounded_rectangle((x0 + 4 * k, y + 1, direita - 4 * k, y + alt - 1), radius=round(7 * k), fill=(62, 66, 80, 225))
        d.ellipse((x0 + 14 * k, y + 8 * k, x0 + 34 * k, y + 28 * k), fill=(120, 130, 160, 255))
        d.text((x0 + 44 * k, y + alt / 2), nome, font=nome_f, fill=(255, 255, 255, 255), anchor="lm")
        d.text((direita - 14 * k, y + alt / 2), str(valor), font=nome_f, fill=(255, 255, 255, 255), anchor="rm")
    return Image.alpha_composite(img.convert("RGBA"), camada).convert("RGB")


RANKING_LISTA = [("BiaDoMalote", 342700, False), ("NinjaDaPraca", 98100, False), ("Zeca_Turbo", 18400, True), ("Gui_Foguete", 950, False)]


def desenhos_ranking_lista(pasta):
    """Os quadros da 59_ranking_lista: a tela de verdade do jogo (art/fase3/ui) com a lista do Roblox posada por cima."""
    os.makedirs(pasta, exist_ok=True)
    t = _strings_pt()
    pen = sheet._Pen(sheet.find_fonts(), 1)
    pc = Image.open(os.path.join(ART, "ui", "15_ranking_hud_pc.jpg")).convert("RGB")
    _lista_roblox(pc, 1272, 62, 1.0, RANKING_LISTA).save(os.path.join(pasta, "pc.png"))
    cel = Image.open(os.path.join(ART, "ui", "16_ranking_hud_celular.jpg")).convert("RGB")
    quadro = Image.new("RGB", (1280, 720), sheet.CARTAO)
    cel = cel.resize((1280, round(cel.height * 1280 / cel.width)), Image.LANCZOS)
    quadro.paste(cel, (0, (720 - cel.height) // 2))
    quadro.save(os.path.join(pasta, "celular.png"))
    # a conta da coluna, de perto
    perto = _lista_roblox(Image.new("RGB", (1280, 720), sheet.CARTAO), 1040, 70, 2.6, RANKING_LISTA)
    d = ImageDraw.Draw(perto)
    d.text((640, 620), "Dinheiro = carteira + cofre da base", font=pen("title", 46), fill=sheet.AMARELO, anchor="mm")
    perto.save(os.path.join(pasta, "perto.png"))
    # o aviso no topo (Config.UI.Toast), nas duas versões
    aviso = Image.new("RGB", (1280, 720), sheet.CARTAO)
    d = ImageDraw.Draw(aviso)
    for y, rotulo, chave in ((210, "entrou no painel OS MAIS RICOS", "RANKING_ENTERED"), (500, "entrou no painel da semana", "RANKING_ENTERED_WEEK")):
        texto, k = _fill(t[chave], name="LunaVeloz"), 2.5  # o Config.UI.Toast (440 x 44), com a letra encolhendo para caber
        larg, alt = 440 * k, 44 * k
        fonte = next(f for f in (pen("title", n) for n in range(54, 10, -1)) if f.getlength(texto) <= larg - 20 * k)
        d.text((640, y - 62), rotulo, font=pen("sub", 40), fill=sheet.APAGADO, anchor="mm")
        d.rounded_rectangle((640 - larg / 2, y - 10, 640 + larg / 2, y - 10 + alt), radius=25, fill=(22, 33, 62), outline=(61, 220, 107),
                            width=7)
        d.text((640, y - 10 + alt / 2), texto, font=fonte, fill=sheet.BRANCO, anchor="mm", stroke_width=3, stroke_fill=(11, 18, 38))
    aviso.save(os.path.join(pasta, "aviso.png"))


def desenhos_ranking_paineis(pasta):
    _fotos_ranking(pasta, {
        "frente": ("cam:-3,9,25:13,6.5,34:1", []),
        "boneco": ("cam:4.6,15.2,33.5:9.6,14.7,39.5:1", []),
        "semana": ("cam:4.2,6.6,30.6:15.5,6.1,26.6:1", []),
        "praca": ("cam:-22,30,2:9,1,33:1", []),
    })
    _fotos_ranking(pasta, {"carregando": ("cam:-3,9,25:13,6.5,34:1", [])}, os.path.join(WORK, "m.json"))


def desenhos_ranking(pasta):
    _fotos_ranking(pasta, {
        "nascer": ("cam:-13,9,20:16,5.5,33:1", []),
        "ricos": ("cam:-1.8,9.4,25.8:9.6,9.1,39.5:1", []),
        "noite": ("cam:-3,9,25:13,7.5,34:1", ["--clock=21"]),
    })
    desenhos_ranking_lista(pasta)  # a tela do computador
    linhas = [
        ("1", "Lista do canto", "o dinheiro de quem está no servidor, na hora"),
        ("2", "Os mais ricos", "Top 10 do jogo inteiro, lido a cada 3 minutos"),
        ("3", "Boneco e coroa", "o primeiro lugar em cima do painel"),
        ("4", "Da semana", "quem mais ganhou; zera na segunda-feira"),
        ("5", "Aviso", "todos do servidor veem quem entrou no Top 10"),
    ]
    img = Image.new("RGB", (1280, 720), sheet.CARTAO)
    draw = ImageDraw.Draw(img)
    pen = sheet._Pen(sheet.find_fonts(), 1)
    cores = [sheet.AMARELO, (61, 139, 255), (255, 111, 181), (70, 200, 100)]
    for i, (n, nome, texto) in enumerate(linhas):
        y, cor = 70 + i * 645 // 5, cores[i % len(cores)]
        draw.rounded_rectangle((30, y - 48, 1250, y + 48), radius=22, fill=(31, 36, 58), outline=cor, width=5)
        draw.text((66, y), n, font=pen("title", 50), fill=cor, anchor="lm")
        draw.text((120, y), nome, font=pen("title", 42), fill=sheet.BRANCO, anchor="lm")
        draw.text((490, y), texto, font=pen("label", 30), fill=sheet.APAGADO, anchor="lm")
    img.save(os.path.join(pasta, "resumo.png"))


DESENHOS.update(ranking_lista=desenhos_ranking_lista, ranking_paineis=desenhos_ranking_paineis, ranking=desenhos_ranking)
RANKING_NOTA = ("|* Posado: na prévia não tem jogador nem ranking de verdade. Os nomes e os valores são de exemplo, e a lista do canto é um "
                "desenho da lista do Roblox (o tamanho dela no jogo pode mudar um pouco).")
RANKING_NOTA_PAINEL = ("|O painel e a coroa são os modelos do Blender. Até eles serem enviados ao Roblox, o jogo mostra uma versão em blocos."
                       "|* Posado: na prévia não tem jogador nem ranking de verdade; os nomes, os valores e o boneco são de exemplo.")
FOLHAS.extend([
    dict(
        nome="59_ranking_lista", titulo="Ranking: a lista no canto da tela", destaque=False, desenhos="ranking_lista", colunas=2,
        subtitulo="A lista de jogadores do Roblox agora mostra o dinheiro de cada um do servidor, do mais rico para o mais pobre.",
        fotos=[
            ("pc", None, [], ("No computador|A coluna Dinheiro na lista do Roblox. Os contadores de peças foram para a esquerda, para "
             "a lista não cobrir nada. Posado*")),
            ("celular", None, [], ("No celular|A lista começa fechada e a tela fica como era. Posado*")),
            ("perto", None, [], ("A conta|O que está na carteira mais o que está no cofre. Posado*")),
            ("aviso", None, [], ("Aviso no topo|Aparece para todos do servidor quando alguém entra no Top 10. Desenho")),
        ],
        nota="Como funciona|A lista muda na hora: entregou, comprou ou foi roubado, o número acompanha."
             "|Roubar o cofre de alguém diminui o número dele; o seu sobe quando você entrega na sua base." + RANKING_NOTA),
    dict(
        nome="60_ranking_paineis", titulo="Ranking: os dois painéis da praça", destaque=True, desenhos="ranking_paineis", colunas=3,
        subtitulo="Perto do disco da estrela: os 10 mais ricos do jogo inteiro, com o primeiro lugar de coroa em cima, e os 10 que "
                  "mais ganharam na semana.",
        fotos=[
            ("frente", None, [], ("Os dois painéis|Lado a lado, virados para o disco da estrela. Posado*")),
            ("boneco", None, [], ("O primeiro lugar|Um boneco com a roupa da conta dele e a coroa. Aqui, um boneco de blocos. Posado*")),
            ("semana", None, [], ("O painel da semana|Conta o que a pessoa ganhou, mesmo que já tenha gastado. Posado*")),
            ("praca", None, [], ("O lugar na praça|Fora do caminho da avenida e das bases. Posado*")),
            ("carregando", None, [], ("Antes da primeira leitura|O painel espera alguns segundos quando o servidor liga")),
        ],
        nota="Como funciona|Os painéis juntam todos os servidores do jogo e se atualizam a cada 3 minutos."
             "|Quando o primeiro lugar muda, o boneco muda junto. Se o Roblox não mandar a roupa, entra um boneco dourado de coroa."
             "|A semana vira na segunda-feira, à meia-noite de Brasília." + RANKING_NOTA_PAINEL),
    dict(
        nome="61_ranking", titulo="O ranking dos mais ricos", destaque=True, desenhos="ranking", colunas=3,
        subtitulo="Resumo: a lista no canto da tela, os dois painéis da praça, o boneco de coroa e o aviso do Top 10.",
        fotos=[
            ("nascer", None, [], ("Os painéis na praça|Perto do disco da estrela, no começo da avenida. Posado*")),
            ("ricos", None, [], ("Os mais ricos|O Top 10 do jogo inteiro, com o primeiro lugar em cima. Posado*")),
            ("noite", None, [], ("De noite|A tela e as luzinhas continuam acesas. Posado*")),
            ("pc", None, [], ("A lista do canto|Só quem está no mesmo servidor. Posado*")),
            ("resumo", None, [], ("Desenho: o que o ranking traz|As folhas 59 e 60")),
        ],
        nota="Bom saber|Só aparecem o nome público da conta no Roblox e o dinheiro do jogo."
             "|As contas de teste podem ficar de fora: é só pôr o número delas no Config.Ranking.Exclude."
             "|Se o serviço de dados do Roblox falhar, o jogo segue normal e o painel mostra a última lista que leu." + RANKING_NOTA),
])


# ---- 58_fuga: os esconderijos e os bueiros na rua (os lugares saem do builder/hideouts.py: 4 a 6 esconderijos e 2 bueiros por zona)
FOLHAS.append(dict(
    nome="58_fuga", titulo="Fuga: onde se esconder", colunas=2,
    subtitulo="Da Praia ao Bairro Nobre, cada bairro tem de 5 a 6 esconderijos e dois bueiros ligados por um túnel.",
    fotos=[
        ("lixeira", "cam:273.5,4.6,14:278.4,2.4,23:2", [], "Lixeira|Grande e com a tampa aberta: dá para ver qual serve"),
        ("arbusto", "cam:430.5,5.4,18:426.6,2.4,28:3", [], "Arbusto|O redondo, com a toca virada para a rua"),
        ("bueiro", "cam:334.5,6,2:342,0.6,9.5:2", [], "Bueiro|Entra em um, sai no outro do mesmo bairro"),
        ("neon", "cam:682,4.6,15.5:677.6,2.4,23:4", [], "Cidade Neon|A lixeira na calçada do Arcade"),
        ("deserto", "cam:473,4.8,14:478.4,2.4,23:3", [], "Deserto|A lixeira na calçada do Posto"),
        ("nobre", "cam:873,4.8,14:878.4,2.4,23:5", [], "Bairro Nobre|Os mesmos esconderijos até a última zona"),
    ],
    nota="Como funciona"
         "|Segure E no esconderijo. Só dá para entrar se nenhum policial estiver a menos de 8 studs."
         "|Fica até 20 segundos; depois o jogo tira você de lá. Para o mesmo lugar, são 30 segundos de espera."
         "|Quem está levando um malote continua com ele; quem estava segurando o caixa solta."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando."))

# ---- 78_lojinhas_rua e 79_lojinhas_dentro: as cinco lojinhas novas (uma por bairro), da rua e por dentro
# As câmeras saem da tabela do builder/small_shops.py (u para o lado, d para dentro, a partir da frente da lojinha). Na 79 o caixa é o
# modelo Caixa posado (render.mjs --caixa com --progresso=0), como o Shops.dressRegister o monta no jogo.
def _cam_lojinha(sid, de, para):
    """A câmera cam:... no ponto `de` olhando para `para`, os dois (u, altura, d) no frame da lojinha."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import small_shops

    spec = small_shops.SHOPS[sid]
    ponto = [f"{small_shops.center_x(sid) + spec['side'] * u:.1f},{y},{spec['side'] * (small_shops.EDGE + d):.1f}" for u, y, d in (de, para)]
    return f"cam:{ponto[0]}:{ponto[1]}:{spec['zone']}"


def _rua(sid, u=-8):
    return _cam_lojinha(sid, (u, 7, -29), (0, 12, 0))


def _dentro(sid, lado=-1):
    return _cam_lojinha(sid, (lado * 13.5, 9.5, 3), (-lado * 3.5, 2.6, 17))


def _posado(sid):
    return [f"--caixa={sid}", "--progresso=0"]


FOLHAS.append(dict(
    nome="78_lojinhas_rua", titulo="Cinco lojinhas novas", colunas=2,
    subtitulo="Uma por bairro, para um golpe rápido no caminho da loja grande. Cada uma se reconhece de longe pelo telhado: o pão, a "
              "casquinha, o robô de corda, o controle e o relógio.",
    fotos=[
        ("padaria", _rua("Padaria"), [], "Padaria (Bairro)|$ 35 no caixa, 1,8 s segurando"),
        ("sorveteria", _rua("Sorveteria"), [], "Sorveteria (Praia)|$ 165 no caixa, 2,4 s segurando"),
        ("brinquedos", _rua("Brinquedos", 7), [], "Loja de brinquedos (Deserto)|$ 800 no caixa, 3,6 s segurando"),
        ("arcade", _rua("Arcade"), [], "Arcade (Cidade Neon)|$ 4.400 no caixa, 4,8 s segurando"),
        ("relojoaria", _rua("Relojoaria"), [], "Relojoaria (Bairro Nobre)|$ 22.000 no caixa, 6 s segurando"),
        ("lado", _cam_lojinha("Padaria", (-44, 12, -24), (0, 6, 8)), [], "De lado|Janela, cartaz e ar-condicionado nas paredes, como nas lojas grandes"),
    ],
    nota="Como funciona"
         "|É mais rápida que a loja grande do bairro e paga menos: por minuto, a loja grande sempre rende mais. São 2 roubos de caixa por "
         "rodada, e o alarme chama a polícia do mesmo jeito."
         "|No jogo o robô acena, a chave dele gira e o pêndulo do relógio de chão balança."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando: a luz e as sombras do jogo de verdade são um pouco "
         "diferentes. Se um modelo não carregar, aparece no lugar dele uma versão simples, de blocos."))

FOLHAS.append(dict(
    nome="79_lojinhas_dentro", titulo="As lojinhas por dentro", colunas=2,
    subtitulo="Uma sala só, aberta para a rua: o caixa no meio e três itens nos pedestais, um Comum (verde), um Raro (azul) e um Épico "
              "(roxo). Não tem Lendário nem segurança.",
    fotos=[
        ("padaria", _dentro("Padaria", 1), _posado("Padaria"), "Padaria|Pão francês, bolo de morango e sonho de ouro"),
        ("sorveteria", _dentro("Sorveteria"), _posado("Sorveteria"), "Sorveteria|Picolé, milk-shake e sorvete de diamante"),
        ("brinquedos", _dentro("Brinquedos"), _posado("Brinquedos"), "Loja de brinquedos|Pião, robô de corda e urso gigante"),
        ("arcade", _dentro("Arcade", 1), _posado("Arcade"), "Arcade|Fichas, cartucho raro e a pelúcia da garra"),
        ("relojoaria", _dentro("Relojoaria"), _posado("Relojoaria"), "Relojoaria|Despertador, cuco e relógio de bolso"),
        ("padaria_forno", _dentro("Padaria", -1), _posado("Padaria"), "Padaria, o outro lado|A vitrine de pães e o forno aceso"),
    ],
    nota="O que olhar"
         "|Os itens giram no pedestal e somem quando alguém leva, até a próxima rodada."
         "|O caixa das fotos está posado como o servidor o monta no jogo (o mesmo modelo das lojas grandes)."
         "|As fotos são do programa de prévia do mapa, não do jogo rodando."))


# ---------------------------------------------------------------------------- a 76 e a 77: os modelos das cinco lojinhas novas

# cada lojinha: (o id, o arquivo, o nome na placa, o que se vê no telhado, dois móveis e três itens com o nome e a raridade)
LOJINHAS = [
    ("Padaria", "PÃO & PROSA", "Padaria do Bairro: um pão gigante com chaminé",
     [("VitrinePaes", "Vitrine de pães"), ("FornoPadaria", "Forno a lenha")],
     [("PaoFrances", "Pão francês"), ("BoloMorango", "Bolo de morango"), ("SonhoOuro", "Sonho de ouro")]),
    ("Sorveteria", "GELA COCO", "Sorveteria da Praia: uma casquinha de três bolas",
     [("FreezerSorvete", "Freezer de sorvete"), ("MesaSorvete", "Mesinha com guarda-sol")],
     [("Picole", "Picolé"), ("MilkShake", "Milk-shake"), ("SorveteDiamante", "Sorvete de diamante")]),
    ("Brinquedos", "PULA-PULA", "Brinquedos do Deserto: um robô de corda acenando",
     [("EstanteBrinquedos", "Estante de brinquedos"), ("TremBrinquedo", "Trenzinho")],
     [("Piao", "Pião"), ("RoboCorda", "Robô de corda"), ("UrsoGigante", "Urso gigante")]),
    ("Arcade", "ARCADE", "Arcade da Cidade Neon: um controle gigante",
     [("Fliperama", "Fliperama"), ("MaquinaGarra", "Máquina de garra")],
     [("FichasArcade", "Fichas"), ("CartuchoRaro", "Cartucho raro"), ("PeluciaGarra", "Pelúcia da garra")]),
    ("Relojoaria", "RELOJOARIA", "Relojoaria do Bairro Nobre: um relógio com ponteiros",
     [("RelogioPendulo", "Relógio de pêndulo"), ("BalcaoRelojoeiro", "Balcão do relojoeiro")],
     [("Despertador", "Despertador"), ("RelogioCuco", "Relógio cuco"), ("RelogioBolso", "Relógio de bolso")]),
]
LOJINHAS_RARIDADES = ("Item Comum", "Item Raro", "Item Épico")


def _por_na_cena(lp, cena, modelo, onde=(0, 0, 0), giro=0, cor=None, ponteiros=None):
    """Copia o modelo para a cena, sem a Pivot. cor: tudo dessa cor (a silhueta). ponteiros: {rótulo: graus} girados em volta do eixo."""
    import bmesh
    import bpy
    from mathutils import Matrix, Vector

    base = lp.place(onde, (0, giro, 0))
    for chave, grupo in modelo.groups.items():
        if chave == (lp.PIVOT, ""):
            continue
        matriz = base
        if ponteiros and grupo["label"] in ponteiros:
            ponto, eixo = (Vector(modelo.spin_axes[grupo["label"]][k]) for k in ("point", "axis"))
            giro_ponteiro = Matrix.Rotation(math.radians(ponteiros[grupo["label"]]), 4, eixo)
            matriz = base @ Matrix.Translation(ponto) @ giro_ponteiro @ Matrix.Translation(-ponto)
        bm = grupo["bm"].copy()
        bmesh.ops.transform(bm, matrix=matriz, verts=bm.verts)
        malha = bpy.data.meshes.new("cena")
        bm.to_mesh(malha)
        bm.free()
        pintura = cor or grupo["color"]
        material = "" if cor else grupo["material"]
        k = (lp.hexcolor(pintura), material)
        if cena.groups.get(k) is None:
            cena.groups[k] = {"label": grupo["label"], "labels": set(), "color": pintura, "material": material, "bm": bmesh.new()}
        cena.groups[k]["bm"].from_mesh(malha)
        bpy.data.meshes.remove(malha)


def _modelos(*scripts):
    """{nome: Model} dos scripts do art/blender, como foram desenhados."""
    import importlib

    lp = _blender()[0]
    return lp, {m.name: m for script in scripts for m in importlib.import_module(script).build()}


def desenhos_lojinhas_fachadas(pasta):
    """As cinco fachadas com o marco em cima de um prédio de blocos (36 x 13 x 28, como a frente das lojas monta) e as silhuetas."""
    os.makedirs(pasta, exist_ok=True)
    lp, modelos = _modelos("Lojinhas")
    for loja, *_ in LOJINHAS:
        cena = lp.Model("Cena", limit=10**9, sharp=math.radians(46))
        cena.add("Predio", (224, 216, 204), lp.shape_box, lp.place((0, 6.45, 14.2)), size=(35.6, 12.9, 27.4))
        _por_na_cena(lp, cena, modelos["Fachada" + loja])
        _por_na_cena(lp, cena, modelos["Telhado" + loja], (0, 13, 9), ponteiros={"Ponteiro": 60, "PonteiroMin": -60})
        alto = 13 + max(v.co.y for g in modelos["Telhado" + loja].groups.values() for v in g["bm"].verts)
        _foto(lp, cena, os.path.join(pasta, f"{loja}.png"), (18.5, 11, -70), (0, 0.46 * alto, 0), lente=46, tamanho=(1120, 630), amostras=16)
    # as silhuetas: só os marcos, de uma cor só, contra o céu
    cena = lp.Model("Cena", limit=10**9)
    for loja, x, y in (("Sorveteria", 17, 12), ("Brinquedos", 1, 12), ("Relojoaria", -17, 12), ("Padaria", 11.5, 0), ("Arcade", -11, 0)):
        _por_na_cena(lp, cena, modelos["Telhado" + loja], (x, y, 0), cor=(34, 38, 74))
    _foto(lp, cena, os.path.join(pasta, "silhuetas.png"), (0, 14.5, -72), (0, 14, 0), lente=46, tamanho=(1120, 630), amostras=12)


DESENHOS["lojinhas_fachadas"] = desenhos_lojinhas_fachadas  # junta ao registro de cima (a 76_lojinhas_fachadas)


def desenhos_lojinhas_itens(pasta):
    """Os 10 móveis e os 15 itens, um por foto. O vidro sai translúcido, como a âncora o deixa no jogo."""
    os.makedirs(pasta, exist_ok=True)
    lp, modelos = _modelos("LojinhasMoveis", "LojinhasItens")
    pinta = lp.make_material

    def pinta_vidro(name, color, material):
        mat = pinta(name, color, material)
        if material == "Glass":
            mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.1
        return mat

    lp.make_material = pinta_vidro
    try:
        for _, _, _, moveis, itens in LOJINHAS:
            for nome, _ in (*moveis, *itens):
                modelo = modelos[nome]
                cena = lp.Model("Cena", limit=10**9, sharp=modelo.sharp)
                _por_na_cena(lp, cena, modelo)
                pontos = [v.co for g in cena.groups.values() for v in g["bm"].verts]
                lados = [(min(p[i] for p in pontos), max(p[i] for p in pontos)) for i in range(3)]
                largo, alto = lados[0][1] - lados[0][0], lados[1][1] - lados[1][0]
                meio = (lados[1][0] + lados[1][1]) / 2
                fundo = lados[2][1] - lados[2][0]
                longe = max(3 * (alto + 0.3 * fundo), 1.75 * (largo + 0.3 * fundo)) + fundo / 2  # cabe no cartão de 16:9
                _foto(lp, cena, os.path.join(pasta, f"{nome}.png"), (0.32 * longe, meio + 0.3 * longe, -0.9 * longe), (0, meio, 0), lente=50,
                      tamanho=(640, 360), amostras=16, chao=(104, 122, 190))
    finally:
        lp.make_material = pinta


DESENHOS["lojinhas_itens"] = desenhos_lojinhas_itens  # junta ao registro de cima (a 77_lojinhas_itens)

FOLHAS.append(dict(
    nome="76_lojinhas_fachadas", titulo="Cinco lojinhas novas", desenhos="lojinhas_fachadas",
    subtitulo="Uma por bairro, cada uma com a sua cor, o seu letreiro e um marco gigante no telhado, que se reconhece de longe.",
    fotos=[*((loja, None, [], f"{placa}|{telhado}") for loja, placa, telhado, *_ in LOJINHAS),
           ("silhuetas", None, [], "Só pela silhueta|Os cinco telhados de uma cor só: dá para saber qual é qual")],
    nota="Sobre as fotos"
         "|São os modelos novos fotografados no Blender, em cima de um prédio de blocos do tamanho das lojas."
         "|O braço e a corda do robô e os ponteiros do relógio são peças soltas, prontas para se mexer no jogo."))
FOLHAS.append(dict(
    nome="77_lojinhas_itens", titulo="O que tem dentro das lojinhas", desenhos="lojinhas_itens", colunas=5,
    subtitulo="Uma linha por loja: dois móveis e três itens para levar (o Comum, o Raro e o Épico).",
    fotos=[(nome, None, [], f"{titulo}|{tipo}") for _, placa, _, moveis, itens in LOJINHAS
           for (nome, titulo), tipo in zip([*moveis, *itens], (f"Móvel · {placa}", f"Móvel · {placa}", *LOJINHAS_RARIDADES))],
    nota="Sobre as fotos"
         "|São os modelos novos fotografados no Blender."
         "|Cada foto tem o seu zoom: os itens têm uns 2,4 studs de altura; os móveis, de 3 a 9."))


# ---- 80_natal_praca e 81_natal_mapa: o evento de Natal ligado (export.py --natal: a cena do Config.Natal e a neve do NatalRules)
NATAL_PRACA = {
    "dia": ("cam:-28,8,46:3,14,-4:0", ["--clima"]),
    "noite": ("cam:-28,8,46:3,15,-4:0", ["--clima", "--clock=21.5"]),
    "noel": ("cam:3.4,4.7,16.5:-0.5,4.2,7:0", ["--clima"]),
    "alto": ("cam:62,40,46:0,7,-2:0", ["--clima"]),
}
NATAL_MAPA = {
    "bairro": ("cam:200,14,-60:150,5,-110:1", ["--clima"]),
    "bases": ("cam:-60,26,40:-130,4,-10:0", ["--clima"]),
    "praia": ("cam:360,16,20:400,3,90:2", ["--clima"]),
    "neon": ("cam:660,9,-14:720,10,14:4", ["--clima"]),
    "nobre": ("cam:850,18,30:905,3,75:5", ["--clima"]),
}


def _cena_natal(pasta):
    cena = os.path.join(WORK, "natal_m.json")
    os.makedirs(pasta, exist_ok=True)
    _run([sys.executable, os.path.join(HERE, "export.py"), PLACE, cena, "--natal"])
    return cena


DESENHOS["natal_praca"] = lambda pasta: _fotos_ranking(pasta, NATAL_PRACA, _cena_natal(pasta))


def _bichos_de_gorro(pasta):
    """Os quatro bichinhos lado a lado no Blender, com o GorroNatal no lugar em que a tela o põe (NatalScreenRules.Hats)."""
    lp, modelos = _modelos("Bichinhos")
    from mathutils import Matrix, Vector  # só existe depois do bpy, que o _modelos carrega

    regras = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "NatalScreenRules.luau")
    with open(regras, encoding="utf-8") as f:
        gorros = re.findall(r"^\t(\w+) = \{ Scale = ([\d.]+), At = \{ ([^}]*) \}, Tilt = ([\d.]+) \}", f.read(), re.M)
    assert {n for n, *_ in gorros} == {"Pombo", "Caranguejo", "Cachorro", "Gato"}
    cena = lp.Model("Cena", limit=10**9, sharp=modelos["Gato"].sharp)
    onde = {"Pombo": (3.0, 0.2), "Cachorro": (1.35, -0.2), "Gato": (-0.45, 0.1), "Caranguejo": (-2.35, -0.3)}
    for nome, escala, at, tilt in gorros:
        x, z = onde[nome]
        _por_na_cena(lp, cena, modelos[nome], (x, 0, z), giro=14)
        gorro = _modelos("Natal")[1]["GorroNatal"]
        base = (Matrix.Translation(Vector([float(v) for v in at.split(",")])) @ Matrix.Rotation(math.radians(float(tilt)), 4, "X")
                @ Matrix.Scale(float(escala), 4))
        for grupo in gorro.groups.values():
            grupo["bm"].transform(base)
        _por_na_cena(lp, cena, gorro, (x, 0, z), giro=14)
    _foto(lp, cena, os.path.join(pasta, "bichos.png"), (-0.1, 2.6, -10.6), (-0.1, 1.05, 0), lente=50, tamanho=(1280, 720), amostras=24, chao=(150, 178, 214))


def desenhos_natal_mapa(pasta):
    _fotos_ranking(pasta, NATAL_MAPA, _cena_natal(pasta))
    _bichos_de_gorro(pasta)


DESENHOS["natal_mapa"] = desenhos_natal_mapa
NATAL_NOTA = ("|As fotos são do programa de prévia do mapa, não do jogo rodando: a luz e as sombras do jogo de verdade são um pouco "
              "diferentes.")

FOLHAS.append(dict(
    nome="80_natal_praca", titulo="Natal na praça", desenhos="natal_praca", colunas=2,
    subtitulo="Uma árvore gigante no lugar do chafariz, varais de luz até os postes e o Ladrão Noel com um presente por dia.",
    fotos=[
        ("dia", None, [], "De dia|A árvore fica logo em frente de onde todo mundo nasce"),
        ("noite", None, [], "De noite|A árvore acende, e as luzes dos varais piscam uma cor de cada vez"),
        ("noel", None, [], "O Ladrão Noel|Segure E (no celular, o botão) para abrir o presente do dia"),
        ("alto", None, [], "De cima|Bengalas na entrada de cada base e bonecos de neve na saída da avenida"),
    ],
    nota="Como funciona"
         "|O evento liga e desliga sozinho pela data: de 23 de dezembro a 6 de janeiro. A partir do dia 7, cada servidor que abre volta com o chafariz."
         "|É um presente por dia, e o dia vira à meia-noite de Brasília. Quem falta um dia não perde a conta." + NATAL_NOTA))
FOLHAS.append(dict(
    nome="81_natal_mapa", titulo="Natal no mapa", desenhos="natal_mapa",
    subtitulo="Neve caindo em todos os bairros, pousada nas copas e nos telhados, e gorro nos bichinhos.",
    fotos=[
        ("bairro", None, [], "O Bairro|O gramado, os telhados e as copas com neve"),
        ("bases", None, [], "As bases|Neve em volta da casa de cada jogador"),
        ("praia", None, [], "A Praia|A areia continua, com neve caindo em cima"),
        ("neon", None, [], "Cidade Neon|A neve pega a cor dos letreiros"),
        ("nobre", None, [], "Bairro Nobre|As mansões e os jardins cobertos"),
        ("bichos", None, [], "Os bichinhos|Pombo, caranguejo, cachorro e gato de gorro"),
    ],
    nota="Bom saber"
         "|O Vulcão fica sem neve: lá continuam caindo as cinzas."
         "|Com os gráficos baixos cai metade da neve e os bichinhos ficam sem gorro, para o celular não pesar." + NATAL_NOTA))


NATAL_MODELOS = (
    ("LadraoNoel", "Ladrão Noel", "Dá um presente por dia na praça", (-0.18, 0.12, -1), 1.0),
    ("LadraoNoelCostas", "O saco dele", "Cheio de presentes que ele \"achou\"", (0.75, 0.35, 0.8), 1.0),
    ("ArvorePe", "O pé da árvore", "Presentes de vários tamanhos na neve", (-0.35, 0.05, -1), None),
    ("ArvoreNatal", "Árvore gigante", "38 studs, umas sete vezes a altura de um jogador", (0.3, 0.1, -1), 1.0),
    ("BonecoNeve", "Boneco de neve ladrão", "Touca, máscara e saco de dinheiro", (0.3, 0.12, -1), 1.0),
    ("BengalaDoce", "Bengala doce", "Um par na entrada de cada base", (0.35, 0.12, -1), 1.0),
)


def desenhos_natal_modelos(pasta):
    """Os modelos do Natal no Blender; "ArvorePe" é a árvore vista de perto, embaixo."""
    os.makedirs(pasta, exist_ok=True)
    lp, modelos = _modelos("Natal")
    for nome, _, _, (dx, dy, dz), zoom in NATAL_MODELOS:
        modelo = modelos[{"ArvorePe": "ArvoreNatal", "LadraoNoelCostas": "LadraoNoel"}.get(nome, nome)]
        cena = lp.Model("Cena", limit=10**9, sharp=modelo.sharp)
        _por_na_cena(lp, cena, modelo)
        pontos = [v.co for g in cena.groups.values() for v in g["bm"].verts]
        lados = [(min(p[i] for p in pontos), max(p[i] for p in pontos)) for i in range(3)]
        largo, alto = max(lados[0][1] - lados[0][0], lados[2][1] - lados[2][0]), lados[1][1] - lados[1][0]
        meio, longe = (lados[1][0] + lados[1][1]) / 2, 2.75 * max(alto, largo / 1.6)
        if zoom is None:
            meio, longe = 5.2, 36
        _foto(lp, cena, os.path.join(pasta, f"{nome}.png"), (dx * longe, meio + dy * longe, dz * longe), (0, meio, 0), lente=50, tamanho=(960, 540),
              amostras=24, chao=(104, 122, 190))


DESENHOS["natal_modelos"] = desenhos_natal_modelos
FOLHAS.append(dict(
    nome="82_natal_modelos", titulo="As peças do Natal", desenhos="natal_modelos",
    subtitulo="Modelos novos, feitos no Blender com a cara do jogo: um Natal de ladrão.",
    fotos=[(nome, None, [], f"{titulo}|{frase}") for nome, titulo, frase, *_ in NATAL_MODELOS],
    nota="Sobre as fotos"
         "|São os modelos novos fotografados no Blender."
         "|No jogo as luzes da árvore e dos varais acendem uma cor de cada vez, e o gorro dos bichinhos é um modelo à parte."))

# ---- 83_natal_presente: as telas do presente, tiradas do código das telas rodando num servidor do Roblox (tools/smoke/screens_check.py --dump)
NATAL_TELAS = ("aviso", "caixa", "cartao", "cartao5")


def desenhos_natal_presente(pasta):
    os.makedirs(pasta, exist_ok=True)
    for nome in NATAL_TELAS:
        with Image.open(os.path.join(ART, "ui", f"20_natal_{nome}.jpg")) as img:
            img.save(os.path.join(pasta, f"{nome}.png"))


DESENHOS["natal_presente"] = desenhos_natal_presente
FOLHAS.append(dict(
    nome="83_natal_presente", titulo="O presente do dia", desenhos="natal_presente", colunas=2,
    subtitulo="Um motivo para voltar todo dia: o que vem hoje, e o que vem amanhã.",
    fotos=[
        ("aviso", None, [], "O aviso|Aparece uma vez para quem ainda não pegou o de hoje"),
        ("caixa", None, [], "A caixa|Treme cada vez mais forte até abrir"),
        ("cartao", None, [], "O que veio|E, embaixo, o que vem amanhã"),
        ("cartao5", None, [], "O quinto presente|Vale três vezes mais dinheiro e traz um decodificador raro"),
    ],
    nota="Bom saber"
         "|O dinheiro é igual a 3 minutos da farm de cada jogador: quem está começando e quem já é rico ganham na mesma medida."
         "|O servidor é quem conta o dia e paga. Pedir duas vezes não paga duas vezes."
         "|As telas são desenhadas a partir do código do jogo; os valores são de exemplo."))


def main(argv):
    sem_fotos = "--sem-fotos" in argv
    nomes = [a for a in argv if a != "--sem-fotos"]
    desconhecidas = set(nomes) - {f["nome"] for f in FOLHAS}
    if desconhecidas:
        sys.exit(f"folhas desconhecidas: {sorted(desconhecidas)}; as folhas: {[f['nome'] for f in FOLHAS]}")
    folhas = [f for f in FOLHAS if not nomes or f["nome"] in nomes]
    os.makedirs(WORK, exist_ok=True)
    if not sem_fotos:
        scene = os.path.join(WORK, "m.json")
        _run([sys.executable, os.path.join(HERE, "export.py"), PLACE, scene])
        for folha in folhas:
            tirar_fotos(folha, scene)
    for folha in folhas:
        montar(folha)
    prontas = [os.path.join(ART, f["nome"] + ".jpg") for f in FOLHAS if os.path.exists(os.path.join(ART, f["nome"] + ".jpg"))]
    sheet.album(ALBUM, prontas, title="Avenida do Assalto", subtitle="Fase 3: o mapa em 3D e o roubo com cara de filme, nas fotos da prévia")


if __name__ == "__main__":
    main(sys.argv[1:])
