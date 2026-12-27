"""Os seis seguranças das lojas ricas (Config.EliteLook.People): o trio do fliperama, na loja de Eletrônicos, e o trio de mordomos, na Joalheria.

  EliGamer    1 Pixel (comprido, headset e óculos de realidade virtual na testa, um teclado feito taco)
              2 Bateria (largo, gorro com antena, a pilha gigante nas costas, um joystick no fio)
              3 Bugada (pequena, dois coques de orelha de robô, óculos redondos, a jaqueta arrastando, um pau de selfie)
  EliMordomo  1 Jarbas (comprido, monóculo e nariz empinado, a bandeja com a taça)
              2 Armário (o ombro de dois metros e a cabecinha com a peruca que não cabe, um castiçal)
              3 Duquesa (pequena, a saia-balão e a peruca mais alta que ela, uma sombrinha)

Cada trio divide um modelo: o rótulo que acaba em 1, 2 ou 3 é só daquela pessoa, e a ficha dela pula os dos outros (Skip); o que não tem número é dos três (os olhos).
O corpo é o do povo da rua (PedCorpo) e as contas são as dos ladrões (leia o cabeçalho do Ladroes.py): o que é de cada um é desenhado no tamanho FINAL dele
(Medida) e volta para o boneco padrão no fim. A arma fica na mão direita (HandR), desenhada em pé, com o cabo na origem dela (NaMao, o Tool da ficha).

Rodar: python3 avenida/art/blender/build_all.py SegurancasElite      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=elite)"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Ladroes  # noqa: E402
import lowpoly as lp  # noqa: E402
from Ladroes import EYE, GOLD, INK, MOUTH, TEETH, UP, WHITE, Softer, around_loft, cone, curve, dome, hem, lid, on_head, puffy, shape_cloud, sheet, striped, to_skull  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from Pedestres import BELLY, FORE, HEAD_Y, HIPS, TORSO, Loft, add_open, around, bun, face, limb_of, lock, oval, patch, shape_shell, shell, skull, smile, wrap  # noqa: E402

EACH_TRIS, EACH_PARTS = 1500, 22  # o que cada pessoa veste do modelo, com a arma
TRIO_TRIS = 3 * EACH_TRIS

# altura, largura e cabeça de cada um: as do Config.EliteLook (o test_segurancas_elite.py confere)
SIZES = {"Eletronicos1": (1.2, 0.82, 0.98), "Eletronicos2": (0.98, 1.26, 1.06), "Eletronicos3": (0.8, 0.92, 1.1),
         "Joalheria1": (1.22, 0.8, 0.96), "Joalheria2": (1.12, 1.3, 0.8), "Joalheria3": (0.82, 0.94, 1.04)}

LIME, TEAL = lp.rgb(112, 168, 34), lp.rgb(44, 188, 194)  # o limão aceso (Neon, só em friso; mais claro ele estoura, e a Cidade Neon já brilha muito) e o turquesa dos recortes
WINE, CREAM, WIG = lp.rgb(150, 26, 62), lp.rgb(255, 240, 208), lp.rgb(243, 239, 238)
SILVER = lp.rgb(206, 214, 228)
GEAR = lp.rgb(38, 172, 184)  # o headset e os óculos
GLOW = {LIME, lp.rgb(255, 176, 60)}  # as cores que saem de Neon: o friso e a chama (a tela do celular, grande e do lado do rosto, ofuscava)

SOLO = re.compile(r"Head(Olho|Pupila|Pisca|PiscaRisco|Boca|Dente|Sobra|Brava)\d?$")  # a tela mexe em cada um destes sozinho


class Medida(Ladroes.Medida):
    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Turma(Softer):
    """O modelo de um trio. mark = de quem são as peças desenhadas agora ("1", "2", "3"; vazio = dos três): vai no fim do rótulo. hat = os rótulos do que
    voa da cabeça, que também não juntam com o resto."""

    def __init__(self, name, people):
        super().__init__(name)
        self.limit, self.people, self.mark, self.hat = TRIO_TRIS, people, "", set()

    def join(self, label, color, material, mesh):
        label += self.mark
        key = (lp.hexcolor(color), material or ("Neon" if color in GLOW else ""), limb_of(label), self.mark, label if SOLO.match(label) or label in self.hat else "")
        group = self.groups.get(key)
        if group is None:
            group = {"label": label, "labels": set(), "color": color, "material": key[1], "bm": lp.bmesh.new()}
            self.groups[key] = group
        group["labels"].add(label)
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)

    def dress(self, *draws):
        """Desenha as três pessoas e devolve cada uma da medida dela para o boneco padrão."""
        for n, draw in enumerate(draws, 1):
            self.mark = str(n)
            draw(self, Medida(self.people[n - 1]))
        for g in self.groups.values():
            if g["label"][-1].isdigit() and limb_of(g["label"]) != "Head":
                tall, wide, _ = SIZES[self.people[int(g["label"][-1]) - 1]]
                for v in g["bm"].verts:
                    v.co = Vector((v.co.x / wide, v.co.y / tall, v.co.z / wide))
        self.pivot()
        return self


def worn(m, n):
    """As peças que a pessoa n veste do modelo: [(rótulo, triângulos)]."""
    return [(g["label"], sum(len(f.verts) - 2 for f in g["bm"].faces)) for g in m.groups.values() if not g.get("exact") and (g["label"][-1] == str(n) or not g["label"][-1].isdigit())]


class Pano:
    """Recebe as formas do striped e guarda cada face virada como foi desenhada: num pano solto, o acerto automático das normais (o do Model.add) às vezes vira o
    avesso e as beiradas para dentro, e ali se veria um buraco."""

    def __init__(self, m):
        self.m = m

    def add(self, label, color, shape, **kw):
        bm = lp.bmesh.new()
        shape(bm, **kw)
        mesh = lp.bpy.data.meshes.new("pano")
        bm.to_mesh(mesh)
        bm.free()
        self.m.join(label, color, "", mesh)


class NaMao:
    """A arma na mão direita, desenhada em pé: o cabo na origem, a ponta para +Y (na mão, com o braço caído, ela aponta para a frente).
    at e turn são os do Tool da ficha dele (o giro na ordem do Roblox: x, depois y, depois z)."""

    def __init__(self, m, who, at=(1, 1.65, 0), turn=(-90, 0, 0)):
        x, y, z = turn
        self.m, self.to = m, lp.place(tuple(who.at(*at)), (x, 0, 0)) @ lp.place(rot=(0, y, 0)) @ lp.place(rot=(0, 0, z))

    def add(self, label, color, shape, pos=(0, 0, 0), rot=(0, 0, 0), **kw):
        self.m.add("HandR" + label, color, shape, self.to @ lp.place(pos, rot), **kw)

    def tube(self, label, color, points, radii, segments=5):
        self.m.tube("HandR" + label, color, [self.to @ Vector(p) for p in points], radii, segments=segments, cap_rings=1)

    def open(self, label, color, builder, middle=(0, 0, 0)):
        def turned(bm):
            builder(bm)
            lp.bmesh.ops.transform(bm, matrix=self.to, verts=bm.verts)
        add_open(self.m, "HandR" + label, color, turned, middle=tuple(self.to @ Vector(middle)))

    def patch(self, label, color, outline, lift, where, edge=0.0, middle=(0, 0, 0)):
        patch(self.m, "HandR" + label, color, outline, lift, where=lambda x, y, g=0.0: self.to @ Vector(where(x, y, g)), rings=1, edge=edge, middle=tuple(self.to @ Vector(middle)))


# ---------------------------------------------------------------------------
# o rosto
# ---------------------------------------------------------------------------

def eyes(m, x, y, w, h, lift, pupil):
    """O par de olhos do trio (sem número: é dos três): o branco saltado, a pupila e o brilho. pupil = (x, y, w, h). Devolve a superfície do direito."""
    for s in (-1, 1):
        on = Ladroes.eye(m, s * x, y, w, h, lift, (s * pupil[0], pupil[1], pupil[2], pupil[3]), n=11)
    return on


def brows(m, color, calm, angry, thick=0.06, grow=0.1, segments=4):
    """As sobrancelhas de sempre (HeadSobra) e as de bravo (HeadBrava), uma no lugar da outra: [(x, y)] da direita, ou {1: a direita, -1: a esquerda};
    com um ponto em x = 0 no fim é uma só, de um lado ao outro."""
    for label, shape in (("HeadSobra", calm), ("HeadBrava", angry)):
        for s in (1, -1):
            pts = shape[s] if isinstance(shape, dict) else shape
            whole = pts[-1][0] == 0
            if whole and s < 0:
                continue
            line = [(s * x, y) for x, y in pts] + ([(-x, y) for x, y in pts[-2::-1]] if whole else [])
            n = len(line) - 1
            m.tube(label, color, [face(x, y, grow) for x, y in line], [thick * (0.55 + 0.45 * math.sin(math.pi * min(1.0, 0.18 + 0.82 * i / n) if not whole else math.pi / 2 if 0 < i < n else 0.4)) for i in range(n + 1)],
                   segments=segments, cap_rings=1)


def ring(m, label, color, x, y, rx, ry, grow, thick, n=9):
    """Um aro de óculos em volta do olho."""
    m.loop(label, color, [face(x + rx * math.cos(a), y + ry * math.sin(a), grow) for a in (2 * math.pi * k / n for k in range(n))], thick, normal=(0, 0, 1), segments=3)


# ---------------------------------------------------------------------------
# o trio do fliperama
# ---------------------------------------------------------------------------

def plus(x, y, a, b):
    """O contorno da cruz do controle."""
    return [(x + u, y + v) for u, v in ((b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b))]


def jacket(m, body, low, neck, chest, k=1.0, waist=True):
    """A jaqueta do fliperama: o peito é um controle (a cruz de um lado, os dois botões do outro), o zíper, a barra e a gola acesos."""
    y, x = chest
    middle = (0, y, 0)
    patch(m, "TorsoLimao", LIME, plus(x, y, 0.17 * k, 0.06 * k), 0.05, where=body.face, rings=1, edge=0.03, middle=middle)
    for u, v in ((0.09, 0.07), (-0.09, -0.07)):
        patch(m, "TorsoLimao", LIME, oval(-x + u * k, y + v * k, 0.075 * k, 0.075 * k, 7), 0.05, where=body.face, rings=1, edge=0.02, middle=middle)
    if waist:
        hem(m, "TorsoLimao", LIME, around_loft(body, low, 12), [(-0.01, -0.05), (0.05, 0.0), (-0.01, 0.05)])
    m.sweep("TorsoLimao", LIME, [body.face(0, low + (neck[0] - 0.12 - low) * i / 3, 0.012) for i in range(4)], 0.032, segments=3)
    # a gola em pé, aberta na frente
    collar = []
    for i in range(9):
        a = math.radians(26 + 308 * i / 8)
        collar.append((Vector((neck[1] * math.sin(a), neck[0], -neck[2] * math.cos(a) + 0.02)), Vector((math.sin(a), 0, -math.cos(a))), UP))
    hem(m, "TorsoGola", TEAL, collar, [(0.03, -0.16), (0.1, 0.0), (0.07, 0.16), (-0.03, 0.12)], closed=False)


def sneaker(m, who, s, main, sole, w, back, front, high, wheels=False, around_it=9):
    """O tênis enorme de cano alto, do calcanhar (back, +Z) até o bico (front, -Z)."""
    foot, x = "FootR" if s > 0 else "FootL", s * 0.39 * who.wide
    z, d = (back + front) / 2, (back - front) / 2
    upper = Loft([(0.15, 0.94 * w, 0.95 * d, x, z), (0.3, w, 0.97 * d, x, z), (0.46, 0.92 * w, 0.76 * d, x, z + 0.18 * d), (0.62, 0.7 * w, 0.44 * d, x, back - 0.5 * d), (high - 0.08, 0.74 * w, 0.42 * d, x, back - 0.46 * d), (high, 0.62 * w, 0.34 * d, x, back - 0.44 * d)], 2.3)
    m.add(foot + "Tenis", main, upper.shape, segments=8)
    base = Loft([(0.0, 0.96 * w, 0.98 * d, x, z), (0.09, 1.1 * w, 1.05 * d, x, z), (0.2, 1.02 * w, 1.0 * d, x, z)], 2.5)
    m.add(foot + "Sola", sole, base.shape, segments=around_it)
    # o cadarço aceso não cabe na conta: a língua, na cor da sola, sai do cano
    tongue = [(x, 0.5, front + 0.62 * d), (x, 0.72, back - 0.98 * d), (x, high + 0.1, back - 0.98 * d)]
    m.tube(foot + "Sola", sole, tongue, [0.1, 0.13, 0.1], segments=4, cap_rings=1)
    if wheels:  # as rodinhas do patins, duas de cada lado de fora, coladas na sola
        def side(along, y, g=0.0):
            _, bw, bd, cx, cz, n = base.at(y)
            return Vector((cx + s * (bw * (1 - min(0.98, abs(along - cz) / bd) ** n) ** (1 / n) + g), y, along))
        for u in (-0.5, 0.5):
            patch(m, foot + "Tenis", main, oval(z + u * d, 0.13, 0.13, 0.125, 8), 0.07, where=side, rings=1, edge=-0.015, middle=(x, 0.13, z))


def pixel(m, who):
    """O comprido: o headset gigante, os óculos de realidade virtual na testa, a olheira, o aparelho nos dentes e o teclado."""
    skin, tired, hair, dark = lp.rgb(250, 214, 184), lp.rgb(228, 160, 150), lp.rgb(236, 104, 40), lp.rgb(52, 46, 78)
    m.hat |= {"HeadFone1", "HeadLuz1"}
    # o cabelo espetado, amassado onde passa o arco do headset
    line = (40, 50, 82, 110, 116)
    shell(m, "HeadCabelo", hair, line, 0.1, segments=12, rows=2, top=0.05, wave=lambda t, v: -0.06 * math.exp(-((abs((t + 180) % 360 - 180) - 88) / 20) ** 2) + 0.03 * math.sin(math.radians(t * 5)))
    for turn, down, long, lean in ((-24, 20, 0.42, -0.1), (26, 22, 0.46, 0.14), (0, 4, 0.4, 0.02), (150, 30, 0.44, 0.1), (-150, 32, 0.4, -0.12), (180, 66, 0.36, 0), (128, 84, 0.34, 0.12), (-128, 84, 0.34, -0.12)):
        p, out = skull(turn, down, 0.02), (skull(turn, down, 1.0) - skull(turn, down)).normalized()
        side = out.cross(UP if abs(out.y) < 0.9 else Vector((0, 0, 1))).normalized()
        up = side.cross(out)
        cone(m, "HeadCabelo", hair, [p + side * 0.17, p + up * 0.17, p - side * 0.17, p - up * 0.17], p + out * long + Vector((lean, 0.06, 0)))
    # o headset: as conchas, o arco e o microfone
    m.sweep("HeadFone", GEAR, [skull(t, d, 0.17) for t, d in ((88, 82), (88, 50), (88, 18), (-88, 18), (-88, 50), (-88, 82))], 0.085, segments=4)
    for s in (-1, 1):
        bun(m, "HeadFone", GEAR, 0.34, 0.38, (s * 0.88, HEAD_Y - 0.04, 0.03), segments=8)
        patch(m, "HeadLuz", LIME, oval(0.03, -0.04, 0.2, 0.2, 7), 0.05, where=lambda z, y, g=0.0, s=s: Vector((s * (1.02 + g), HEAD_Y + y, z)), rings=1, edge=0.0, middle=(0, HEAD_Y, 0))
    mic = [Vector((-0.98, HEAD_Y - 0.34, -0.1)), Vector((-0.86, HEAD_Y - 0.6, -0.56)), Vector((-0.42, HEAD_Y - 0.58, -0.94))]
    m.sweep("HeadFone", GEAR, mic, 0.04, segments=3)
    m.sphere("HeadFone", GEAR, 0.11, tuple(mic[-1]), segments=5, rings=4)
    # os óculos de realidade virtual, empurrados para a testa
    visor = (0, HEAD_Y + 0.68, -0.6)
    m.box("HeadFone", GEAR, (1.16, 0.5, 0.38), visor, (32, 0, 0), bevel=0.13)
    plate = lp.place(visor, (32, 0, 0))
    patch(m, "HeadLuz", LIME, oval(0, 0, 0.42, 0.13, 8, square=3.4), 0.03, where=lambda x, y, g=0.0: plate @ Vector((x, y, -0.19 - g)), rings=1, edge=0.0, middle=tuple(plate @ Vector((0, 0, 0.1))))
    strap = [(skull(t, 47 + 12 * (1 - math.cos(math.radians(t))) / 2, 0.12), Vector((math.sin(math.radians(t)), 0.3, -math.cos(math.radians(t)))).normalized(), UP) for t in range(52, 309, 32)]
    hem(m, "HeadFone", GEAR, strap, [(-0.05, -0.12), (0.05, -0.08), (0.05, 0.08), (-0.05, 0.12)], closed=False, middle=(0, HEAD_Y, 0))
    # a cara de quem não dorme: a pálpebra, a olheira e o narigão
    for s in (-1, 1):
        on = dome(s * 0.235, 0.09, 0.2, 0.235, 0.17)
        lid(m, "HeadOlheira", tired, s * 0.235, 0.09, 0.2, 0.235, on, 0.36, slant=0.03, n=7)
        patch(m, "HeadOlheira", tired, [(s * (0.235 + 0.2 * u), v) for u, v in ((-1, -0.08), (-0.6, -0.17), (0, -0.2), (0.6, -0.17), (1, -0.08), (0.7, -0.26), (0, -0.32), (-0.7, -0.26))], 0.05, rings=1, edge=0.01)
    Ladroes.wink(m, skin, 0.235, 0.09, 0.2, 0.235, on)
    m.sphere("HeadOlheira", tired, 0.16, (0, HEAD_Y - 0.14, -0.84), (-14, 0, 0), scale=(0.85, 0.8, 1.7), segments=6, rings=4)
    brows(m, hair, [(0.08, 0.41), (0.26, 0.45), (0.44, 0.38)], [(0.07, 0.25), (0.25, 0.36), (0.46, 0.44)], 0.062, 0.12)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.44, 0.33, 0.08, 0.16, 8), 0.03, rings=1, edge=-0.01)
    patch(m, "HeadDente", TEETH, [(-0.27, -0.385), (-0.14, -0.425), (0, -0.44), (0.14, -0.425), (0.27, -0.385), (0.23, -0.49), (0, -0.54), (-0.23, -0.49)], 0.055, rings=1, edge=0.03)
    m.sweep("HeadAparelho", lp.rgb(120, 136, 168), [face(x, y, 0.062) for x, y in ((-0.23, -0.44), (-0.08, -0.482), (0.08, -0.482), (0.23, -0.44))], 0.018, segments=3)
    for x, y in ((-0.16, -0.462), (0.0, -0.488), (0.16, -0.462)):
        patch(m, "HeadAparelho", lp.rgb(120, 136, 168), oval(x, y, 0.036, 0.036, 4), 0.085, rings=1, edge=0.06)
    # a jaqueta, os tênis e o teclado
    body = who.loft(TORSO)
    jacket(m, body, 2.66, (4.06, 0.36, 0.33), (3.44, 0.27))
    # nas costas, a estrela torta da turma
    star = [((0.26 if i % 2 == 0 else 0.11) * math.sin(math.pi * i / 5 + 0.22), 3.36 + (0.26 if i % 2 == 0 else 0.11) * math.cos(math.pi * i / 5 + 0.22)) for i in range(10)]
    patch(m, "TorsoLimao", LIME, star, 0.05, where=lambda x, y, g=0.0: body.face(x, y, g, 1), rings=1, edge=0.02, middle=(0, 3.36, 0))
    for s in (-1, 1):
        sneaker(m, who, s, WHITE, LIME_FLAT, 0.31, 0.42, -0.98, 0.86)
    gun = NaMao(m, who, turn=(-90, 135, 0))  # o punho reto de quem segura uma tábua pela ponta
    gun.add("Teclado", dark, lp.shape_box, (0, 0.98, 0), size=(0.86, 2.3, 0.16), bevel=0.05)

    def keys(cells):
        """As teclas, na face de cima: [(x, y, meia largura, meia altura)]."""
        def shape(bm):
            for x, y, w, h in cells:
                low, top = ([bm.verts.new((x + a * (w - g), y + b * (h - g), z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for g, z in ((0, 0.07), (0.03, 0.16)))
                bm.faces.new(top)
                for i in range(4):
                    bm.faces.new((low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]))
        return shape
    cells = {(c, r): (0.27 * c - 0.27, 0.52 + 0.28 * r, 0.115, 0.12) for r in range(6) for c in range(3)}
    lit = {(0, 3), (1, 2), (1, 3), (1, 4)}  # as setas, acesas
    for gone in ((2, 1), (2, 2), (2, 3), (0, 2), (0, 4)):
        cells.pop(gone)
    gun.open("Tecla", WHITE, keys([v for k, v in cells.items() if k not in lit] + [(0.27, 0.52 + 0.28 * 2, 0.115, 0.4)]), (0, 1, -0.4))  # a última é a barra de espaço
    gun.open("Luz", LIME, keys([cells[k] for k in sorted(lit)]), (0, 1, -0.4))


LIME_FLAT = lp.rgb(168, 224, 60)  # o mesmo limão, sem acender (a sola, a barra)


def bateria(m, who):
    """O largo: o gorro com antena, a bochecha, a pilha gigante atravessada nas costas, o salgadinho no cinto e o joystick no fio."""
    skin, blush, hair, orange = lp.rgb(166, 108, 74), lp.rgb(204, 116, 88), lp.rgb(48, 34, 36), lp.rgb(255, 128, 36)
    m.hat |= {"HeadGorro2", "HeadLuz2"}
    # o gorro de lã, redondo, com a barra dobrada abraçando a testa, e a antena que ficou torta
    line = (47, 51, 62, 80, 86)

    def beanie(bm):
        turns = [360 * k / 12 for k in range(12)]
        rows = [[bm.verts.new(skull(t, (around(line, t) + a) * k, g)) for t in turns] for a, k, g in ((-20, 0.52, 0.19), (-20, 1, 0.12), (-17, 1, 0.18), (1, 1, 0.16), (6, 1, -0.02))]
        top = bm.verts.new(skull(0, 0, 0.24))
        for i in range(12):
            j = (i + 1) % 12
            bm.faces.new((top, rows[0][i], rows[0][j]))
            for a, b in zip(rows, rows[1:]):
                bm.faces.new((a[i], b[i], b[j], a[j]))
    add_open(m, "HeadGorro", TEAL, beanie, middle=(0, HEAD_Y, 0))
    tip = [Vector((0.1, HEAD_Y + 0.92, 0.05)), Vector((0.16, HEAD_Y + 1.36, 0.05)), Vector((0.36, HEAD_Y + 1.74, 0.08))]
    m.sweep("HeadGorro", TEAL, tip, 0.05, segments=3)
    m.sphere("HeadLuz", LIME, 0.18, tuple(tip[-1]), segments=6, rings=4)
    # por baixo do gorro, careca com um cachinho; e o cavanhaque
    m.tube("HeadCabelo", hair, [skull(0, 4, 0.0), Vector((0.06, HEAD_Y + 0.96, -0.06)), Vector((-0.06, HEAD_Y + 1.02, -0.02))], [0.06, 0.05, 0.02], segments=4, cap_rings=1)
    patch(m, "HeadCabelo", hair, oval(0, -0.7, 0.16, 0.08, 7), 0.09, rings=1)
    # a bochecha, a pálpebra de sono e o sorrisão
    for s in (-1, 1):
        on = dome(s * 0.235, 0.09, 0.2, 0.235, 0.17)
        lid(m, "HeadBochecha", blush, s * 0.235, 0.09, 0.2, 0.235, on, 0.5, slant=-0.05, n=7)
        patch(m, "HeadBochecha", blush, oval(s * 0.47, -0.25, 0.2, 0.17, 8), 0.14)
    Ladroes.wink(m, skin, 0.235, 0.09, 0.2, 0.235, on)
    m.sphere("HeadBochecha", blush, 0.17, (0, HEAD_Y - 0.14, -0.74), scale=(1.15, 0.9, 0.9), segments=6, rings=4)
    brows(m, hair, [(0.12, 0.43), (0.27, 0.46), (0.42, 0.42)], [(0.08, 0.27), (0.25, 0.35), (0.44, 0.42)], 0.075, 0.12)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.45, 0.2, 0.05, 0.13, 7), 0.05, rings=1, edge=-0.01)
    # a jaqueta e a pilha, que aparece por cima do ombro esquerdo e do lado do quadril
    body = who.loft(BELLY)
    jacket(m, body, 2.16, (3.32, 0.52, 0.44), (2.86, 0.42), 1.25)
    where = lp.place((0.0, 2.72, 1.3), (0, 0, 38))
    m.add("TorsoPilha", TEAL, lp.shape_lathe, where, profile=[(0.0, -1.5), (0.6, -1.5), (0.64, -1.42), (0.64, 1.06)], segments=9)
    m.add("TorsoTampa", SILVER, lp.shape_lathe, where, profile=[(0.6, 1.0), (0.67, 1.0), (0.67, 1.5), (0.58, 1.58), (0.26, 1.58), (0.26, 1.8), (0.0, 1.8)], segments=9)

    def side(x, y, g=0.0, front=1):
        a = x / 0.64
        return where @ Vector((0.64 * math.sin(a) + g * math.sin(a), y, front * (0.64 + g) * math.cos(a)))
    for k in range(3):  # a luzinha da carga
        patch(m, "TorsoLimao", LIME, oval(0, -0.9 + 0.5 * k, 0.3, 0.17, 6, square=3), 0.05, where=side, rings=1, edge=-0.06, middle=tuple(where @ Vector((0, -0.9 + 0.5 * k, 0))))
    for s in (-1, 1):  # as alças
        path = [(body.point(s * t, y), (body.point(s * t, y, 0.1) - body.point(s * t, y)).normalized() + UP * lean, Vector((1, 0, 0))) for t, y, lean in ((44, 2.26, 0), (40, 2.57, 0), (37, 2.92, 0.1), (36, 3.26, 1))]
        path += [(Vector((s * 0.6, 3.36, 0.1)), UP, Vector((1, 0, 0))), (Vector((s * 0.6, 3.2, 0.62)), UP, Vector((1, 0, 0)))]
        hem(m, "TorsoTampa", SILVER, path, [(-0.02, -0.11), (0.07, 0.0), (-0.02, 0.11)], closed=False, middle=(s * 0.5, 2.5, 0.2))
    for s in (-1, 1):
        sneaker(m, who, s, WHITE, LIME_FLAT, 0.4, 0.46, -1.02, 0.78, around_it=8)
    # o pacote de salgadinho, aberto e preso no cinto
    at = lp.place((-1.0, 1.84, -0.24), (0, 24, 6))  # do lado do quadril: na frente a coxa entraria nele a cada passo
    m.add("HipPacote", orange, Loft([(-0.4, 0.19, 0.17), (0.24, 0.29, 0.25)], 5).shape, at, segments=8)
    for dx, dz, turn, tilt in ((-0.13, -0.08, 24, 0), (0.12, -0.05, -20, 0), (0.0, 0.1, 6, 70)):
        m.add("HipBatata", lp.rgb(255, 214, 84), lp.shape_prism, at @ lp.place((dx, 0.3, dz), (0, tilt, turn)), outline=[(-0.16, -0.12), (0.16, -0.12), (0, 0.22)], depth=0.05, plane="XY")
    # o joystick no fio, que pende da mão
    pad = NaMao(m, who, turn=(180, 0, 0))
    pad.tube("Controle", WHITE, [(0, -0.12, 0), (0.05, 0.24, 0.02), (-0.04, 0.5, 0), (0, 0.78, 0)], [0.07, 0.05, 0.05, 0.05], 4)
    half = [(0.34, 0.68), (0.58, 0.8), (0.68, 1.1), (0.62, 1.52), (0.44, 1.56), (0.3, 1.24)]
    pad.add("Controle", WHITE, lp.shape_slab, outline=[(0, 0.72)] + half + [(0, 1.18)] + [(-u, v) for u, v in half[::-1]], depth=0.38, plane="XY", bevel=0.1, segments=1)
    for f in (-1, 1):
        def flat(u, v, g=0.0, f=f):
            return (u, v, f * (0.19 + g))
        pad.patch("Luz", LIME, plus(-0.34, 1.0, 0.15, 0.055), 0.05, flat, middle=(-0.34, 1.0, 0))
        for u, v in ((0.42, 0.92), (0.28, 1.08)):
            pad.patch("Luz", LIME, oval(u, v, 0.075, 0.075, 6), 0.05, flat, middle=(u, v, 0))


def bugada(m, who):
    """A pequena: o cabelo turquesa com os dois coques de orelha de robô, os óculos redondos, a jaqueta arrastando, as rodinhas no tênis e o pau de selfie."""
    skin, blush, hair, frame, purple = lp.rgb(238, 182, 142), lp.rgb(255, 138, 124), lp.rgb(52, 204, 204), lp.rgb(255, 92, 168), JACKET
    m.hat |= {"HeadCoque3", "HeadElastico3", "HeadOculos3"}
    line = (44, 54, 92, 118, 124)
    shell(m, "HeadCabelo", hair, line, 0.1, segments=14, rows=3, top=0.04, wave=lambda t, v: 0.025 * math.cos(math.radians(t * 7)) * v)
    for s in (-1, 1):
        lock(m, "HeadCabelo", hair, [skull(s * 74, 62, 0.06), skull(s * 72, 96, 0.13), skull(s * 66, 126, 0.12)], [0.16, 0.17, 0.05], 4)
        # os coques: redondos, com a argola acesa no pé
        p, out = skull(s * 96, 44, 0.12), Vector((s * 0.78, 0.62, 0.06)).normalized()
        c = p + out * 0.38
        m.sphere("HeadCoque", hair, 0.44, tuple(c), (0, 0, -s * 52), scale=(1.0, 0.86, 1.0), segments=8, rings=5)
        m.torus("HeadElastico", LIME, 0.25, 0.075, tuple(p + out * 0.06), (0, 0, -s * 52), segments=7, tube_segments=3)
        ring(m, "HeadOculos", frame, s * 0.262, 0.09, 0.262, 0.285, 0.13, 0.042, 9)
        m.sweep("HeadOculos", frame, [face(s * 0.51, 0.12, 0.12), Vector((s * 0.78, HEAD_Y + 0.1, -0.12))], 0.035, segments=3)
        patch(m, "HeadBochecha", blush, oval(s * 0.46, -0.27, 0.13, 0.09, 7), 0.03, rings=1)
    on = dome(0.235, 0.09, 0.2, 0.235, 0.17)
    Ladroes.wink(m, skin, 0.235, 0.09, 0.2, 0.235, on)
    brows(m, hair_dark(hair), [(0.14, 0.45), (0.25, 0.5), (0.36, 0.46)], [(0.08, 0.34), (0.24, 0.42), (0.4, 0.52)], 0.06, 0.14)
    patch(m, "HeadBoca", MOUTH, smile(0.03, -0.42, 0.17, 0.07, 0.13, 7), 0.03, rings=1, edge=-0.01)
    # a jaqueta grande demais: o corpo dela é a jaqueta, que vai até o chão
    body = who.loft(TORSO)
    jacket(m, body, 1.8, (2.72, 0.38, 0.34), (2.28, 0.28), 0.95, waist=False)
    skirt = Loft([(0.2, 1.0, 1.02, 0, 0.18), (0.7, 0.88, 0.86, 0, 0.13), (1.3, 0.72, 0.62, 0, 0.05), (1.86, 0.58, 0.44, 0, 0)], 2.2)
    turns = [94 + 172 * i / 8 for i in range(9)]  # aberta do lado para a frente: por ali passa a perna de patinadora
    striped(Pano(m), "HipJaqueta", [purple] * 8, [[skirt.point(t, y + (0.1 if y < 0.4 else 0) * abs(math.sin(math.radians(t * 2)))) for t in turns] for y in (0.2, 0.7, 1.3, 1.86)], 0.06, (0, 0.05))
    edge = [(skirt.point(t, 0.26 + 0.1 * abs(math.sin(math.radians(t * 2)))), (skirt.point(t, 0.3, 0.1) - skirt.point(t, 0.3)).normalized(), UP) for t in turns]
    hem(m, "HipLimao", LIME, edge, [(-0.01, -0.06), (0.05, 0.0), (-0.01, 0.06)], closed=False, middle=(0, 0.3, 0.1))
    for s in (-1, 1):
        sneaker(m, who, s, WHITE, LIME_FLAT, 0.29, 0.38, -0.8, 0.66, wheels=True, around_it=8)
    # o pau de selfie, com o celular de orelhinha aceso na ponta
    stick = NaMao(m, who, turn=(-90, -45, 0))
    stick.tube("Pau", frame, [(0, -0.3, 0), (0, 0.4, 0)], [0.1, 0.09], 6)
    stick.tube("Pau", frame, [(0, 0.3, 0), (0, 1.7, 0)], [0.05, 0.045], 4)
    stick.add("Pau", frame, lp.shape_box, (0, 2.08, 0), size=(0.72, 1.12, 0.16), bevel=0.06)
    for s in (-1, 1):
        stick.add("Pau", frame, lp.shape_cylinder, (s * 0.22, 2.72, 0), length=0.24, radius=0.13, radius2=0.02, segments=5)
    for f in (-1, 1):
        stick.patch("Tela", lp.rgb(120, 236, 255), oval(0, 2.08, 0.29, 0.47, 8, square=5), 0.02, lambda u, v, g=0.0, f=f: (u, v, f * (0.08 + g)), 0.01, (0, 2.08, 0))


JACKET = lp.rgb(84, 52, 150)


def hair_dark(color):
    return lp.rgb(*(int(0.62 * c) for c in color))


# ---------------------------------------------------------------------------
# o trio de mordomos
# ---------------------------------------------------------------------------

def moved(m, matrix, draw):
    """Desenha num rascunho e cola em m com o giro e o tamanho de `matrix` (a peruca que não cabe)."""
    rough = Turma(m.name, m.people)
    rough.mark, rough.hat = m.mark, m.hat
    draw(rough)
    for g in rough.groups.values():
        lp.bmesh.ops.transform(g["bm"], matrix=matrix, verts=g["bm"].verts)
        mesh = lp.bpy.data.meshes.new("rascunho")
        g["bm"].to_mesh(mesh)
        m.join(g["label"].removesuffix(m.mark), g["color"], g["material"], mesh)


def wig(m, ribbon=None, line=(36, 47, 72, 104, 116), grow=0.15, top=0.12, rolls=3, tail=0.95, segments=12, around_it=7):
    """A peruca de palácio: o topete, os rolos em cima da orelha e o rabicho com o laço (ribbon = o rótulo e a cor dele)."""
    def wave(t, v):
        ahead = abs((t + 180) % 360 - 180)
        return 0.16 * math.exp(-(ahead / 52) ** 2) * (0.35 + 0.65 * v) + 0.035 * math.cos(math.radians(t * 6)) * v
    shell(m, "HeadPeruca", WIG, line, grow, segments=segments, rows=3, top=top, wave=wave)
    for s in (-1, 1):
        for k in range(rolls):
            r = 0.225 - 0.02 * k
            p = skull(s * (80 + 6 * k), 58 + 27 * k, 0.15 - 0.02 * k)
            bun(m, "HeadPeruca", WIG, 0.74 - 0.08 * k, r, tuple(p), (90, 0, 0), segments=around_it, soft=0.72)
    if tail:
        knot = Vector((0, HEAD_Y - 0.36, 0.84))
        m.tube("HeadPeruca", WIG, [knot + Vector((0, 0.1, -0.16)), knot + Vector((0, -0.34 * tail, 0.16)), knot + Vector((0, -tail, 0.04))], [0.15, 0.18, 0.05], segments=5, cap_rings=1)
        for s in (-1, 1):
            c = knot + Vector((s * 0.36, 0.05, 0.12))
            cone(m, *ribbon, [c + Vector(v) for v in ((0, 0.19, 0), (0, 0, 0.1), (0, -0.19, 0), (0, 0, -0.1))][::s], knot + Vector((0, 0, 0.12)))


def hugging(body, side):
    """A beirada [(x, y)] com um ponto a mais em cada altura em que o peito faz curva: ali o pano reto passaria por dentro da casaca."""
    out = [side[0]]
    for (x0, y0), (x1, y1) in zip(side, side[1:]):
        for y in sorted((r[0] for r in body.rings if y1 + 0.05 < r[0] < y0 - 0.05), reverse=True):
            k = (y0 - y) / (y0 - y1)
            x = x0 + (x1 - x0) * k
            if any(body.face(x0 * u, y0).z * (1 - k) + body.face(x1 * u, y1).z * k - body.face(x * u, y).z > 0.02 for u in (0, 1)):
                out.append((x, y))
        out.append((x1, y1))
    return out


def front(m, label, body, side):
    """O pano creme da frente, colado no peito: side = a beirada direita [(x, y)] de cima para baixo."""
    def shape(bm):
        rows = [[bm.verts.new(body.face(x * k, y + (0.06 * (1 - abs(k)) if y == side[-1][1] else 0), 0.028)) for k in (-1, -0.5, 0, 0.5, 1)] for x, y in side]
        for a, b in zip(rows, rows[1:]):
            for i in range(4):
                bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    add_open(m, label, CREAM, shape, middle=(0, side[1][1], 0))


def livery(m, body, low, neck, wide, top):
    """A libré: o colete creme com a ponta embaixo, o babado do pescoço, o galão dourado dos dois lados e os botões. wide = meia largura do colete em cima e embaixo."""
    y0, y1 = low, top
    side = hugging(body, [(wide[0], y1), (wide[0] * 1.15, y0 + 0.62 * (y1 - y0)), (wide[1], y0 + 0.24 * (y1 - y0)), (wide[1] * 0.55, y0)])
    front(m, "TorsoColete", body, side)
    for s in (-1, 1):
        m.sweep("TorsoGalao", GOLD, [body.face(s * x, y, 0.02) for x, y in side] + [body.face(0, y0 + 0.06, 0.03)], 0.042, segments=3)
    for k in range(3):
        patch(m, "TorsoGalao", GOLD, oval(0, y0 + (0.2 + 0.19 * k) * (y1 - y0), 0.055, 0.055, 5), 0.075, where=body.face, rings=1, edge=0.03, middle=(0, (y0 + y1) / 2, 0))
    # a gola alta e o babado de renda
    collar = []
    for i in range(8):
        a = math.radians(40 + 280 * i / 7)
        collar.append((Vector((neck[1] * math.sin(a), neck[0], -neck[2] * math.cos(a) + 0.02)), Vector((math.sin(a), 0, -math.cos(a))), UP))
    hem(m, "TorsoGalao", GOLD, collar, [(0.03, -0.15), (0.1, 0.12), (-0.03, 0.12)], closed=False)
    for k, (w, h) in enumerate(((0.2, 0.16), (0.27, 0.36))):  # dois andares, com a barra recortada
        y, z = neck[0] - 0.02 - 0.13 * k, body.face(0, neck[0] - 0.3 - 0.16 * k, 0.1).z

        def frill(bm, w=w, h=h, y=y, z=z):
            up = [bm.verts.new(body.face(x * w * 0.5, y + 0.06, 0.02)) for x in (-1, 0, 1)]
            down = [bm.verts.new((w * x, y - h + (0.07 if i % 2 else 0), z - (0.02 if i % 2 else 0.1))) for i, x in enumerate((-1, -0.5, 0, 0.5, 1))]
            for t in ((up[0], up[1], down[2], down[1]), (up[0], down[1], down[0]), (up[1], up[2], down[3], down[2]), (up[2], down[4], down[3])):
                bm.faces.new(t[::-1])
        add_open(m, "TorsoColete", CREAM, frill, middle=(0, y, 0))


def tails(m, skirt, sides, bottom, top, rim=GOLD):
    """As abas da casaca: um pano solto de cada lado, da cintura (top) até a barra: bottom(volta) = a altura dela. sides = as voltas (graus) de um lado, da frente para trás."""
    for s in (-1, 1):
        turns = [s * t for t in sides][::s]
        rows = [[skirt.point(t, top + (bottom(abs(t)) - top) * k) for t in turns] for k in (1.0, 0.5, 0.0)]
        striped(Pano(m), "HipCasaca", [WINE] * (len(turns) - 1), rows, 0.06, (0, 0.05))
        m.sweep("HipGalao", rim, [skirt.point(t, bottom(abs(t)) + 0.05, 0.02) for t in turns], 0.05, segments=3)


def buckles(m, who):
    """A fivela dourada, deitada no peito do pé."""
    for s in (-1, 1):
        at = lp.place(tuple(who.at(s * 0.39, 0.415, -0.3)), (-38, 0, 0))
        m.loop("FootRFivela" if s > 0 else "FootLFivela", GOLD, [at @ Vector((0.135 * a, 0, 0.1 * b)) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))], 0.045, normal=tuple(at.to_3x3() @ UP), segments=3)


def jarbas(m, who):
    """O comprido: a careca lustrosa por baixo da peruca, o nariz lá em cima, o monóculo, a sobrancelha de "francamente" e a bandeja com a taça."""
    shade, grey = lp.rgb(240, 178, 150), lp.rgb(96, 90, 104)
    m.hat |= {"HeadPeruca1", "HeadOuro1"}
    wig(m, ("HeadOuro", GOLD))
    for s in (-1, 1):
        on = dome(s * 0.225, 0.09, 0.19, 0.25, 0.16)
        lid(m, "HeadNariz", shade, s * 0.225, 0.09, 0.19, 0.25, on, 0.3 if s > 0 else 0.62, slant=-0.03, n=7)
    Ladroes.wink(m, lp.rgb(247, 208, 182), 0.225, 0.09, 0.19, 0.25, on)
    m.sphere("HeadNariz", shade, 0.16, (0, HEAD_Y - 0.1, -0.92), (26, 0, 0), scale=(0.8, 0.8, 1.95), segments=6, rings=4)
    brows(m, grey, {1: [(0.07, 0.42), (0.25, 0.6), (0.46, 0.47)], -1: [(0.08, 0.41), (0.25, 0.44), (0.44, 0.36)]}, [(0.05, 0.27), (0.24, 0.39), (0.46, 0.47)], 0.06, 0.12)
    # o monóculo, com a correntinha
    ring(m, "HeadOuro", GOLD, -0.235, 0.08, 0.255, 0.3, 0.17, 0.045, 9)
    m.sweep("HeadOuro", GOLD, [face(-0.42, -0.12, 0.17), face(-0.52, -0.36, 0.16), face(-0.4, -0.62, 0.12)], 0.028, segments=3)
    for s in (-1, 1):  # o bigodinho de pontas viradas
        m.tube("HeadBigode", grey, [face(s * 0.03, -0.3, 0.07), face(s * 0.2, -0.33, 0.08), face(s * 0.36, -0.25, 0.09), face(s * 0.4, -0.12, 0.1)], [0.045, 0.05, 0.035, 0.012], segments=4, cap_rings=1)
    patch(m, "HeadBoca", MOUTH, oval(0.02, -0.49, 0.12, 0.055, 7), 0.03, rings=1, edge=-0.01)
    body = who.loft(TORSO)
    livery(m, body, 2.74, (4.18, 0.36, 0.33), (0.2, 0.36), 3.98)
    skirt = Loft([(1.0, 0.86, 0.86, 0, 0.2), (1.8, 0.7, 0.66, 0, 0.1), (2.5, 0.575, 0.44, 0, 0.01, 2.5), (2.7, 0.5, 0.375, 0, 0, 2.5), (2.86, 0.43, 0.31, 0, 0, 2.5)], 2.2)
    tails(m, skirt, (72, 98, 126, 152, 177), lambda t: 2.3 - 1.42 * smooth01((t - 66) / 88) + 0.12 * smooth01((t - 160) / 20), 2.86)
    buckles(m, who)
    # a bandeja, na ponta dos dedos, e a taça grudada nela
    tray = NaMao(m, who, (1, 1.42, 0), (180, 0, 0))
    tray.add("Bandeja", SILVER, lp.shape_lathe, profile=[(0, -0.02), (0.6, -0.02), (0.78, 0.1), (0.74, 0.13), (0.58, 0.05), (0, 0.05)], segments=12)
    tray.add("Taca", lp.rgb(214, 236, 246), lp.shape_lathe, (0.12, 0.05, -0.08), profile=[(0.17, 0), (0.04, 0.05), (0.035, 0.3), (0.17, 0.44), (0.19, 0.66)], segments=7)
    tray.add("Vinho", lp.rgb(196, 40, 78), lp.shape_lathe, (0.12, 0.05, -0.08), profile=[(0.19, 0.66), (0.195, 0.72), (0, 0.72)], segments=7)


def smooth01(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def armario(m, who):
    """O largo: o ombro de dois metros, a cabecinha com o queixo de tijolo, a peruca que não cabe, a casaca rasgando nas costas e o castiçal."""
    skin, shade, ink = lp.rgb(122, 80, 58), lp.rgb(146, 98, 72), lp.rgb(48, 36, 42)
    m.hat |= {"HeadPeruca2", "HeadLaco2"}
    # a peruca é de outra pessoa: pequena e torta, no alto da careca
    fit = lp.place((0.1, HEAD_Y + 0.42, 0.02), (4, 0, -13)) @ Matrix.Scale(0.76, 4) @ Matrix.Translation((0, -HEAD_Y, 0))
    moved(m, fit, lambda r: wig(r, ("HeadLaco", INK), line=(58, 60, 74, 88, 92), rolls=2, tail=0.8, segments=10))
    for s in (-1, 1):
        on = dome(s * 0.225, 0.09, 0.19, 0.25, 0.16)
        lid(m, "HeadQueixo", shade, s * 0.225, 0.09, 0.19, 0.25, on, 0.5, slant=0.05, n=7)
    Ladroes.wink(m, skin, 0.225, 0.09, 0.19, 0.25, on)
    # o queixo de tijolo, o nariz amassado e um dente só, de baixo para cima
    m.box("HeadQueixo", shade, (1.06, 0.5, 0.62), (0, HEAD_Y - 0.62, -0.44), (6, 0, 0), bevel=0.15)
    m.sphere("HeadQueixo", shade, 0.17, (0.02, HEAD_Y - 0.13, -0.78), scale=(1.25, 0.85, 0.8), segments=6, rings=4)
    brows(m, ink, [(0.44, 0.38), (0.24, 0.43), (0, 0.39)], [(0.46, 0.5), (0.24, 0.37), (0, 0.25)], 0.085, 0.12, segments=5)
    jaw = lp.place((0, HEAD_Y - 0.62, -0.44), (6, 0, 0))

    def front(x, y, g=0.0):
        return jaw @ Vector((x, y, -0.31 - g))
    patch(m, "HeadBoca", MOUTH, [(x, y) for x, y in ((0.3, 0.08), (0.28, 0.17), (0, 0.19), (-0.28, 0.17), (-0.3, 0.08), (0, 0.1))], 0.025, where=front, rings=1, edge=-0.01, middle=tuple(jaw @ Vector((0, 0.1, 0))))
    patch(m, "HeadDente", TEETH, [(0.2, 0.06), (0.19, 0.2), (0.08, 0.2), (0.07, 0.06)], 0.05, where=front, rings=1, edge=0.0, middle=tuple(jaw @ Vector((0.1, 0.1, 0))))
    # o tronco em V, as ombreiras e a gravata
    body = who.loft(Loft([(2.05, 0.5, 0.4, 0, 0), (2.4, 0.6, 0.47, 0, 0), (2.8, 0.8, 0.54, 0, -0.02), (3.14, 0.98, 0.56, 0, 0), (3.36, 0.84, 0.46, 0, 0), (3.5, 0.4, 0.32, 0, 0)]))
    m.add("TorsoCasaca", WINE, body.shape, segments=12)
    livery(m, body, 2.5, (3.86, 0.44, 0.4), (0.3, 0.42), 3.72)
    for s in (-1, 1):  # as ombreiras, com a franja dourada
        side = lp.place(tuple(who.at(s * 1.0, 3.2, 0)), (0, 0, -s * 24))
        m.add("TorsoGalao", GOLD, lp.shape_lathe, side, profile=[(0.44, -0.12), (0.5, 0.02), (0.36, 0.2), (0, 0.27)], segments=8)
    # o rasgão nas costas: a camisa aparecendo, e dois pontos de costura que não adiantaram
    tear = [(3.72, 0.02, 0.0), (3.5, 0.2, -0.13), (3.32, 0.07, -0.24), (3.1, 0.27, -0.1), (2.9, 0.1, -0.29), (2.72, 0.2, -0.08), (2.4, 0.0, -0.02)]

    def hole(bm):
        rows = [[bm.verts.new(body.face(-(b + (a - b) * k), y, 0.03, 1)) for k in (0, 0.5, 1)] for y, a, b in tear]
        for a, b in zip(rows, rows[1:]):
            for i in range(2):
                bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    add_open(m, "TorsoColete", CREAM, hole, middle=(0, 3.0, 0))
    for y in (2.82, 3.36):
        m.sweep("TorsoGalao", GOLD, [body.face(-0.34, y - 0.06, 0.04, 1), body.face(0.34, y + 0.06, 0.04, 1)], 0.032, segments=3)
    skirt = Loft([(1.1, 1.0, 0.84, 0, 0.16), (1.7, 0.92, 0.76, 0, 0.08), (2.24, 0.93, 0.66, 0, 0.01, 2.6), (2.5, 0.8, 0.59, 0, 0, 2.6), (2.76, 0.68, 0.5, 0, 0, 2.6)], 2.3)
    tails(m, skirt, (80, 112, 146, 176), lambda t: 1.9 - 0.72 * smooth01((t - 74) / 80), 2.76)
    buckles(m, who)
    # o castiçal de três velas
    lamp = NaMao(m, who)
    lamp.tube("Castical", GOLD, [(0, -0.42, 0), (0, -0.3, 0), (0, 1.16, 0)], [0.17, 0.09, 0.1], 6)
    lamp.tube("Castical", GOLD, [(-0.62, 1.3, 0), (-0.52, 1.0, 0), (0, 0.84, 0), (0.52, 1.0, 0), (0.62, 1.3, 0)], [0.06, 0.07, 0.09, 0.07, 0.06], 5)
    for x, y in ((-0.62, 1.3), (0, 1.3), (0.62, 1.3)):
        lamp.add("Castical", GOLD, lp.shape_lathe, (x, y, 0), profile=[(0.07, -0.12), (0.2, 0.0), (0, 0.02)], segments=6)
        lamp.add("Vela", CREAM, lp.shape_cylinder, (x, y + 0.27, 0), length=0.52, radius=0.115, segments=6)
        lamp.add("Chama", FLAME, lp.shape_lathe, (x, y + 0.53, 0), profile=[(0, 0), (0.1, 0.14), (0, 0.4)], segments=5)


FLAME, ROSE = lp.rgb(255, 176, 60), lp.rgb(250, 146, 176)


def duquesa(m, who):
    """A pequena pomposa: a saia-balão da casaca, a peruca mais alta que ela com uma joia espetada, a pinta, o colar de pedrona e a sombrinha fechada."""
    skin, rouge, ink, gem = lp.rgb(244, 200, 172), lp.rgb(240, 112, 128), lp.rgb(58, 40, 52), lp.rgb(64, 190, 236)
    m.hat |= {"HeadPeruca3", "HeadJoia3", "HeadOuro3"}
    wig(m, line=(34, 46, 76, 112, 122), rolls=2, tail=0, segments=11, around_it=6)
    # os três andares da peruca, cada um para um lado, e a joia
    for y, x, r, h in ((0.92, 0.02, 0.62, 0.62), (1.42, -0.05, 0.5, 0.56), (1.86, 0.05, 0.36, 0.46)):
        m.lathe("HeadPeruca", WIG, [(0.0, -h * 0.55), (r * 0.8, -h * 0.4), (r, 0), (r * 0.72, h * 0.42), (0, h * 0.56)], (x, HEAD_Y + y, 0.1), (0, 0, -14 * x), segments=8)
    for s in (-1, 1):  # o cacho comprido, que balança atrás do ombro
        lock(m, "HeadPeruca", WIG, [skull(s * 128, 96, 0.1), skull(s * 128, 122, 0.3), Vector((s * 0.5, HEAD_Y - 1.2, 0.6))], [0.14, 0.2, 0.15], 5)
    pin = lp.place((0.26, HEAD_Y + 1.36, -0.42), (74, 0, -18))
    m.add("HeadJoia", gem, lp.shape_lathe, pin, profile=[(0, -0.2), (0.24, 0.0), (0.15, 0.12), (0, 0.12)], segments=7)
    m.add("HeadOuro", GOLD, lp.shape_lathe, pin, profile=[(0.24, -0.06), (0.3, 0.0), (0.24, 0.05)], segments=7)
    # a cara: a pálpebra rosa, o cílio, o ruge, a pinta e a boquinha
    for s in (-1, 1):
        on = dome(s * 0.225, 0.09, 0.19, 0.25, 0.16)
        lid(m, "HeadRuge", rouge, s * 0.225, 0.09, 0.19, 0.25, on, 0.42, slant=-0.05, n=7)
        for x, y, u, v in ((0.38, 0.22, 0.53, 0.33), (0.41, 0.12, 0.57, 0.17)):
            cone(m, "HeadPinta", ink, [face(s * x, y - 0.05, 0.13), face(s * x, y + 0.05, 0.13), face(s * (x - 0.05), y, 0.2)][::s], face(s * u, v, 0.16))
        patch(m, "HeadRuge", rouge, oval(s * 0.45, -0.24, 0.13, 0.12, 8), 0.03, rings=1)
    Ladroes.wink(m, skin, 0.225, 0.09, 0.19, 0.25, on)
    patch(m, "HeadPinta", ink, oval(-0.27, -0.44, 0.042, 0.042, 6), 0.03, rings=1, edge=0.0)
    brows(m, ink, [(0.09, 0.5), (0.26, 0.6), (0.45, 0.46)], [(0.06, 0.3), (0.24, 0.42), (0.44, 0.54)], 0.05, 0.12)
    patch(m, "HeadBoca", lp.rgb(206, 34, 66), [(0, -0.4), (0.07, -0.36), (0.14, -0.41), (0.08, -0.49), (0, -0.53), (-0.08, -0.49), (-0.14, -0.41), (-0.07, -0.36)], 0.05, rings=1, edge=0.0)
    body = who.loft(TORSO)
    # a gola de renda aberta, o colar de pedrona e o galão
    ruff = []
    for i in range(10):
        a = math.radians(42 + 276 * i / 9)
        ruff.append((Vector((0.36 * math.sin(a), 2.8, -0.33 * math.cos(a) + 0.02)), Vector((math.sin(a), 0.1, -math.cos(a))).normalized() * (0.02 if i in (0, 9) else 1), UP))
    hem(m, "TorsoRenda", CREAM, ruff, [(0.0, -0.1), (0.3, 0.08), (0.34, 0.22), (0.0, 0.1)], closed=False)
    side = [(0.16, 2.74), (0.26, 2.4), (0.3, 2.1), (0.12, 1.82)]
    front(m, "TorsoRenda", body, side)
    for s in (-1, 1):
        m.sweep("TorsoGalao", GOLD, [body.face(s * x, y, 0.02) for x, y in side], 0.04, segments=3)
    for x, y, r in ((-0.27, 2.62, 0.075), (-0.16, 2.5, 0.09), (0, 2.42, 0.14), (0.16, 2.5, 0.09), (0.27, 2.62, 0.075)):
        m.sphere("TorsoColar", gem, r * 1.15, tuple(body.face(x, y, 0.05)), (0, 0, 45), segments=4 if r < 0.1 else 6, rings=2 if r < 0.1 else 3)
    # a saia-balão, repartida na frente, a anágua e a barra dourada
    ball = Loft([(0.62, 0.86, 0.84, 0, 0.06), (0.9, 1.08, 1.04, 0, 0.08), (1.3, 1.06, 1.0, 0, 0.08), (1.66, 0.8, 0.74, 0, 0.04), (1.9, 0.52, 0.42, 0, 0)], 2.1)
    turns = [30 + 300 * i / 9 for i in range(10)]
    striped(Pano(m), "HipSaia", [WINE] * 9, [[ball.point(t, y) for t in turns] for y in (0.62, 0.9, 1.3, 1.66, 1.9)], 0.06, (0, 0.06))
    edge = [ball.point(30, 1.84, 0.02), ball.point(30, 1.3, 0.03), ball.point(30, 0.9, 0.03)] + [ball.point(t, 0.64, 0.03) for t in turns] + [ball.point(330, 0.9, 0.03), ball.point(330, 1.3, 0.03), ball.point(330, 1.84, 0.02)]
    m.sweep("HipGalao", GOLD, edge, 0.05, segments=3)
    petti = Loft([(0.46, 0.8, 0.78, 0, 0.04), (0.66, 0.8, 0.79, 0, 0.05), (0.9, 0.98, 0.95, 0, 0.07), (1.3, 0.96, 0.91, 0, 0.07), (1.66, 0.71, 0.66, 0, 0.03), (1.88, 0.47, 0.38, 0, 0)], 2.1)

    def frilly(bm):  # o babado da barra dá a volta; para cima só o pano da frente, tão redondo quanto a saia: é ali dentro que o joelho sobe
        made = {}

        def v(i, y):
            if (i % 12, y) not in made:
                made[i % 12, y] = bm.verts.new(petti.point(30 * i, y + (0.09 if i % 2 and y < 0.6 else 0)))
            return made[i % 12, y]
        ys = [r[0] for r in petti.rings]
        for low, high in zip(ys, ys[1:]):
            for i in range(-6, 6) if low < 0.6 else range(-2, 2):
                bm.faces.new((v(i, low), v(i, high), v(i + 1, high), v(i + 1, low)))
    add_open(m, "HipAnagua", CREAM, frilly, middle=(0, 1.0, 0.06))
    buckles(m, who)
    # a sombrinha fechada
    stick = NaMao(m, who)
    stick.tube("Cabo", GOLD, [(0.36, -0.14, 0), (0.34, -0.32, 0), (0.16, -0.38, 0), (0, -0.24, 0), (0, 0.3, 0)], [0.05, 0.06, 0.06, 0.05, 0.05], 5)  # o gancho sai do lado do punho

    def folds(bm):  # as pregas do pano enrolado, o babado da barra e a fita que amarra
        rows = [[bm.verts.new((r * (1 if i % 2 else 0.62) * math.sin(math.pi * i / 6), y, r * (1 if i % 2 else 0.62) * math.cos(math.pi * i / 6))) for i in range(12)]
                for r, y in ((0.33, 0.26), (0.17, 0.52), (0.29, 0.72), (0.06, 1.62))]
        for a, b in zip(rows, rows[1:]):
            for i in range(12):
                bm.faces.new((a[i], a[(i + 1) % 12], b[(i + 1) % 12], b[i]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
    stick.add("Sombrinha", ROSE, folds)
    stick.add("Cabo", GOLD, lp.shape_cylinder, (0, 1.76, 0), length=0.3, radius=0.045, radius2=0.01, segments=5)


def gamers():
    m = Turma("EliGamer", ("Eletronicos1", "Eletronicos2", "Eletronicos3"))
    eyes(m, 0.235, 0.09, 0.2, 0.235, 0.17, (0.195, 0.05, 0.088, 0.108))  # um tiquinho vesgos, de tanto jogar
    return m.dress(pixel, bateria, bugada)


def mordomos():
    m = Turma("EliMordomo", ("Joalheria1", "Joalheria2", "Joalheria3"))
    eyes(m, 0.225, 0.09, 0.19, 0.25, 0.16, (0.205, 0.035, 0.084, 0.108))
    return m.dress(jarbas, armario, duquesa)


def build():
    return [gamers(), mordomos()]


if __name__ == "__main__":
    lp.run(build)
