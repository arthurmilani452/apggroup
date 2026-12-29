#!/usr/bin/env python3
"""
Lê o .rbxlx gerado e escreve um JSON com o que aparece na tela, para a prévia em three.js (render.mjs).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json [--sem-bases] [--natal] [--praca=<Id>] [--vizinhos=2,3,5]

--vizinhos: os terrenos que saem como a casa de quem está fora do jogo (Game/Neighbors), com a placa do portão, pelo plots.luau.
--niveis: o nível da base de cada terreno, do 1 ao 7 (Shared/LevelBook).
--praca: a praça com um tema da Praça do mês (Config.PlazaMonth.Themes, ex.: Carnaval2027), pelo praca_mes.luau.
--natal: o mapa com o evento de Natal ligado (a data não importa), pelo Config.Natal e pelo NatalRules embutidos (natal.luau).

O JSON tem:
  parts    [forma, x, y, z, R00..R22, sx, sy, sz, cor 0xRRGGBB, material, transparência, sombra 0/1]
           forma: 0 bola, 1 bloco, 2 cilindro, 3 cunha (WedgePart), 4 canto (CornerWedgePart), 6 bola esticada (a SpecialMesh Sphere: o
           porco da praça em peças); a 5 é das cenas (main.js)
  lights   PointLight/SpotLight/SurfaceLight ligadas: [x, y, z, cor, alcance, brilho]; as luzes dos postes (atributo
           NightLight, que começam apagadas, Task 22) entram também, com um 7º número 1: a prévia só as acende com --clock
           noturno
  glows    os índices em parts das peças com NightGlow (as janelas em blocos que acendem à noite, Task 22); nas trocas,
           "glow" é o rótulo das peças do modelo que acendem (NightGlow da âncora, "Janela")
  texts    SurfaceGui + TextLabel: centro, eixos e tamanho do pedaço da face que o TextLabel pega (o Position e o Size
           dele: a placa de rua da Task 32 tem o nome do jogo em cima e o da rua embaixo; sem eles, a face inteira), texto e cor.
           A SurfaceGui desligada (Enabled false) fica de fora, como no Roblox
  closed   a placa FECHADA de cada loja (Workspace/Shops/<Id>/FechadoSign, parte D Task 1), que no lugar fica apagada e só o
           servidor (ShopStock) acende quando a loja fica sem estoque: {<Id>: {parts, texts, lights}} já acesa (a peça
           visível, o texto e a luz vermelha). Fica fora da foto; o render.mjs --fechada=<Id>,... posa a loja FECHADA
  pictures SurfaceGui + ImageLabel (os telões da Cidade Neon, Task 21; as artes dos tapumes das obras, Task 33): centro, eixos e
           tamanho da face e a imagem (o nome dela no Shared/AssetIds embutido no lugar; a prévia usa avenida/art/neon/telas/<image>.png
           ou avenida/art/obras/<image>.png). Sem nome: fica de fora.
  lighting Lighting e Atmosphere/ColorCorrection/Bloom do lugar
  zones    a luz de cada zona (Config.Zones[i].Light, lida do ModuleScript Config embutido)
  marks    pontos para as câmeras: terrenos (âncoras), lojas (caixa), zonas, barreira
  terrain  o chão de terreno visto de cima (o TerrainPlan e o Config EMBUTIDOS no lugar, rodados no Lune por
           terrain.luau): colunas de 4 studs com topo, material e água, mais as cores dos materiais e da água.
           Lugar sem TerrainPlan (versões antigas): sem terreno.
  swaps    as âncoras de troca por modelo (Model com o atributo Model3D): [{name, model, pos, yaw, scale, colors, alphas}]
           e, na âncora inclinada (o varal, Task 21), tilt (graus em volta do Z do modelo, depois do yaw);
           "colors" é o Color_<Rótulo> da âncora ({Rótulo: "RRGGBB"}), "alphas" o Alpha_<Rótulo> ({Rótulo: transparência}); "model" é o
           caminho do Model e as peças dentro dele levam o mesmo caminho no fim da linha (índice 20), para a
           prévia esconder a versão em blocos quando o FBX carrega. As folhas da porta da frente das lojas (Task 19:
           Shops/<Id>/FrontDoor/Leaf<n>, âncora na dobradiça) levam também "door": {shop, turn}, o giro em graus
           (Config.ShopDoors.Angle, do Config embutido) que, somado ao yaw, abre a folha para dentro da loja (o
           render.mjs abre a porta de cada loja pedida com --portas).
  checker  o chão em xadrez (Workspace.Map.Checker): [{key, x, z, top, depth, tile}]; a prévia repete avenida/art/checker/
           xadrez_<key>.png em cada retângulo (a Texture do Roblox vira a imagem local, sem enviar nada).
  textures as Textures da face de cima das outras peças (o ladrilho da calçada, Task 20): [{image, c, u, v, w, h, tile,
           color}]; image é o nome da imagem no Shared/AssetIds embutido no lugar (a prévia usa avenida/art/checker/
           <image>.png), c o centro da face, u e v os eixos dela, w e h o tamanho, tile o StudsPerTileU/V e color a tinta
           (Texture.Color3). Imagem sem nome no AssetIds fica de fora. A Texture sai qualquer que seja a transparência da
           peça; numa peça transparente leva também part, a Transparency dela (a espuma do mar, Task 31: a peça branca meio
           transparente é a faixa e a Texture põe a renda), e a prévia desenha a imagem com o alfa dela, depois da água.
  bases    as 7 bases montadas pelo PlotBuilder EMBUTIDO no lugar (rodado no Lune por plots.luau, cada terreno num
           nível): as peças e luzes entram em parts e lights; aqui fica o resumo (níveis e peças por terreno).
           --sem-bases deixa os terrenos vazios.
  life     a Vida no mapa (Task 24), que no jogo a tela de cada jogador cria (StarterPlayerScripts/WorldLife): jets, os
           Attachments Jato do chafariz ({p: a boca no mundo, dir: [x, z] para onde a água vai no chão, style, reach, rise,
           drop}); gulls, as peças Gaivotas ({pos, n}); fountain e gull, os números do Config.WorldLife.Fountain e .Gulls
           embutido no lugar. A prévia desenha as gotas como pontos, o fio d'água como um tubo e as gaivotas paradas no ar.
           Task 31: leaps, as peças dos saltos do mar ({model: Peixe ou Golfinho, pos, spots: os Attachments Salto no mundo})
           e sea, os números do Config.WorldLife.Fish e .Dolphin embutido (Length, Height, Depth, Time, School, Spread,
           Stagger, Splash, Colors). A prévia põe um cardume e um golfinho parados no meio do salto (posados para a foto).
           Task 32: traffic, os números do Config.WorldLife.Traffic embutido (Phase, Yellow, Dim); a troca do semáforo leva
           "traffic" (a fase da âncora, o atributo Traffic) e a prévia acende só a lâmpada da vez no instante da foto
           (render.mjs --semaforo=<s>; sem a opção, 0 s: a fase 0 no verde, a 1 no vermelho).
  weather     o clima de cada zona (Task 30), que no jogo só a tela de cada jogador mostra (StarterPlayerScripts/Weather): o Config e o
           WeatherRules EMBUTIDOS no lugar, rodados no Lune (weather.luau): a caixa em volta da câmera e, por zona, o efeito (tipo,
           taxa, cor, tamanho, vida, velocidade, vento, altura). O render.mjs --clima desenha como pontos. Lugar sem WeatherRules: null.
  pedestrians os pedestres das calçadas (Task 34), que no jogo só a tela de cada jogador mostra (StarterPlayerScripts/
           Pedestrians): o WalkPlan e o Config EMBUTIDOS no lugar, rodados no Lune (pedestrians.luau) nas peças Lane do
           Map.Walkways: lanes ([ax, ay, az, bx, by, bz, zona]) e zones ({zona: [{x, y, z, yaw, outfit, shirt, pants, skin, hair}]},
           onde cada pedestre de quem está naquela zona começa e as cores da roupa). O render.mjs --pedestres=<zona> desenha.
           Lugar sem WalkPlan: sem pedestres.
  critters os bichinhos (Task 35), que no jogo só a tela de cada jogador mostra (StarterPlayerScripts/Critters): o CritterRules, o
           WalkPlan e o Config EMBUTIDOS no lugar, rodados no Lune (critters.luau) nas peças da pasta Map.Critters e nas pistas do
           Map.Walkways, numa foto parada: hinge (a dobradiça da asa do pombo), bodies ([{kind, x, y, z, yaw, pitch, wing}]: os
           pombos bicando, o 1º bando subindo porque um jogador chegou perto, e os caranguejos), players (onde está esse jogador) e
           pets ({zona: [{kind, walker, x, y, z, yaw}]}: o cachorro ou o gato de cada pedestre que tem um, walker é o índice dele em
           pedestrians.zones). O render.mjs --bichos=<zona> desenha. Lugar sem CritterRules: null.
  alarms   o alarme com cara de filme de cada loja (parte D, Task 9), que no jogo só a tela de cada jogador mostra (o Siren do
           StarterPlayerScripts/FX): shops ({ShopId: {lights: os índices em lights das luzes acesas dentro da loja, alarm: a peça
           Alarm {pos, size, light: a luz dela, apagada no lugar e acesa pelo servidor no alarme, no formato de lights}}}) e
           siren, os números do Config.FX.Siren embutido no lugar (Color, Tint, Shaft, ShaftWidth, Angle, Range, Brightness).
           O render.mjs --alarme=<Id> posa o alarme tocando nessa loja.
  sirens   os giroflex da viatura da polícia (parte C, Task 3), que no jogo só a tela de cada jogador pisca (WorldLife, atributo
           Siren): [{pos, size, color, which}], which = o atributo Color (1 vermelho, 2 azul). O render.mjs --sirene=<1|2> posa um
           deles aceso (halo e luz) e o outro apagado.
  posts    os postos policiais (parte C, Task 4), peças fantasmas no chão da calçada: {zona: {pos, size}}. O render.mjs --policia=<zona>[:c]
           posa os policiais neles (na patrulha ou na perseguição) e o contorno vermelho que a tela do jogo põe em quem persegue.
  robbery  o segurar E com cara de filme (parte D, Task 8), que no jogo só a tela de cada jogador mostra (StarterPlayerScripts/
           RobberyFX): shops ({ShopId: {register: {pos, size, hide: os índices em parts do Register e da RegisterScreen, que o
           Shops.dressRegister esconde quando põe o modelo Caixa}, loot: [{slot, rarity, pos}] (os LootSpot: o tampo do pedestal)}})
           e config, os números do Config embutido (RobberyFX, FX.Holding, FX.Notas, a cor das notas do FX.CashRain, o dourado do
           FX.Highlights e o Loot.Glow). O render.mjs --caixa=<Id> e --anel=<Id>:<lugar> posam o roubo.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))

SHOP_FOLDERS = ("Shops", "SmallShops")  # as pastas das lojas de roubar: as grandes e as lojinhas
SHOP_ROOTS = (*SHOP_FOLDERS, "BigHeists")  # e as dos golpes grandes (o Banco e o Museu)
PART_CLASSES = {"Part": None, "SpawnLocation": None, "Seat": None, "WedgePart": 3, "CornerWedgePart": 4, "TrussPart": None}
MATERIAL_NAMES = {
    256: "Plastic", 272: "SmoothPlastic", 288: "Neon", 512: "Wood", 528: "WoodPlanks", 784: "Marble", 800: "Slate",
    816: "Concrete", 832: "Granite", 848: "Brick", 864: "Pebble", 880: "Cobblestone", 896: "Rock", 912: "Sandstone",
    1040: "CorrodedMetal", 1056: "DiamondPlate", 1072: "Foil", 1088: "Metal", 1280: "Grass", 1284: "LeafyGrass",
    1296: "Sand", 1312: "Fabric", 1328: "Snow", 1344: "Mud", 1360: "Ground", 1376: "Asphalt", 1392: "Salt",
    1536: "Ice", 1552: "Glacier", 1568: "Glass", 1584: "ForceField",
}
# Enum.NormalId: Right, Top, Back, Left, Bottom, Front
HAND = (32, 38)  # Enum.Font LuckiestGuy (a gordinha) e PermanentMarker (o pincel): as letras das entradas, das ruas e dos outdoors (main.js FACES)
FACES = {0: (1, 0, 0), 1: (0, 1, 0), 2: (0, 0, 1), 3: (-1, 0, 0), 4: (0, -1, 0), 5: (0, 0, -1)}


def props_of(item):
    return {el.get("name"): el for el in item.find("Properties")}


def name_of(item):
    return item.find("Properties/string[@name='Name']").text


def num(el, default=0.0):
    return default if el is None else float(el.text)


def color3(el):
    """Color3 (0-1) ou Color3uint8 como inteiro 0xRRGGBB."""
    if el is None:
        return 0xFFFFFF
    if el.tag == "Color3uint8":
        return int(el.text) & 0xFFFFFF
    r, g, b = (max(0, min(255, round(float(el.find(c).text) * 255))) for c in "RGB")
    return (r << 16) | (g << 8) | b


def cframe(el):
    p = [float(el.find(c).text) for c in "XYZ"]
    r = [float(el.find(f"R{k // 3}{k % 3}").text) for k in range(9)]
    return p, r


def vec3(el):
    return [float(el.find(c).text) for c in "XYZ"]


def attributes(props):
    """Só os atributos de texto/número/bool que a prévia usa (como no test_builder)."""
    import base64
    import struct
    el = props.get("AttributesSerialize")
    if el is None or not el.text:
        return {}
    data = base64.b64decode(el.text)
    n = struct.unpack_from("<I", data, 0)[0]
    pos, out = 4, {}
    for _ in range(n):
        kl = struct.unpack_from("<I", data, pos)[0]
        key = data[pos + 4:pos + 4 + kl].decode()
        pos += 4 + kl
        kind = data[pos]
        pos += 1
        if kind == 0x03:
            out[key] = bool(data[pos])
            pos += 1
        elif kind == 0x06:
            out[key] = struct.unpack_from("<d", data, pos)[0]
            pos += 8
        elif kind == 0x0F:  # Color3 (float32 r, g, b de 0 a 1): vira 0xRRGGBB
            r, g, b = (max(0, min(255, round(c * 255))) for c in struct.unpack_from("<fff", data, pos))
            out[key] = (r << 16) | (g << 8) | b
            pos += 12
        elif kind == 0x11:  # Vector3 (float32 x, y, z): o ponto e o eixo das peças que se mexem (Pivot_, Axis_)
            out[key] = list(struct.unpack_from("<fff", data, pos))
            pos += 12
        else:
            vl = struct.unpack_from("<I", data, pos)[0]
            out[key] = data[pos + 4:pos + 4 + vl].decode()
            pos += 4 + vl
    return out


def local_to_world(p, r, v):
    return [p[i] + r[i * 3] * v[0] + r[i * 3 + 1] * v[1] + r[i * 3 + 2] * v[2] for i in range(3)]


def rot(r, v):
    return [r[i * 3] * v[0] + r[i * 3 + 1] * v[1] + r[i * 3 + 2] * v[2] for i in range(3)]


class Frame(tuple):
    """O frame de uma peça, (p, r, size), e a Transparency dela (alpha): a Texture de uma peça transparente é desenhada junto
    com as coisas translúcidas (Task 31)."""
    alpha = 0.0


HAND_FONTS = (37, 38)  # Enum.Font PatrickHand e PermanentMarker: a letra escrita à mão das plaquinhas da rua


class Exporter:
    def __init__(self):
        self.parts, self.lights, self.texts = [], [], []
        self.glows = []
        self.swaps = []
        self.loose = {}  # {índice em parts: o caminho da loja} das peças em blocos de uma loja que ficam fora das âncoras
        self.checker = []
        self.textures, self.images = [], {}  # images: {url: nome} do Shared/AssetIds embutido no lugar
        self.pictures, self.pools = [], []
        self.model = None  # caminho do Model de âncora em que o walk está
        self.swap = None  # a troca dessa âncora (o caminho se repete: há várias placas com o mesmo nome na mesma pasta)
        models = os.environ.get("AVENIDA_MODELS_DIR") or os.path.join(HERE, "..", "..", "art", "blender", "out")
        with open(os.path.join(models, "models.json"), encoding="utf-8") as f:
            self.drawn = {row["name"] for row in json.load(f)}  # os modelos que já existem: sem o dela, a âncora continua em blocos
        self.tags = 0  # quantas trocas já têm letreiro ou figura: o número (tag) que liga um ao outro
        self.door_angle = None  # Config.ShopDoors.Angle (graus), do Config embutido: as folhas da porta das lojas
        self.marks = dict(plots=[], shops={}, zones=[], spawn=None, barrier=None, arch=None)
        self.closed = {}  # parte D, Task 1: a placa FECHADA de cada loja, acesa (só com render.mjs --fechada)
        self.life = dict(jets=[], gulls=[], leaps=[])  # Task 24: os jatos do chafariz e as gaivotas; Task 31: os saltos do mar
        self.alarms = {}  # parte D, Task 9: {ShopId: {lights: [índices em lights], alarm: {pos, size, light}}}
        self.posts = {}  # parte C, Task 4: os postos policiais {zona: {pos, size}} (render.mjs --policia posa os policiais neles)
        self.sirens = []  # parte C, Task 3: os giroflex da viatura: [{pos, size, color, which}] (render.mjs --sirene=<1|2> acende um)
        self.roofs = {}  # o telhado em bloco de cada loja: {número da peça: ShopId} (a neve do --natal)
        self.robbery = {}  # parte D, Task 8: {ShopId: {register: {pos, size, hide}, loot: [{slot, rarity, pos}]}}

    def part(self, item, props, path):
        """Guarda a peça visível e devolve o frame dela (p, r, size). A peça invisível (Transparency 1) não é desenhada, mas
        o frame vale para o que ela leva: a SurfaceGui e a luz (no Roblox a PointLight de uma peça invisível acende: a luz
        da vitrine dos itens, Task 18b)."""
        cls = item.get("class")
        transparency = num(props.get("Transparency"))
        p, r = cframe(props["CFrame"])
        size = vec3(props["size"])
        shape = PART_CLASSES[cls]
        if shape is None:
            shape = int(props["shape"].text) if "shape" in props else 1
        if any(c.get("class") == "SpecialMesh" and props_of(c)["MeshType"].text == "3" for c in item.findall("Item")):
            shape = 6
        mat = int(props["Material"].text) if "Material" in props else 256
        cast = props.get("CastShadow")
        cast = 0 if (cast is not None and cast.text == "false") else 1
        if transparency < 0.999:
            if path[-1] == "Roof" and path[1] in ("Shops", "SmallShops"):
                self.roofs[len(self.parts)] = path[2]
            if not self.model and len(path) > 3 and path[1] in SHOP_ROOTS:  # some junto com a fachada (--grafico)
                self.loose[len(self.parts)] = "/".join(path[:3])
            if attributes(props).get("NightGlow") is True:
                self.glows.append(len(self.parts))
            self.parts.append([shape, *[round(v, 3) for v in p], *[round(v, 5) for v in r], *[round(v, 3) for v in size],
                               color3(props.get("Color3uint8")), MATERIAL_NAMES.get(mat, "Plastic"), round(transparency, 3), cast,
                               *([self.model] if self.model else [])])
        frame = Frame((p, r, size))
        frame.alpha = transparency
        return frame

    def gui(self, gui, part_frame, pool=False, shine=False):
        props = props_of(gui)
        face = int(props["Face"].text) if "Face" in props else 5
        p, r, size = part_frame
        n = FACES[face]
        # eixos da face (u = direita do texto, v = para cima do texto) no referencial da peça
        if face in (5, 2):
            u = (-1, 0, 0) if face == 5 else (1, 0, 0)
            v = (0, 1, 0)
            w, h, d = size[0], size[1], size[2]
        elif face in (0, 3):
            u = (0, 0, -1) if face == 0 else (0, 0, 1)
            v = (0, 1, 0)
            w, h, d = size[2], size[1], size[0]
        elif face == 1:  # a de cima: o X da tela corre pelo Z da peça (medido num servidor do Roblox: AbsoluteSize, tools/smoke/rua_check.py)
            u, v = (0, 0, 1), (1, 0, 0)
            w, h, d = size[2], size[0], size[1]
        else:
            u, v = (1, 0, 0), (0, 0, 1)
            w, h, d = size[0], size[2], size[1]
        center = local_to_world(p, r, [n[i] * (d / 2 + 0.03) for i in range(3)])
        for lab in gui.iter("Item"):
            if lab.get("class") == "ImageLabel":
                image = props_of(lab).get("Image")
                url = image.find("url").text if image is not None and image.find("url") is not None else None
                always = self.images.get(url) == "poca_luz" and not pool  # a poça dos faróis do Posto: sem NightPool, acesa de dia também
                if url in self.images and (pool or always):  # a poça de luz do poste (NightPool): só nas fotos de noite, por cima do asfalto
                    look = props_of(lab)
                    pps = num(props.get("PixelsPerStud"), 50.0)
                    (px, py), (sx, sy) = udim2(look.get("Position"), (0, 0, 0, 0), w, h, pps), udim2(look.get("Size"), (1, 0, 1, 0), w, h, pps)
                    ru, rv = rot(r, u), rot(r, v)
                    at = [center[i] + (px + sx / 2 - w / 2) * ru[i] + (h / 2 - (py + sy / 2)) * rv[i] for i in range(3)]
                    self.pools.append(dict(c=[round(x, 3) for x in at], u=[round(x, 5) for x in ru], v=[round(x, 5) for x in rv],
                                           w=round(sx, 3), h=round(sy, 3), image=self.images[url], color=color3(look.get("ImageColor3")),
                                           alpha=round(1 - num(look.get("ImageTransparency"), 0), 3)))
                    if shine:  # os reflexos e as poças da Cidade Neon (builder/neon_chao.py): de dia também, uma por cima da outra (ZOffset)
                        self.pools[-1].update(always=1, turn=num(look.get("Rotation"), 0), order=num(props.get("ZOffset"), 0))
                    elif always:  # a dos faróis do Posto (builder/shops.py): de dia também
                        self.pools[-1]["always"] = 1
                elif url in self.images:
                    self.pictures.append(dict(c=[round(x, 3) for x in center], u=[round(x, 5) for x in rot(r, u)],
                                              v=[round(x, 5) for x in rot(r, v)], w=round(w, 3), h=round(h, 3), image=self.images[url]))
                continue
            if lab.get("class") != "TextLabel":
                continue
            lp = props_of(lab)
            text = lp["Text"].text if "Text" in lp and lp["Text"].text else ""
            # o pedaço da face do TextLabel (Position e Size: a escala da face mais os pixels, PixelsPerStud por stud), com o
            # v de cima para baixo como na tela
            pps = num(props.get("PixelsPerStud"), 50.0)
            (px, py), (sx, sy) = udim2(lp.get("Position"), (0, 0, 0, 0), w, h, pps), udim2(lp.get("Size"), (1, 0, 1, 0), w, h, pps)
            du, dv = px + sx / 2 - w / 2, h / 2 - (py + sy / 2)
            ru, rv = rot(r, u), rot(r, v)
            c = [center[i] + du * ru[i] + dv * rv[i] for i in range(3)]
            self.texts.append(dict(c=[round(x, 3) for x in c], u=[round(x, 5) for x in ru], v=[round(x, 5) for x in rv],
                                   w=round(sx, 3), h=round(sy, 3), text=text, color=color3(lp.get("TextColor3")),
                                   key=attributes(lp).get("TextKey"), **({"hand": True} if num(lp.get("Font"), 0) in HAND_FONTS else {})))
            if "Font" in lp and int(lp["Font"].text) in HAND:
                self.texts[-1]["font"] = int(lp["Font"].text)
            if num(lp.get("BackgroundTransparency"), 0) < 1 and "BackgroundColor3" in lp:  # a etiqueta com fundo (o nome da zona no tapume)
                self.texts[-1]["bg"] = color3(lp["BackgroundColor3"])
            border = next((i for i in lab.findall("Item") if i.get("class") == "UIStroke"), None)
            if border is not None:
                self.texts[-1]["textStroke"] = color3(props_of(border).get("Color"))

    def closed_sign(self, item, props, here):
        """A placa FECHADA de uma loja (Workspace/Shops/<Id>/FechadoSign): vai para closed[<Id>] como o servidor a acende (a
        peça visível, a SurfaceGui e a luz ligadas), fora das listas da foto."""
        saved = self.parts, self.texts, self.lights, self.loose
        self.parts, self.texts, self.lights, self.loose = [], [], [], {}
        try:
            frame = self.part(item, {k: v for k, v in props.items() if k != "Transparency"}, here)
            for child in item.findall("Item"):
                cls = child.get("class")
                if cls == "SurfaceGui":
                    self.gui(child, frame)
                elif cls in ("PointLight", "SpotLight", "SurfaceLight"):
                    cp = props_of(child)
                    self.lights.append([*[round(v, 3) for v in frame[0]], color3(cp.get("Color")), num(cp.get("Range"), 8),
                                        num(cp.get("Brightness"), 1)])
            self.closed[here[-2]] = dict(parts=self.parts, texts=self.texts, lights=self.lights)
        finally:
            self.parts, self.texts, self.lights, self.loose = saved

    def swap_model(self, item, here):
        """Âncora de troca: anota name/pos/yaw/scale a partir da peça Anchor e anda nos filhos com self.model marcado."""
        attrs = attributes(props_of(item))
        ghost = next((c for c in item.findall("Item") if c.get("class") in PART_CLASSES and name_of(c) == "Anchor"), None)
        outer, self.model = self.model, "/".join(here)  # uma âncora pode ficar dentro de outra (o vendedor do Ferro-Velho): cada uma troca por si
        around, self.swap = self.swap, None
        if ghost is not None:
            p, r = cframe(props_of(ghost)["CFrame"])
            self.swaps.append(dict(name=attrs["Model3D"], model=self.model, pos=[round(v, 3) for v in p],
                                   yaw=round(math.degrees(math.atan2(r[2], r[8])), 3), scale=attrs.get("Model3DScale", 1),
                                   colors={k[6:]: f"{v:06X}" for k, v in attrs.items() if k.startswith("Color_") and isinstance(v, int)},
                                   alphas={k[6:]: v for k, v in attrs.items() if k.startswith("Alpha_") and isinstance(v, float)}))
            self.swap = self.swaps[-1]
            if attrs.get("NeonDim") is not None:  # o tanto da cor que fica nas peças de Neon dele (a Cidade Neon com menos brilho)
                self.swaps[-1]["dim"] = attrs["NeonDim"]
            door = self.door_leaf(here, p, r)
            if door:
                self.swaps[-1]["door"] = door
            if isinstance(attrs.get("NightGlow"), str):
                self.swaps[-1]["glow"] = attrs["NightGlow"]
                if attrs.get("NightTone") is not None:
                    self.swaps[-1]["tone"] = attrs["NightTone"]
                if attrs.get("NightSign") is True:
                    self.swaps[-1]["sign"] = True
            if isinstance(attrs.get("Covers"), str):  # o nome em inglês por cima do que o prédio já trazia (builder/nomes_ingles.py)
                self.swaps[-1]["covers"] = attrs["Covers"]
            if any(k.startswith("Pivot_") for k in attrs) and attrs.get("CullMoves") is not True:  # tem peça que se mexe: nunca some de longe
                self.swaps[-1]["stays"] = True
            if isinstance(attrs.get("CullAt"), (int, float)):  # de dentro de uma loja ou de um vagão: até onde aparece
                self.swaps[-1]["near"] = attrs["CullAt"]
            if isinstance(attrs.get("CullSize"), (int, float)):  # conta como se fosse deste tamanho (as torres da tirolesa)
                self.swaps[-1]["big"] = attrs["CullSize"]
            if isinstance(attrs.get("Traffic"), (int, float)):  # o semáforo (Task 32): a fase
                self.swaps[-1]["traffic"] = int(attrs["Traffic"])
            if abs(r[3]) > 1e-6:  # inclinada em volta do Z do modelo (CFrame.Angles(0, yaw, tilt): R10 = sen(tilt))
                self.swaps[-1]["tilt"] = round(math.degrees(math.asin(max(-1.0, min(1.0, r[3])))), 3)
        try:
            for child in item.findall("Item"):
                self.walk(child, here)
        finally:
            self.model, self.swap = outer, around

    def door_leaf(self, here, p, r):
        """Folha da porta da frente de uma loja (Workspace/Shops/<Id>/FrontDoor/Leaf<n>, Task 19): {shop, turn}, com turn o
        giro em graus que leva a ponta da folha (o +X do modelo, da dobradiça para o meio do vão) para dentro da loja (para
        longe da pista, o lado do caixa da loja, já visto: o caixa vem antes da porta no lugar). Sem isso, None."""
        if len(here) < 4 or here[-2] != "FrontDoor" or here[-4] != "Shops" or self.door_angle is None:
            return None
        reg = self.marks["shops"].get(here[-3])
        if reg is None:
            return None
        inward = 1 if reg[2] > p[2] else -1  # +Z ou -Z no mundo
        # o +X do modelo é (r00, r10, r20); girar a no Y leva (x, z) para (x cos a + z sin a, -x sin a + z cos a): a ponta
        # anda (vz, -vx) por a
        vx, vz = r[0], r[6]
        sign = 1 if -vx * inward > 0 else -1
        return dict(shop=here[-3], turn=sign * self.door_angle)

    def jet(self, props, part_frame):
        """Jato do chafariz (Task 24): a boca no mundo e a direção no chão (o LookVector do Attachment na peça Anchor)."""
        attrs = attributes(props)
        p, r, _ = part_frame
        lp, lr = cframe(props["CFrame"])
        look = rot(r, (-lr[2], -lr[5], -lr[8]))
        flat = math.hypot(look[0], look[2]) or 1.0
        self.life["jets"].append(dict(p=[round(v, 3) for v in local_to_world(p, r, lp)], dir=[round(look[0] / flat, 5), round(look[2] / flat, 5)],
                                      style=attrs.get("Style"), reach=attrs.get("Reach"), rise=attrs.get("Rise"), drop=attrs.get("Drop")))

    def checker_part(self, item, props):
        """Camada do chão em xadrez (Workspace.Map.Checker): o retângulo, a altura do topo e a Texture repetida."""
        tex = next((c for c in item.findall("Item") if c.get("class") == "Texture"), None)
        if tex is None:
            return
        tp = props_of(tex)
        p, _ = cframe(props["CFrame"])
        size = vec3(props["size"])
        key = name_of(item).split("_")[1]  # Checker_<bioma>_<n>
        self.checker.append(dict(key=key, x=[round(p[0] - size[0] / 2, 3), round(p[0] + size[0] / 2, 3)],
                                 z=[round(p[2] - size[2] / 2, 3), round(p[2] + size[2] / 2, 3)], top=round(p[1] + size[1] / 2, 3),
                                 depth=round(size[1], 3), tile=[num(tp.get("StudsPerTileU"), 2), num(tp.get("StudsPerTileV"), 2)]))
        url = tp["Texture"].find("url").text if "Texture" in tp and tp["Texture"].find("url") is not None else None
        image = self.images.get(url)
        if image and image != f"xadrez_{key}":  # a região com outro desenho (o calçadão molhado da Cidade Neon, builder/neon_chao.py)
            self.checker[-1].update(image=image, tint=color3(tp.get("Color3")) if "Color3" in tp else 0xFFFFFF, base=color3(props.get("Color3uint8")),
                                    alpha=round(1 - num(tp.get("Transparency"), 0), 3))

    def texture(self, item, part_frame):
        """Texture na face de cima (Top) de uma peça: o retângulo da face, a repetição e a tinta. Só a face de cima (é a
        que o mapa usa: a calçada)."""
        props = props_of(item)
        face = int(props["Face"].text) if "Face" in props else 5
        url = props["Texture"].find("url").text if "Texture" in props and props["Texture"].find("url") is not None else None
        if face != 1 or url not in self.images:
            return
        p, r, size = part_frame
        self.textures.append(dict(image=self.images[url], c=[round(x, 3) for x in local_to_world(p, r, [0, size[1] / 2, 0])],
                                  u=[round(x, 5) for x in rot(r, (1, 0, 0))], v=[round(x, 5) for x in rot(r, (0, 0, -1))],
                                  w=round(size[0], 3), h=round(size[2], 3),
                                  tile=[num(props.get("StudsPerTileU"), 2), num(props.get("StudsPerTileV"), 2)],
                                  color=color3(props.get("Color3")) if "Color3" in props else 0xFFFFFF))
        if getattr(part_frame, "alpha", 0) > 0:
            self.textures[-1]["part"] = round(part_frame.alpha, 3)  # numa peça transparente (a espuma do mar, Task 31)

    def leaps(self, item, model, part_frame):
        """Peça dos saltos do mar (Task 31: SaltosPeixe com Fish, SaltosGolfinho com Dolphin): o modelo e os pontos (os
        Attachments Salto) no mundo."""
        p, r, _ = part_frame
        spots = []
        for child in item.findall("Item"):
            if child.get("class") == "Attachment" and name_of(child) == "Salto":
                lp, _ = cframe(props_of(child)["CFrame"])
                spots.append([round(v, 3) for v in local_to_world(p, r, lp)])
        self.life["leaps"].append(dict(model=model, pos=[round(v, 3) for v in p], spots=spots))

    def walk(self, item, path, frame=None):
        cls = item.get("class")
        props = props_of(item)
        name = name_of(item)
        here = path + [name]
        if cls == "Model" and attributes(props).get("Model3D"):
            return self.swap_model(item, here)
        if cls in PART_CLASSES:
            attrs = attributes(props)
            if attrs.get("EditOnly"):
                return  # chão reserva do modo de edição: o servidor apaga quando monta o terreno
            if path[-1] == "Checker":
                return self.checker_part(item, props)
            if name == "FechadoSign" and len(path) >= 2 and path[-2] in SHOP_FOLDERS and not self.model:
                return self.closed_sign(item, props, here)
            first = len(self.parts)
            frame = self.part(item, props, here) or frame
            if name == "Register" and "ShopId" in attrs:
                self.marks["shops"][attrs["ShopId"]] = [round(v, 3) for v in cframe(props["CFrame"])[0]]
            if name in ("Register", "RegisterScreen") and len(path) == 3 and path[1] in SHOP_FOLDERS:
                rob = self.robbery.setdefault(path[2], dict(register=None, loot=[], hide=[]))
                rob["hide"].extend(range(first, len(self.parts)))
                if name == "Register":
                    rob["register"] = dict(pos=[round(v, 3) for v in frame[0]], size=[round(v, 3) for v in frame[2]])
            if name == "LootSpot" and "Rarity" in attrs and attrs.get("ShopId"):
                self.robbery.setdefault(attrs["ShopId"], dict(register=None, loot=[], hide=[]))["loot"].append(
                    dict(slot=int(attrs.get("Slot", 0)), rarity=attrs["Rarity"], pos=[round(v, 3) for v in frame[0]]))
            if name == "Anchors" and len(path) >= 2 and path[-1].startswith("Plot"):
                p, r = cframe(props["CFrame"])
                self.marks["plots"].append(dict(name=path[-1], pos=p, front=[r[2], r[5], r[8]]))
            if name.startswith("Zone") and path[-1] == "Zones":
                c, s = vec3(props["CFrame"]), vec3(props["size"])
                self.marks["zones"].append(dict(n=int(attrs.get("Zone", 0)), x0=c[0] - s[0] / 2, x1=c[0] + s[0] / 2))
            if name == "Spawn" and cls == "SpawnLocation":
                self.marks["spawn"] = cframe(props["CFrame"])[0]
            if name == "Barrier":
                self.marks["barrier"] = cframe(props["CFrame"])[0]
            if name == "Giroflex" and attrs.get("Color") in (1, 2):  # o giroflex da viatura (parte C, Task 3): a tela pisca
                self.sirens.append(dict(pos=[round(v, 3) for v in frame[0]], size=[round(v, 3) for v in frame[2]],
                                        color=color3(props.get("Color3uint8")), which=int(attrs["Color"])))
            if name.startswith("Post_") and path[-1] == "Police" and isinstance(attrs.get("Zone"), (int, float)):
                self.posts[str(int(attrs["Zone"]))] = dict(pos=[round(v, 3) for v in frame[0]], size=[round(v, 3) for v in frame[2]])
            if name == "Gaivotas" and isinstance(attrs.get("Gulls"), (int, float)):
                self.life["gulls"].append(dict(pos=[round(v, 3) for v in cframe(props["CFrame"])[0]], n=int(attrs["Gulls"])))
            for attr, model in (("Fish", "Peixe"), ("Dolphin", "Golfinho")):
                if attrs.get(attr) is True:
                    self.leaps(item, model, frame)
        elif cls == "Attachment" and name == "Jato" and frame is not None:
            self.jet(props, frame)
            return
        elif cls == "Attachment" and frame is not None:  # leva a luz para o ponto dele (a da vitrine das lojinhas, ItemLight)
            p, r, _ = frame
            lp, lr = cframe(props["CFrame"]) if "CFrame" in props else ((0, 0, 0), (1, 0, 0, 0, 1, 0, 0, 0, 1))
            frame = Frame((local_to_world(p, r, lp), lr, (0.2, 0.2, 0.2)))
        elif cls in ("PointLight", "SpotLight", "SurfaceLight") and frame is not None:
            row = [*[round(v, 3) for v in frame[0]], color3(props.get("Color")), num(props.get("Range"), 8), num(props.get("Brightness"), 1)]
            shop = self.alarms.setdefault(path[2], dict(lights=[], alarm=None)) if len(path) >= 4 and path[1] in SHOP_FOLDERS else None
            if shop is not None and len(path) == 4 and path[3] == "Alarm":  # a luz da peça Alarm (o servidor acende no alarme)
                shop["alarm"] = dict(pos=[round(v, 3) for v in frame[0]], size=[round(v, 3) for v in frame[2]], light=row)
            elif props.get("Enabled") is None or props["Enabled"].text != "false":
                if shop is not None:
                    shop["lights"].append(len(self.lights))
                self.lights.append(row)
            elif attributes(props).get("NightLight") is True:
                self.lights.append([*row, 1])
        elif cls == "SurfaceGui" and frame is not None:
            only_block = self.swap and self.swap["name"] in self.drawn and attributes(props).get("BlockOnly") is True  # a troca pelo modelo tira (Swaps.Apply)
            shine = attributes(props).get("Shine") is True
            seen = len(self.texts), len(self.pictures)
            if not only_block and (props.get("Enabled") is None or props["Enabled"].text != "false"):  # desligada não aparece (como no Roblox)
                self.gui(item, frame, pool=shine, shine=shine)
            elif attributes(props).get("NightPool") is True:
                self.gui(item, frame, pool=True)
            rows = self.texts[seen[0]:] + self.pictures[seen[1]:]
            shop = "/".join(here[:3]) if len(here) > 3 and here[1] in SHOP_ROOTS else None
            if rows and self.swap is not None and "tag" not in self.swap:
                self.tags += 1
                self.swap["tag"] = self.tags
            for row in rows:  # some com o modelo, ou com a loja (--grafico)
                row.update({"of": self.swap["tag"]} if self.swap is not None else {}, **({"shop": shop} if shop else {}))
            return
        elif cls == "Texture" and frame is not None:
            self.texture(item, frame)
            return
        for child in item.findall("Item"):
            self.walk(child, here, frame if cls in PART_CLASSES or cls == "Attachment" else None)


def zone_lights(root):
    """Config.Zones[i].Light, lido do código do ModuleScript Config embutido no lugar."""
    src = None
    for it in root.iter("Item"):
        if it.get("class") == "ModuleScript" and name_of(it) == "Config":
            src = it.find("Properties/string[@name='Source']").text
            break
    if not src:
        return []
    block = re.search(r"Config\.Zones = \{(.*?)\n\}", src, re.S)
    out = []
    for row in re.findall(r"Name = \"([^\"]+)\".*?Light = \{(.*?)\} \}", block.group(1) if block else ""):
        name, light = row
        entry = dict(name=name)
        for key, val in re.findall(r"(\w+) = ([\d.]+)", light):
            entry[key] = float(val)
        if re.search(r"FixedClock = true", light):
            entry["FixedClock"] = True
        tint = re.search(r"Tint = \{ *(\d+), *(\d+), *(\d+)", light)
        if tint:
            entry["Tint"] = [int(t) for t in tint.groups()]
        out.append(entry)
    return out


def life_config(root):
    """Os números do Config.WorldLife.Fountain (Gravity, Color e os Styles: Rate, Size, Beam) e .Gulls do Config embutido."""
    src = module_source(root, "Config") or ""
    block = re.search(r"Config\.WorldLife = \{(.*?)\n\}", src, re.S)
    if not block:
        return None, None

    def nums(text):
        out = {}
        for key, val in re.findall(r"(\w+) = (\{[^}]*\}|-?[\d.]+)", text):
            vals = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", val)]
            out[key] = vals if val.startswith("{") else vals[0]
        return out

    fountain = re.search(r"\n\tFountain = \{(.*?)\n\t\},", block.group(1), re.S)
    gulls = re.search(r"\n\tGulls = \{(.*?)\n\t\},", block.group(1), re.S)
    fcfg = None
    if fountain:
        styles = re.search(r"Styles = \{(.*?)\n\t\t\}", fountain.group(1), re.S)
        fcfg = nums(fountain.group(1).split("Styles")[0])
        fcfg["Styles"] = {k: nums(v) for k, v in re.findall(r"(\w+) = \{([^}]*)\}", styles.group(1) if styles else "")}
    return fcfg, nums(gulls.group(1)) if gulls else None


def cull_config(root):
    """Os números do corte dos modelos de longe (Config.LowGfx, o .More dele e Config.Details) do Config embutido, para as fotos com --grafico."""
    src = module_source(root, "Config") or ""

    def nums(text):
        return {k: float(v) for k, v in re.findall(r"\b(\w+) = (-?[\d.]+)", text)}

    low = re.search(r"\nConfig\.LowGfx = \{\n(.*?)\n\}", src, re.S)
    more = low and re.search(r"\bMore = \{([^}]*)\}", low.group(1))
    details = re.search(r"\nConfig\.Details = \{([^}]*)\}", src)
    if not (low and details):
        return None
    out = dict(details=nums(details.group(1)), leve=nums(re.sub(r"\b\w+ = \{[^}]*\},?", "", low.group(1))))
    out["maisleve"] = nums(more.group(1)) if more else out["leve"]
    return out


def sea_config(root):
    """Os números do Config.WorldLife.Fish e .Dolphin do Config embutido (Task 31): {Fish: {...}, Dolphin: {...}}, com as
    Colors dos peixes em listas [r, g, b]."""
    src = module_source(root, "Config") or ""
    block = re.search(r"Config\.WorldLife = \{(.*?)\n\}", src, re.S)
    out = {}
    for key in ("Fish", "Dolphin"):
        m = block and (re.search(rf"\n\t{key} = \{{\n(.*?)\n\t\}},", block.group(1), re.S)
                       or re.search(rf"^\t{key} = \{{(.*)\}},$", block.group(1), re.M))
        if not m:
            continue
        text = m.group(1)
        colors = re.search(r"Colors = \{(.*)\}", text)
        cfg = {k: float(v) for k, v in re.findall(r"\b(\w+) = (-?[\d.]+)\b", re.sub(r"Colors = \{.*\}", "", text))}
        if colors:
            cfg["Colors"] = [[int(c) for c in rgb] for rgb in re.findall(r"\{ *(\d+), *(\d+), *(\d+) *\}", colors.group(1))]
        out[key] = cfg
    return out


def traffic_config(root):
    """Os números do Config.WorldLife.Traffic do Config embutido (Task 32): {Phase, Yellow, Dim} ou None."""
    src = module_source(root, "Config") or ""
    block = re.search(r"Config\.WorldLife = \{(.*?)\n\}", src, re.S)
    m = block and re.search(r"^\tTraffic = \{(.*)\},$", block.group(1), re.M)
    return {k: float(v) for k, v in re.findall(r"\b(\w+) = (-?[\d.]+)", m.group(1))} if m else None


def siren_config(root):
    """Os números do Config.FX.Siren do Config embutido (parte D, Task 9): {Color, Tint, Shaft, ShaftWidth, ...} ou None."""
    src = module_source(root, "Config") or ""
    m = re.search(r"^\tSiren = \{(.*)\},$", src, re.M)
    if not m:
        return None
    out = {}
    for key, val in re.findall(r"(\w+) = (\{[^}]*\}|-?[\d.]+)", m.group(1)):
        vals = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", val)]
        out[key] = vals if val.startswith("{") else vals[0]
    return out


def robbery_config(root):
    """Os números do segurar E com cara de filme do Config embutido (parte D, Task 8): {RobberyFX, Holding e Notas (os do FX),
    Bills (a cor das notas, a do FX.CashRain), Gold (o FX.Highlights.Gold), Glow (o Loot.Glow: {raridade: [r, g, b]})} ou None."""
    src = module_source(root, "Config") or ""

    def nums(text):
        out = {}
        for key, val in re.findall(r"(\w+) = (\{[^}]*\}|-?[\d.]+)", text):
            vals = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", val)]
            out[key] = vals if val.startswith("{") else vals[0]
        return out

    fx = re.search(r"^Config\.RobberyFX = \{(.*)\}$", src, re.M)
    block = re.search(r"^Config\.FX = \{(.*?)\n\}", src, re.M | re.S)
    loot = re.search(r"^Config\.Loot = \{(.*?)\n\}", src, re.M | re.S)
    if not (fx and block and loot):
        return None
    hold, notas, rain, high = (re.search(rf"^\t{k} = \{{(.*)\}},$", block.group(1), re.M)
                               for k in ("Holding", "Notas", "CashRain", "Highlights"))
    glow = re.search(r"^\tGlow = \{(.*)\},$", loot.group(1), re.M)
    if not (hold and notas and rain and high and glow):
        return None
    return dict(RobberyFX=nums(fx.group(1)), Holding=nums(hold.group(1)), Notas=nums(notas.group(1)),
                Bills=nums(rain.group(1))["Color"], Gold=nums(high.group(1))["Gold"], Glow=nums(glow.group(1)))


def udim2(el, default, w, h, pps):
    """Um UDim2 (XS, XO, YS, YO) em studs numa face de w x h (os pixels pelo PixelsPerStud): (x, y)."""
    xs, xo, ys, yo = default if el is None else (num(el.find("XS")), num(el.find("XO")), num(el.find("YS")), num(el.find("YO")))
    return xs * w + xo / pps, ys * h + yo / pps


def module_source(root, name):
    for it in root.iter("Item"):
        if it.get("class") == "ModuleScript" and name_of(it) == name:
            return it.find("Properties/string[@name='Source']").text
    return None


def terrain(root):
    """Roda o TerrainPlan embutido no lugar (com o Config embutido) no Lune e devolve o JSON do terrain.luau."""
    plan, config = module_source(root, "TerrainPlan"), module_source(root, "Config")
    if not plan or not config:
        return None
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    with tempfile.TemporaryDirectory() as tmp:
        paths = [os.path.join(tmp, n) for n in ("Config.luau", "TerrainPlan.luau", "terrain.json")]
        for path, text in zip(paths, (config, plan)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        subprocess.run([lune, "run", os.path.join(HERE, "terrain.luau"), *paths], check=True)
        with open(paths[2], encoding="utf-8") as f:
            return json.load(f)


def built_plots(place, away=None, levels=None):
    """Roda o plots.luau no lugar: as bases montadas pelo PlotBuilder embutido (peças, luzes e resumo). away = os terrenos dos vizinhos fora do jogo ("2,3,5")."""
    root = ET.parse(place).getroot()
    if not module_source(root, "PlotBuilder"):
        return None
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "plots.json")
        models = os.path.join(HERE, "..", "..", "art", "blender", "out")
        subprocess.run([lune, "run", os.path.join(HERE, "plots.luau"), place, out, models, *([f"vizinhos={away}"] if away else []), *([f"niveis={levels}"] if levels else [])], check=True)
        with open(out, encoding="utf-8") as f:
            return json.load(f)


def pedestrians(place):
    """Roda o pedestrians.luau no lugar: as pistas e onde começam os pedestres de quem está em cada zona (Task 34)."""
    root = ET.parse(place).getroot()
    if not module_source(root, "WalkPlan"):
        return None
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "pedestrians.json")
        subprocess.run([lune, "run", os.path.join(HERE, "pedestrians.luau"), place, out], check=True)
        with open(out, encoding="utf-8") as f:
            return json.load(f)


def critters(place):
    """Roda o critters.luau no lugar: os pombos, os caranguejos e os bichos dos pedestres numa foto parada (Task 35)."""
    root = ET.parse(place).getroot()
    if not module_source(root, "CritterRules"):
        return None
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "critters.json")
        subprocess.run([lune, "run", os.path.join(HERE, "critters.luau"), place, out], check=True)
        with open(out, encoding="utf-8") as f:
            return json.load(f)


def weather(root):
    """Roda o weather.luau com o Config e o WeatherRules embutidos no lugar: o clima de cada zona (Task 30)."""
    rules, config = module_source(root, "WeatherRules"), module_source(root, "Config")
    if not rules or not config:
        return None
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    with tempfile.TemporaryDirectory() as tmp:
        paths = [os.path.join(tmp, n) for n in ("Config.luau", "WeatherRules.luau", "weather.json")]
        for path, text in zip(paths, (config, rules)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        subprocess.run([lune, "run", os.path.join(HERE, "weather.luau"), *paths], check=True)
        with open(paths[2], encoding="utf-8") as f:
            return json.load(f)


def natal(root, swaps):
    """Roda o natal.luau com os módulos embutidos no lugar e o evento ligado: o que o servidor e a tela mudam no Natal."""
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    models = os.path.join(HERE, "..", "..", "art", "blender", "out", "models.json")
    with tempfile.TemporaryDirectory() as tmp:
        shared = next(i for i in root.iter("Item") if i.get("class") == "Folder" and name_of(i) == "Shared")
        for module in shared.findall("Item"):
            with open(os.path.join(tmp, name_of(module) + ".luau"), "w", encoding="utf-8") as f:
                f.write(module.find("Properties/string[@name='Source']").text)
        out, colors = os.path.join(tmp, "natal.json"), os.path.join(tmp, "cores.json")
        with open(colors, "w", encoding="utf-8") as f:
            json.dump(sorted({(s["name"], label, hexa) for s in swaps for label, hexa in s["colors"].items()}), f)
        subprocess.run([lune, "run", os.path.join(HERE, "natal.luau"), tmp, models, colors, out], check=True)
        with open(out, encoding="utf-8") as f:
            return json.load(f)


def dress(data, xmas, roofs):
    """Veste a cena já exportada de Natal, como o Game/Natal faz no servidor: a árvore no lugar do chafariz (sem a estátua nem os jatos
    d'água), as peças da Config.Natal.Scene e o Ladrão Noel, o xadrez de neve, a neve pousada nas copas e telhados e a que cai."""
    for k, shop in roofs.items():  # os telhados em bloco das lojas dos bairros nevados
        if shop in xmas["roofs"]:
            data["parts"][k][16] = (xmas["roof"][0] << 16) + (xmas["roof"][1] << 8) + xmas["roof"][2]
    empty_plaza(data, "ArvoreNatal")
    for k, (name, x, y, z, yaw, scale) in enumerate(xmas["scene"]):
        data["swaps"].append(dict(name=name, model=f"Workspace/Map/Natal/{k}", pos=[x, y, z], yaw=yaw, scale=scale, colors={}, alphas={}))
    tint = xmas["tint"] or {}
    for s in data["swaps"]:
        s["colors"] = {label: tint.get(f"{s['name']}|{label}|{hexa}", hexa) for label, hexa in s["colors"].items()}
        if s["name"] in xmas["snow"]:  # a cor da âncora (já com neve) vence a do modelo, como no Swaps
            s["snow"] = xmas["snow"][s["name"]]
    for area in data["checker"]:
        if area["key"] in xmas["ground"]:  # a imagem da montanha, com o tom da neve por cima (Texture.Color3)
            r, g, b = xmas["groundTint"]
            area.update(key=xmas["ground"][area["key"]], image="xadrez_" + xmas["ground"][area["key"]], tint=(r << 16) + (g << 8) + b, base=0xFFFFFF, alpha=1)
    data["lights"].extend(xmas["lights"])
    data["terrain"]["colors"].update(xmas["terrain"])
    data["weather"] = xmas["weather"]
    if data["critters"]:
        data["critters"]["hats"] = xmas["hats"]


def plaza_month(root, data, theme):
    """Veste a praça com um tema da Praça do mês, como o Game/PlazaMonth faz no servidor: o palco no lugar do chafariz (sem a estátua
    nem os jatos d'água), os enfeites e as luzes dele."""
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    with tempfile.TemporaryDirectory() as tmp:
        config, out = os.path.join(tmp, "Config.luau"), os.path.join(tmp, "praca.json")
        with open(config, "w", encoding="utf-8") as f:
            f.write(module_source(root, "Config"))
        subprocess.run([lune, "run", os.path.join(HERE, "praca_mes.luau"), config, theme, out], check=True)
        with open(out, encoding="utf-8") as f:
            month = json.load(f)
    empty_plaza(data, month["stage"])
    for k, (name, x, y, z, yaw, scale) in enumerate(month["scene"]):
        data["swaps"].append(dict(name=name, model=f"Workspace/Map/PlazaMonth/{k}", pos=[x, y, z], yaw=yaw, scale=scale, colors={}, alphas={}))
    data["lights"].extend(month["lights"])


def empty_plaza(data, stage):
    """O modelo `stage` no lugar do chafariz da cena já exportada, sem a estátua nem os jatos d'água."""
    statue = {s["model"] for s in data["swaps"] if s["name"] == "EstatuaMascote"}
    data["swaps"] = [s for s in data["swaps"] if s["model"] not in statue]
    keep = [k for k, p in enumerate(data["parts"]) if not (len(p) > 20 and p[20] in statue)]
    moved = {old: new for new, old in enumerate(keep)}  # os glows, as peças soltas das lojas e as do caixa apontam para o número da peça
    data["parts"] = [data["parts"][k] for k in keep]
    data["glows"] = [moved[k] for k in data["glows"] if k in moved]
    data["loose"] = {moved[k]: shop for k, shop in data["loose"].items() if k in moved}
    for rob in data["robbery"]["shops"].values():
        rob["hide"] = [moved[k] for k in rob["hide"] if k in moved]
    for s in data["swaps"]:
        if s["name"] == "Chafariz":
            s.update(name=stage, alphas={}, colors={})
    data["life"]["jets"] = []


def lighting(root, images=None):
    lt = next(i for i in root.findall("Item") if i.get("class") == "Lighting")
    out = {}
    for item in [lt, *lt.findall("Item")]:
        d = {}
        for key, el in props_of(item).items():
            if el.tag == "Color3":
                d[key] = color3(el)
            elif el.tag in ("float", "double", "int", "token"):
                d[key] = float(el.text)
            elif el.tag == "bool":
                d[key] = el.text == "true"
            elif key == "MoonTextureId" and el.find("url") is not None:
                d["MoonImage"] = (images or {}).get(el.find("url").text)
        out[item.get("class")] = d
    return out


def export(place, out_path, bases=True, xmas=False, month=None, away=None, levels=None):
    root = ET.parse(place).getroot()
    ws = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
    ex = Exporter()
    doors = re.search(r"^Config\.ShopDoors = \{[^}]*\bAngle = ([\d.]+)", module_source(root, "Config") or "", re.M)
    ex.door_angle = float(doors.group(1)) if doors else None
    ids = module_source(root, "AssetIds") or ""
    ex.images = {url: name for name, url in re.findall(r'(\w+) = "(rbxassetid://\d+)"', ids)}
    for child in ws.findall("Item"):
        ex.walk(child, ["Workspace"])
    ex.marks["plots"].sort(key=lambda p: int(p["name"][4:]))
    ex.marks["zones"].sort(key=lambda z: z["n"])
    ground = terrain(root)
    built = built_plots(place, away, levels) if bases else None
    if built:
        ex.parts.extend(built["parts"])
        ex.lights.extend(built["lights"])
        ex.swaps.extend(built.get("swaps", []))  # as casas do Blender (Casa<n>) que o PlotBuilder pôs nas bases
        ex.texts.extend(built.get("texts", []))  # a tela da esteira de cada base (parte D), posada pelo plots.luau
    ex.life["fountain"], ex.life["gull"] = life_config(root)
    ex.life["sea"] = sea_config(root)
    ex.life["traffic"] = traffic_config(root)
    data = dict(parts=ex.parts, lights=ex.lights, texts=ex.texts, lighting=lighting(root, ex.images), zones=zone_lights(root), marks=ex.marks,
                terrain=ground, swaps=ex.swaps, glows=ex.glows, checker=ex.checker, textures=ex.textures, bases=built["plots"] if built else None,
                pictures=ex.pictures, pools=ex.pools, life=ex.life, pedestrians=pedestrians(place), weather=weather(root),
                critters=critters(place), closed=ex.closed, alarms=dict(shops=ex.alarms, siren=siren_config(root)),
                sirens=ex.sirens, posts=ex.posts, robbery=dict(shops=ex.robbery, config=robbery_config(root)), cull=cull_config(root), loose=ex.loose)
    if xmas:
        dress(data, natal(root, data["swaps"]), ex.roofs)
    if month:
        plaza_month(root, data, month)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    cols = len(ground["cells"]) if ground else 0
    print(f"{out_path}: {len(ex.parts)} peças visíveis, {len(ex.swaps)} trocas, {len(ex.lights)} luzes, {len(ex.texts)} textos, {cols} colunas de terreno")


if __name__ == "__main__":
    argv = [a for a in sys.argv[1:] if a not in ("--sem-bases", "--natal") and not a.startswith(("--praca=", "--vizinhos=", "--niveis="))]
    if len(argv) != 2:
        sys.exit("uso: export.py <lugar.rbxlx> <saida.json> [--sem-bases] [--natal] [--praca=<Id>] [--vizinhos=<terrenos>] [--niveis=1,3,5,6,10,14,30]")
    export(argv[0], argv[1], bases="--sem-bases" not in sys.argv, xmas="--natal" in sys.argv,
           month=next((a[len("--praca="):] for a in sys.argv if a.startswith("--praca=")), None),
           away=next((a[len("--vizinhos="):] for a in sys.argv if a.startswith("--vizinhos=")), None),
           levels=next((a[len("--niveis="):] for a in sys.argv if a.startswith("--niveis=")), None))
