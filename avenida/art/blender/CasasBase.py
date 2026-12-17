"""Casas das bases (fase 3, Task 16, spec A.6b): Casa1 (Barraco), Casa2 (Casa de Madeira), Casa3 (Casa de Tijolo) e Casa4
(Sobrado), com o interior completo, no lugar da casa em blocos do PlotBuilder de cada nível. A planta vem do
Shared/HouseLayout.luau (a mesma que o PlotBuilder usa para as Hitbox dos móveis), exportada pelo Lune
(houselayout.luau) junto com a casa em blocos montada pelo PlotBuilder de verdade.

Frame do modelo (a peça Pivot na origem): a âncora Door do terreno, no chão; X = tangente, +Z = a frente (o portão), a casa
fica toda em -Z. No jogo a casa em blocos continua lá, quase invisível e colidindo; por isso o modelo a embrulha: as paredes
0,05 mais grossas para fora e para dentro, o piso 0,02 acima, o forro 0,05 abaixo do teto, o telhado por cima do de blocos.
O vão da porta (a Porta, que gira na invasão, continua peça do jogo), as travas do lado de fora e o cofre ficam livres
(HouseLayout.Clear).
  - casca: paredes com os vãos das janelas de verdade (o vidro Vidro_..._Glass, que o PlotBuilder deixa transparente),
    forro, piso, oitões, telhado de zinco ondulado (Barraco) ou de telhas em fileiras, e a varanda;
  - os enfeites da casa em blocos (batente, cantoneiras, rodapé de pedra, faixas, chaminé, respiros, varanda, toldo,
    balaústres...) no mesmo lugar, com os cantos chanfrados; arbustos e flores redondos, a lanterna da porta;
  - por dentro, cada móvel da planta desenhado dentro da caixa dele: Barraco (colchão no palete, caixote com o lampião,
    fogareiro, prateleira, balde, vassoura, cartaz), Casa de Madeira (sofá, TV de tubo, mesa e cadeiras, cama, estante,
    abajur, planta), Casa de Tijolo (sala, cozinha com geladeira, fogão, pia e armários, quarto com cama e guarda-roupa) e
    Sobrado (o mesmo, maior, com a escada até o teto, lustres, ilha da cozinha, cabideiro e quadros).

Rodar: python3 avenida/art/blender/build_all.py CasasBase"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

import Casas as cs  # noqa: E402
import Interiores as ins  # noqa: E402

HOUSE_TRIS = 12000
VIEW = (0.95, 0.85, 1.25)  # de frente (+Z), de cima e de lado
NAMES = {1: "Casa1", 2: "Casa2", 3: "Casa3", 4: "Casa4"}
GROW = 0.05  # o modelo embrulha a casa em blocos por tanto
FLOOR_LIFT = 0.02  # o piso do modelo fica tanto acima do piso de blocos

WHITE = lp.rgb(250, 250, 248)
CREAM = lp.rgb(255, 240, 210)
INK = lp.rgb(32, 32, 40)
DARK = lp.rgb(56, 58, 68)
STEEL = lp.rgb(200, 204, 214)
GREY = lp.rgb(140, 144, 156)
GLASS = lp.rgb(170, 215, 240)
WARM = lp.rgb(255, 214, 140)
GOLD = lp.rgb(255, 196, 58)
RED = lp.rgb(228, 60, 52)
ORANGE = lp.rgb(255, 146, 50)
YELLOW = lp.rgb(255, 206, 60)
GREEN = lp.rgb(84, 182, 76)
LEAF = lp.rgb(64, 160, 72)
LEAF_DARK = lp.rgb(40, 120, 60)
BLUE = lp.rgb(60, 130, 230)
SKY = lp.rgb(120, 200, 255)
PINK = lp.rgb(255, 120, 180)
PURPLE = lp.rgb(150, 84, 220)
TEAL = lp.rgb(40, 196, 190)
WOOD = lp.rgb(170, 112, 64)
WOOD_DARK = lp.rgb(120, 76, 44)
WOOD_LIGHT = lp.rgb(222, 178, 118)
TERRACOTTA = lp.rgb(214, 110, 66)
BRICK = lp.rgb(190, 86, 64)
NEON = dict(material="Neon")
METAL = dict(material="Metal")
FABRIC = dict(material="Fabric")

# cada nível: o acabamento de dentro (parede, rodapé, piso, linhas do piso, forro) e as cores dos móveis
FINISH = {
    1: dict(inner=lp.rgb(150, 116, 82), strip=lp.rgb(118, 88, 60), base=None, floor=lp.rgb(132, 98, 66),
            line=lp.rgb(96, 70, 46), ceiling=lp.rgb(156, 160, 164), beam=lp.rgb(110, 82, 56), out_strip=lp.rgb(122, 98, 74)),
    2: dict(inner=lp.rgb(240, 214, 170), strip=lp.rgb(220, 188, 140), base=lp.rgb(150, 100, 60), floor=lp.rgb(186, 130, 82),
            line=lp.rgb(150, 100, 62), ceiling=lp.rgb(246, 236, 214), beam=lp.rgb(176, 122, 76), out_strip=lp.rgb(176, 126, 80)),
    3: dict(inner=lp.rgb(252, 236, 204), strip=None, base=lp.rgb(250, 250, 248), floor=lp.rgb(196, 140, 90),
            line=lp.rgb(160, 108, 66), ceiling=lp.rgb(252, 250, 246), beam=None, out_strip=None),
    4: dict(inner=lp.rgb(214, 232, 242), strip=None, base=lp.rgb(250, 250, 248), floor=lp.rgb(240, 236, 228),
            line=lp.rgb(196, 186, 170), ceiling=lp.rgb(252, 250, 246), beam=None, out_strip=None),
}
SOFA = {2: lp.rgb(96, 176, 104), 3: lp.rgb(64, 124, 222), 4: lp.rgb(140, 76, 210)}
PILLOW = {2: YELLOW, 3: ORANGE, 4: GOLD}
BLANKET = {1: lp.rgb(214, 70, 60), 2: lp.rgb(240, 160, 50), 3: lp.rgb(70, 140, 230), 4: lp.rgb(150, 80, 200)}
TABLE = {2: WOOD, 3: WOOD_LIGHT, 4: WOOD_DARK}
ACCENT = {1: RED, 2: GREEN, 3: RED, 4: TEAL}


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


# ---------------------------------------------------------------------------
# a planta (HouseLayout pelo Lune)
# ---------------------------------------------------------------------------

_LAYOUT = None


def layout():
    """O JSON do houselayout.luau (a planta de cada nível e a casa em blocos do PlotBuilder no frame da casa)."""
    global _LAYOUT
    if _LAYOUT is None:
        lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "houselayout.json")
            subprocess.run([lune, "run", os.path.join(HERE, "houselayout.luau"), ROOT, out], check=True,
                           capture_output=True)
            with open(out, encoding="utf-8") as f:
                _LAYOUT = json.load(f)
    return _LAYOUT


def block_matrix(b):
    """A matriz (posição e giro) de uma peça da casa em blocos."""
    r = b["rot"]
    m = Matrix(((r[0], r[1], r[2], b["pos"][0]), (r[3], r[4], r[5], b["pos"][1]), (r[6], r[7], r[8], b["pos"][2]),
                (0.0, 0.0, 0.0, 1.0)))
    return m


def rgb_of(b):
    return tuple(b["color"])


# ---------------------------------------------------------------------------
# casca
# ---------------------------------------------------------------------------

def rects(u0, u1, y0, y1, holes):
    """Os retângulos que cobrem [u0, u1] x [y0, y1] menos os buracos ((a0, a1, b0, b1) em u e y)."""
    cuts = sorted({u0, u1, *[min(max(h[k], u0), u1) for h in holes for k in (0, 1)]})
    out = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-6:
            continue
        mid = (a + b) / 2
        spans = sorted((max(h[2], y0), min(h[3], y1)) for h in holes if h[0] < mid < h[1] and h[3] > y0 and h[2] < y1)
        y = y0
        for s0, s1 in spans:
            if s0 > y + 1e-6:
                out.append((a, b, y, s0))
            y = max(y, s1)
        if y1 > y + 1e-6:
            out.append((a, b, y, y1))
    return out


class House:
    """Uma casa: o Model, a planta do nível e as contas da casca."""

    def __init__(self, lv):
        data = layout()
        self.data = data
        self.lvl = next(x for x in data["levels"] if x["level"] == lv)
        self.lv = lv
        self.sh = self.lvl["shell"]
        self.look = self.lvl["look"]
        self.fin = FINISH[lv]
        self.m = lp.Model(NAMES[lv], limit=HOUSE_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
        self.FT = data["floorTop"]
        self.windows = []  # (face, u, y, w, h, upper)
        for b in self.lvl["blocks"]:
            if b["name"] != "Glass":
                continue
            r = b["rot"]
            n = (r[2], r[5], r[8])  # o +Z da janela (para fora)
            p = b["pos"]
            face = "front" if n[2] > 0.5 else ("right" if n[0] > 0.5 else "left")
            u = p[0] if face == "front" else p[2]
            upper = p[1] > self.sh["Ceiling"]
            self.windows.append(dict(face=face, u=u, y=p[1], w=b["size"][0], h=b["size"][1], upper=upper,
                                     door=b["size"][1] > 4.0))

    def blocks(self, name):
        return [b for b in self.lvl["blocks"] if b["name"] == name]

    # -- as paredes de fora (cor da parede), embrulhando as de blocos, com os vãos

    def walls(self):
        sh, m, look = self.sh, self.m, self.look
        W, H, t, f, back = sh["W"], sh["H"], sh["Wall"], sh["Front"], sh["Back"]
        sink = -0.3
        wall = tuple(look["Wall"])
        ow, oh = sh["DoorWidth"], sh["DoorTop"]
        g = GROW
        holes = {"front": [(-ow / 2, ow / 2, sink - 1, oh)], "left": [], "right": []}
        for w in self.windows:
            holes[w["face"]].append((w["u"] - w["w"] / 2, w["u"] + w["w"] / 2, w["y"] - w["h"] / 2, w["y"] + w["h"] / 2))
        x_in = W / 2 - t - g
        # frente e fundo: entre as paredes dos lados
        for a, b, y0, y1 in rects(-x_in, x_in, sink, H, holes["front"]):
            m.box("Parede", wall, (b - a, y1 - y0, t + 2 * g), pos=((a + b) / 2, (y0 + y1) / 2, f - t / 2))
        m.box("Parede", wall, (2 * x_in, H - sink, t + 2 * g), pos=(0, (H + sink) / 2, back + t / 2))
        # lados, de fora a fora (as quinas são delas)
        for side in (-1, 1):
            name = "right" if side > 0 else "left"
            for a, b, y0, y1 in rects(back - g, f + g, sink, H, holes[name]):
                m.box("Parede", wall, (t + 2 * g, y1 - y0, b - a), pos=(side * (W / 2 - t / 2), (y0 + y1) / 2, (a + b) / 2))
        self.out_strips(holes)

    def out_strips(self, holes):
        """Tábuas de fora (Barraco e Casa de Madeira) e tijolos soltos (Casa de Tijolo)."""
        sh, m = self.sh, self.m
        W, H, f, back = sh["W"], sh["H"], sh["Front"], sh["Back"]
        color = self.fin["out_strip"]
        if color is not None:
            step = 1.05 if self.lv == 1 else 0.85
            y = 0.55
            while y < H - 0.3:
                for face, u0, u1 in (("front", -W / 2, W / 2), ("left", back, f), ("right", back, f)):
                    for a, b, y0, y1 in rects(u0 + 0.35, u1 - 0.35, y - 0.06, y + 0.06, holes[face]):
                        if b - a < 0.6:
                            continue
                        if face == "front":
                            m.box("Tabua", color, (b - a, 0.12, 0.08), pos=((a + b) / 2, y, f + GROW + 0.02))
                        else:
                            s = 1 if face == "right" else -1
                            m.box("Tabua", color, (0.08, 0.12, b - a), pos=(s * (W / 2 + GROW + 0.02), y, (a + b) / 2))
                m.box("Tabua", color, (W - 0.7, 0.12, 0.08), pos=(0, y, back - GROW - 0.02))
                y += step
        if self.lv == 3:
            # tijolos soltos de desenho: alguns grupinhos mais escuros nas paredes
            spots = [("front", -7.5, 2.0), ("front", 3.6, 7.6), ("front", 8.6, 2.6), ("front", -3.9, 8.6),
                     ("left", -4.0, 7.8), ("left", -18.0, 2.2), ("left", -11.0, 1.4), ("right", -3.2, 2.0),
                     ("right", -19.0, 7.6), ("right", -11.0, 8.4)]
            for face, u, y in spots:
                for k, (du, dy) in enumerate(((0.0, 0.0), (0.95, 0.0), (0.48, 0.42))):
                    c = BRICK if k != 1 else lp.rgb(168, 72, 54)
                    if face == "front":
                        m.box("Tijolo", c, (0.86, 0.36, 0.1), pos=(u + du, y + dy, f + GROW + 0.03))
                    else:
                        s = 1 if face == "right" else -1
                        m.box("Tijolo", c, (0.1, 0.36, 0.86), pos=(s * (W / 2 + GROW + 0.03), y + dy, u + du))

    # -- por dentro: forro de parede, rodapé, piso e forro do teto

    def inside(self):
        sh, m, fin, FT = self.sh, self.m, self.fin, self.FT
        x0, x1, z0, z1 = sh["Inside"]
        g = GROW
        ceil = sh["Ceiling"] - g
        ow, oh = sh["DoorWidth"], sh["DoorTop"]
        lin = 0.04
        # na frente, o forro para antes do vão da porta do lado da dobradiça (a porta aberta passa rente à parede)
        holes = {"front": [(-ow / 2 - 0.25, ow / 2, -9, oh)], "left": [], "right": [], "back": []}
        for w in self.windows:
            if not w["upper"]:
                holes[w["face"]].append((w["u"] - w["w"] / 2, w["u"] + w["w"] / 2, w["y"] - w["h"] / 2, w["y"] + w["h"] / 2))
        xa, xb, za, zb = x0 + g, x1 - g, z0 + g, z1 - g
        planes = {
            "front": (lambda a, b, y0, y1: m.box("Forro", fin["inner"], (b - a, y1 - y0, lin), pos=((a + b) / 2, (y0 + y1) / 2, zb - lin / 2)), xa, xb),
            "back": (lambda a, b, y0, y1: m.box("Forro", fin["inner"], (b - a, y1 - y0, lin), pos=((a + b) / 2, (y0 + y1) / 2, za + lin / 2)), xa, xb),
            "left": (lambda a, b, y0, y1: m.box("Forro", fin["inner"], (lin, y1 - y0, b - a), pos=(xa + lin / 2, (y0 + y1) / 2, (a + b) / 2)), za, zb),
            "right": (lambda a, b, y0, y1: m.box("Forro", fin["inner"], (lin, y1 - y0, b - a), pos=(xb - lin / 2, (y0 + y1) / 2, (a + b) / 2)), za, zb),
        }
        for face, (draw, u0, u1) in planes.items():
            for a, b, y0, y1 in rects(u0, u1, FT, ceil, holes[face]):
                draw(a, b, y0, y1)
        # rodapé (de madeira na Casa de Madeira, branco nas de alvenaria) e as tábuas de dentro do Barraco
        if fin["base"] is not None:
            for face, (draw, u0, u1) in planes.items():
                for a, b, y0, y1 in rects(u0 + 0.05, u1 - 0.05, FT, FT + 0.45, holes[face]):
                    if b - a < 0.3:
                        continue
                    if face in ("front", "back"):
                        z = zb - lin - 0.05 if face == "front" else za + lin + 0.05
                        m.box("Rodape", fin["base"], (b - a, 0.45, 0.1), pos=((a + b) / 2, FT + 0.225, z))
                    else:
                        x = xa + lin + 0.05 if face == "left" else xb - lin - 0.05
                        m.box("Rodape", fin["base"], (0.1, 0.45, b - a), pos=(x, FT + 0.225, (a + b) / 2))
        if fin["strip"] is not None:
            y = FT + 1.0
            while y < ceil - 0.4:
                for face, (draw, u0, u1) in planes.items():
                    for a, b, y0, y1 in rects(u0 + 0.1, u1 - 0.1, y - 0.05, y + 0.05, holes[face]):
                        if b - a < 0.6:
                            continue
                        if face in ("front", "back"):
                            z = zb - lin - 0.025 if face == "front" else za + lin + 0.025
                            m.box("Ripa", fin["strip"], (b - a, 0.1, 0.05), pos=((a + b) / 2, y, z))
                        else:
                            x = xa + lin + 0.025 if face == "left" else xb - lin - 0.025
                            m.box("Ripa", fin["strip"], (0.05, 0.1, b - a), pos=(x, y, (a + b) / 2))
                y += 1.3 if self.lv == 1 else 1.0
        # piso: embrulha o de blocos e fica FLOOR_LIFT acima; as linhas das tábuas (ou das placas do Sobrado)
        fy = FT + FLOOR_LIFT
        m.box("Piso", fin["floor"], (x1 - x0, 0.27, z1 - z0), pos=(0, fy - 0.135, (z0 + z1) / 2))
        if self.lv == 4:
            for k in range(1, 6):
                x = x0 + k * (x1 - x0) / 6
                m.box("Junta", fin["line"], (0.08, 0.01, z1 - z0 - 0.2), pos=(x, fy + 0.005, (z0 + z1) / 2))
            for k in range(1, 6):
                z = z0 + k * (z1 - z0) / 6
                m.box("Junta", fin["line"], (x1 - x0 - 0.2, 0.01, 0.08), pos=(0, fy + 0.005, z))
        else:
            step = 1.4 if self.lv == 1 else 1.1
            x = x0 + step
            k = 0
            while x < x1 - 0.3:
                k += 1
                m.box("Junta", fin["line"], (0.07, 0.01, z1 - z0 - 0.1), pos=(x, fy + 0.005, (z0 + z1) / 2))
                x += step
        # forro do teto: 0,05 abaixo do teto da casa em blocos (a base dos oitões ou a laje do Sobrado)
        m.box("Teto", fin["ceiling"], (x1 - x0, 0.12, z1 - z0), pos=(0, ceil - 0.06, (z0 + z1) / 2))
        if fin["beam"] is not None:
            n = 4 if self.lv == 1 else 5
            for k in range(n):
                z = z0 + (k + 0.5) * (z1 - z0) / n
                m.box("Viga", fin["beam"], (x1 - x0 - 0.1, 0.45, 0.5), pos=(0, ceil - 0.12 - 0.225, z), bevel=0.06)
        else:
            # sanca em volta do forro
            for z in (z0 + 0.12, z1 - 0.12):
                m.box("Sanca", WHITE, (x1 - x0 - 0.1, 0.3, 0.22), pos=(0, ceil - 0.27, z))
            for x in (x0 + 0.12, x1 - 0.12):
                m.box("Sanca", WHITE, (0.22, 0.3, z1 - z0 - 0.1), pos=(x, ceil - 0.27, (z0 + z1) / 2))
        if self.lv == 4:
            # a laje do segundo andar embrulhada (a de blocos vai de 7,75 a 8,25) e a boca da escada pintada no forro
            m.box("Laje", self.fin["ceiling"], (x1 - x0, 0.6, z1 - z0), pos=(0, sh["Ceiling"] + 0.25, (z0 + z1) / 2))
            m.box("BocaEscada", INK, (5.0, 0.02, 3.0), pos=(-8.4, ceil - 0.13, -21.4))
            m.box("Sanca", WOOD_DARK, (5.3, 0.16, 0.2), pos=(-8.4, ceil - 0.2, -19.85))

    # -- telhado, oitões e varanda (embrulhando o de blocos)

    def roof(self):
        sh, m, look, R = self.sh, self.m, self.look, self.data["look"]["Roof"]
        W, H, D, rise = sh["W"], sh["H"], sh["D"], look["Rise"]
        f, back, t = sh["Front"], sh["Back"], sh["Wall"]
        zr = f - D / 2
        half = D / 2
        alpha = math.atan(rise / half)
        g = GROW
        wall = tuple(look["Wall"])
        # oitões (o triângulo de cima das paredes dos lados) e o sótão fechado
        tri = [(back - g, H), (f + g, H), (zr, H + rise + g)]
        for side in (-1, 1):
            m.prism("Parede", wall, [(z, y) for z, y in tri], t + 2 * g, pos=(side * (W / 2 - t / 2), 0, 0), plane="ZY")
        # o telhado: o V grosso por cima das águas de blocos (de 0,05 abaixo da água até 0,6 acima)
        dy = g / math.cos(alpha)
        over = R["Eave"]
        length = W + 2 * R["Gable"] + 0.1
        roof = tuple(look["Roof"])
        outline = cs.roof_outline(D, H - dy, rise, over, 0.67)
        m.slab("Telhado", roof, [(z + zr, y) for z, y in outline], length, plane="ZY", bevel=0.1, segments=1)
        k = rise / half
        n = math.hypot(1.0, k)
        top = 0.67 - g  # a face de cima, acima da água
        ang = math.degrees(alpha)
        lines = darker(roof, 0.84)
        if self.lv == 1:
            # zinco ondulado: as ondas descem a água, e duas manchas de ferrugem
            count = int(length / 0.9)
            for side in (-1, 1):
                for i in range(count):
                    x = -length / 2 + 0.45 + i * (length - 0.9) / (count - 1)
                    u = (half + over) / 2  # meio da água (horizontal)
                    y = H + rise - k * u + top * n + 0.02
                    s = math.hypot(half + over, rise + over * k) - 0.5
                    m.cylinder("Onda", lines, s, 0.09, pos=(x, y, zr + side * u), rot=(side * ang, 0, 0), axis="Z",
                               segments=6)
                rust = lp.rgb(176, 104, 62)
                for x, u in ((-2.6, half * 0.55), (3.1, half * 0.3)):
                    y = H + rise - k * u + top * n + 0.03
                    m.box("Ferrugem", rust, (2.2, 0.06, 1.6), pos=(x * side, y, zr + side * u), rot=(side * ang, 0, 0),
                          bevel=0.03)
        else:
            rows = 4 if self.lv < 4 else 5
            for side in (-1, 1):
                for i in range(rows):
                    tt = (i + 0.6) / (rows + 0.2)
                    u = (half + over) * (1 - tt)
                    y = H + rise - k * u + top * n + 0.04
                    m.box("Telha", lines, (length - 0.4, 0.16, 0.42), pos=(0, y, zr + side * u), rot=(side * ang, 0, 0))

    def porch(self):
        """O piso da varanda (Landing) e a sacada (Balcony) embrulhados: colidem em blocos, aparecem aqui."""
        m, FT = self.m, self.FT
        for b in self.blocks("Landing") + self.blocks("Balcony"):
            p, s = b["pos"], b["size"]
            color = rgb_of(b)
            if b["name"] == "Landing":
                y0, y1 = p[1] - s[1] / 2, FT + FLOOR_LIFT
                m.box("Varanda", color, (s[0] + 2 * GROW, y1 - y0, s[2] + GROW), pos=(p[0], (y0 + y1) / 2, p[2] + GROW / 2),
                      bevel=0.08)
                if self.lv == 2:
                    for k in range(1, int(s[0] / 0.9)):
                        x = p[0] - s[0] / 2 + k * 0.9
                        m.box("Junta", darker(color, 0.8), (0.07, 0.01, s[2]), pos=(x, y1 + 0.005, p[2] + GROW / 2))
            else:
                m.box("Sacada", color, (s[0] + 2 * GROW, s[1] + 2 * GROW, s[2] + GROW), pos=(p[0], p[1], p[2] + GROW / 2),
                      bevel=0.1)

    # -- os enfeites da casa em blocos no mesmo lugar, chanfrados

    SKIP = {"WallL", "WallR", "WallBack", "WallFrontL", "WallFrontR", "Lintel", "Floor", "Floor2", "Threshold", "Gable",
            "Roof", "Landing", "Balcony", "RoofRow", "Glass", "Room", "Frame", "Mullion", "Sill", "Bush", "Flowers",
            "FlowerBox", "LampCord", "LampShade", "LampBulb", "Lamp", "LampArm", "Patch"}
    MATERIALS = {"Neon": "Neon", "Metal": "Metal", "CorrodedMetal": "Metal", "Glass": "Glass"}

    def decor(self):
        m = self.m
        for b in self.lvl["blocks"]:
            if b["name"] in self.SKIP or b["solid"] or b["alpha"] >= 1:
                continue
            M = block_matrix(b)
            sx, sy, sz = b["size"]
            color = rgb_of(b)
            mat = self.MATERIALS.get(b["material"], "")
            label = b["name"]
            if b["class"] == "WedgePart":
                tri = [(-sz / 2, -sy / 2), (sz / 2, -sy / 2), (sz / 2, sy / 2)]
                m.add(label, color, lp.shape_prism, M, mat, outline=tri, depth=sx, plane="ZY")
            elif b["shape"] == "Cylinder":
                m.add(label, color, lp.shape_cylinder, M, mat, length=sx, radius=min(sy, sz) / 2, axis="X",
                      segments=8, bevel=0.06 if sx >= 1.0 else 0.0)
            elif b["shape"] == "Ball":
                m.add(label, color, lp.shape_sphere, M, mat, radius=min(sx, sy, sz) / 2, segments=8, rings=6)
            else:
                small = min(sx, sy, sz)
                bevel = min(0.12, 0.3 * small) if max(sx, sy, sz) >= 1.5 and small >= 0.3 and label != "Quoin" else 0.0
                m.add(label, color, lp.shape_box, M, mat, size=(sx, sy, sz), bevel=bevel, segments=1)
        # remendos de zinco do Barraco, por fora da parede grossa
        for b in self.blocks("Patch"):
            M = block_matrix(b) @ at((0, 0, GROW + 0.02))
            m.add("Remendo", rgb_of(b), lp.shape_box, M, "Metal", size=tuple(b["size"]), bevel=0.03)
            for dx in (-1, 1):
                m.add("Prego", DARK, lp.shape_box, M @ at((dx * (b["size"][0] / 2 - 0.2), b["size"][1] / 2 - 0.2, 0.08)), "",
                      size=(0.14, 0.14, 0.06))

    # -- janelas de verdade (com o vão), arbustos, flores e a lanterna da porta

    def window_frame(self, w):
        sh = self.sh
        W, f = sh["W"], sh["Front"]
        if w["face"] == "front":
            origin, xaxis, n = Vector((w["u"], w["y"], f)), Vector((1, 0, 0)), Vector((0, 0, 1))
        else:
            s = 1 if w["face"] == "right" else -1
            origin, xaxis, n = Vector((s * W / 2, w["y"], w["u"])), Vector((0, 0, -s)), Vector((s, 0, 0))
        y = Vector((0, 1, 0))
        return Matrix(((xaxis.x, y.x, n.x, origin.x), (xaxis.y, y.y, n.y, origin.y), (xaxis.z, y.z, n.z, origin.z),
                       (0, 0, 0, 1)))

    def openings(self):
        m, look, t = self.m, self.look, self.sh["Wall"]
        trim = tuple(look["Trim"])
        for w in self.windows:
            M = self.window_frame(w)
            ww, hh = w["w"], w["h"]
            # o vidro no meio da parede, a cruz, a moldura redonda por fora e o peitoril
            m.add("Vidro", GLASS, lp.shape_box, M @ at((0, 0, -t / 2)), "Glass", size=(ww + 0.1, hh + 0.1, 0.08))
            m.add("Cruz", trim, lp.shape_box, M @ at((0, 0, -t / 2 + 0.07)), "", size=(0.14, hh, 0.07))
            if not w["door"]:
                m.add("Cruz", trim, lp.shape_box, M @ at((0, 0, -t / 2 + 0.07)), "", size=(ww, 0.14, 0.07))
            ring = lp.rounded_outline([(-ww / 2 - 0.12, -hh / 2 - 0.12), (ww / 2 + 0.12, -hh / 2 - 0.12),
                                       (ww / 2 + 0.12, hh / 2 + 0.12), (-ww / 2 - 0.12, hh / 2 + 0.12)], 0.3, steps=1)
            pts = [tuple(M @ Vector((a, b, GROW + 0.06))) for a, b in ring]
            m.loop("Moldura", trim, pts, 0.2, depth_radius=0.1, normal=tuple(M.to_3x3() @ Vector((0, 0, 1))), segments=4)
            if not w["door"]:
                m.add("Peitoril", trim, lp.shape_box, M @ at((0, -hh / 2 - 0.25, GROW + 0.22)), "",
                      size=(ww + 0.9, 0.24, 0.55), bevel=0.08)
            if not w["door"] and not w["upper"]:
                m.add("Peitoril", self.fin["base"] or trim, lp.shape_box, M @ at((0, -hh / 2 - 0.08, -t - GROW - 0.18)), "",
                      size=(ww + 0.4, 0.16, 0.36))
            if w["upper"]:
                # o andar de cima não tem nada: cortina fechada atrás do vidro
                for s in (-1, 1):
                    m.add("Cortina", PINK if self.lv == 4 else BLANKET[self.lv], lp.shape_box,
                          M @ at((s * ww / 4, 0, -t / 2 - 0.2)), "Fabric", size=(ww / 2 + 0.05, hh, 0.12))
                continue
            # cortinas presas dos lados, por dentro (menos no Barraco: um pano pregado)
            inner = -t - GROW - 0.12
            if self.lv == 1:
                m.add("Pano", lp.rgb(214, 70, 60), lp.shape_box, M @ at((-ww / 2 + 0.35, 0, inner)), "Fabric",
                      size=(0.7, hh + 0.2, 0.08))
            else:
                cur = {2: lp.rgb(255, 228, 120), 3: lp.rgb(240, 120, 110), 4: lp.rgb(150, 84, 220)}[self.lv]
                for s in (-1, 1):
                    m.add("Cortina", cur, lp.shape_box, M @ at((s * (ww / 2 + 0.1), -0.1, inner)), "Fabric",
                          size=(0.75, hh + 0.5, 0.14))
                m.add("Varao", WOOD_DARK if self.lv < 4 else GOLD, lp.shape_cylinder, M @ at((0, hh / 2 + 0.4, inner)),
                      "Metal" if self.lv == 4 else "", length=ww + 1.4, radius=0.07, axis="X", segments=6)
            if self.lv == 2 and w["face"] == "front":
                for s in (-1, 1):  # venezianas verdes
                    m.add("Veneziana", lp.rgb(70, 150, 96), lp.shape_box, M @ at((s * (ww / 2 + 0.62), 0, GROW + 0.08)), "",
                          size=(0.75, hh + 0.2, 0.12), bevel=0.04)
                    for j in (-1, 0, 1):
                        m.add("Veneziana", lp.rgb(52, 120, 76), lp.shape_box,
                              M @ at((s * (ww / 2 + 0.62), j * hh * 0.28, GROW + 0.16)), "", size=(0.6, 0.1, 0.06))

    def garden(self):
        """Arbustos e floreiras no lugar dos de blocos (o da esquerda baixinho: as travas passam por cima)."""
        m = self.m
        clear = {c["Name"]: c for c in self.lvl["clear"]}
        travas = clear["Travas"]
        for i, b in enumerate(self.blocks("Bush")):
            p, s = b["pos"], b["size"]
            if s[1] < 0.6:
                continue  # o arbusto de cima do de blocos vira o topo do redondo
            low = p[0] - s[0] / 2 < travas["Max"][0] and p[0] + s[0] / 2 > travas["Min"][0]
            top = min(travas["Min"][1] - 0.08, 0.72) if low else 1.35
            r = s[0] / 2
            m.blob("Arbusto", LEAF, r, pos=(p[0], top - r * 0.55, p[2]), scale=(1.0, 0.55, 0.75), subdivisions=2, lumps=0.07,
                   seed=i, floor=0.0)
            if not low:
                m.blob("Arbusto", lp.rgb(96, 186, 86), r * 0.55, pos=(p[0] + 0.2, top - 0.15, p[2] + 0.05),
                       scale=(1.0, 0.7, 0.9), subdivisions=1, seed=i + 5)
                for j, c in enumerate((PINK, YELLOW)):
                    m.sphere("Flor", c, 0.16, pos=(p[0] - 0.5 + j * 0.9, top - 0.25, p[2] + 0.45), segments=6, rings=4)
        for b in self.blocks("FlowerBox"):
            p, s = b["pos"], b["size"]
            M = block_matrix(b)
            m.add("Floreira", WOOD, lp.shape_box, M, "", size=tuple(s), bevel=0.08)
            n = 5
            for j in range(n):
                x = -s[0] / 2 + 0.35 + j * (s[0] - 0.7) / (n - 1)
                m.add("Folha", LEAF_DARK, lp.shape_blob, M @ at((x, 0.35, 0)), radius=0.32, subdivisions=1, seed=j,
                      scale=(1.1, 0.7, 0.9))
                m.add("Flor", (PINK, YELLOW, RED, PURPLE, PINK)[j], lp.shape_sphere, M @ at((x + 0.1, 0.62, -0.05)),
                      radius=0.17, segments=6, rings=4)

    def lantern(self):
        """A lanterna da porta, no lugar da lâmpada de blocos (a luz do jogo fica no centro dela)."""
        m = self.m
        lamp = self.lvl["lights"][0]
        x, y, z = lamp["X"], lamp["Y"], lamp["Z"]
        f = self.sh["Front"]
        m.box("Arandela", DARK, (0.3, 0.3, z - f + 0.1), pos=(x, y + 0.45, (z + f) / 2), material="Metal")
        m.cylinder("Arandela", DARK, 0.12, 0.38, pos=(x, y + 0.44, z), segments=8, material="Metal")
        m.sphere("Luz", WARM, 0.3, pos=(x, y, z), scale=(1, 1.25, 1), segments=8, rings=6, material="Neon")
        m.cylinder("Arandela", DARK, 0.1, 0.24, pos=(x, y - 0.4, z), segments=8, material="Metal")

    # -- o modelo inteiro

    def build(self):
        self.walls()
        self.inside()
        self.roof()
        self.porch()
        self.decor()
        self.openings()
        self.garden()
        self.lantern()
        self.furniture()
        self.m.pivot()
        return self.m

    def furniture(self):
        m = self.m
        m.items = []
        seen = {}
        for it in self.lvl["items"]:
            k = seen.get(it["Name"], 0)
            seen[it["Name"]] = k + 1
            row = {"u": it["X"], "d": it["Z"], "y": self.FT + it["Y"], "size": tuple(it["Size"])}
            t = ins.Item(m, row, 1, it["Facing"])
            DRAW[it["Name"]](t, self.lv, k)
            drawn = t.lo[0] < float("inf")
            m.items.append(dict(item=it, lo=t.lo if drawn else None, hi=t.hi if drawn else None, materials=t.materials))


def darker(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


# ---------------------------------------------------------------------------
# móveis (cada um no frame do item: origem no centro do chão da caixa, frente para -z, W x H x D)
# ---------------------------------------------------------------------------

def hill(r, h, n=6):
    """O morrinho de desenho (meia-lua de pé, a boca reta embaixo), pontos (x, y) para prism no plano XY."""
    return [(r * math.cos(math.pi * i / n), h * math.sin(math.pi * i / n)) for i in range(n + 1)]


def rug(t, colors, oval=True):
    """Tapete: anéis (oval) ou retângulos de cores, um em cima do outro."""
    W, D = t.W, t.D
    n = len(colors)
    for i, c in enumerate(colors):
        k = 1 - i / (n + 0.3)
        h = 0.03 + 0.008 * i
        if oval:
            t.lathe("Tapete", c, [(0.0, 0.0), (1.0, 0.0), (1.0, h), (0.0, h)], pos=(0, 0, 0), scale=(W / 2 * k, 1, D / 2 * k),
                    seg=12, material="Fabric")
        else:
            t.box("Tapete", c, (W * k, h, D * k), pos=(0, h / 2, 0), r=min(0.15, h / 2.1), material="Fabric")


def tapete(t, lv, k):
    rug(t, {1: [lp.rgb(200, 90, 70), lp.rgb(240, 200, 90), lp.rgb(90, 140, 200)],
            2: [lp.rgb(210, 70, 60), CREAM, lp.rgb(210, 70, 60)],
            3: [lp.rgb(60, 100, 180), CREAM, lp.rgb(240, 170, 60)],
            4: [lp.rgb(120, 40, 70), GOLD, lp.rgb(150, 50, 90)]}[lv], oval=lv in (1, 3))


def tapete_cofre(t, lv, k):
    rug(t, [lp.rgb(170, 46, 52), GOLD], oval=True)


def piso_cozinha(t, lv, k):
    """Piso da cozinha em xadrez (branco e vermelho; preto e branco no Sobrado)."""
    W, D = t.W, t.D
    tile = 1.5 if lv == 3 else 2.0
    nx, nz = max(1, round(W / tile)), max(1, round(D / tile))
    a, b = (WHITE, lp.rgb(220, 70, 60)) if lv == 3 else (WHITE, lp.rgb(44, 46, 56))
    t.box("Piso", a, (W, 0.03, D), pos=(0, 0.015, 0))
    for i in range(nx):
        for j in range(nz):
            if (i + j) % 2:
                t.box("Ladrilho", b, (W / nx - 0.04, 0.02, D / nz - 0.04),
                      pos=(-W / 2 + (i + 0.5) * W / nx, 0.04, -D / 2 + (j + 0.5) * D / nz))


# -- Barraco

def colchao(t, lv, k):
    """Colchão no palete: o palete de tábuas, o colchão listrado, o cobertor de retalhos e o travesseiro."""
    W, D = t.W, t.D
    for x in (-W / 2 + 0.3, 0, W / 2 - 0.3):
        t.box("Palete", WOOD_LIGHT, (0.5, 0.15, D), pos=(x, 0.075, 0))
    for z in (-D / 2 + 0.4, 0, D / 2 - 0.4):
        t.box("Palete", WOOD, (W, 0.15, 0.6), pos=(0, 0.225, z))
    t.box("Colchao", lp.rgb(236, 232, 214), (W - 0.1, 0.42, D - 0.1), pos=(0, 0.51, 0), r=0.18, material="Fabric")
    for z in (-1.8, -0.6, 0.6, 1.8):
        t.box("Listra", lp.rgb(120, 160, 210), (W - 0.06, 0.38, 0.22), pos=(0, 0.51, z), r=0.1)
    t.box("Cobertor", BLANKET[lv], (W + 0.02, 0.14, D * 0.6), pos=(0, 0.78, -D * 0.19), r=0.06, material="Fabric")
    for x, z, c in ((-0.6, -2.1, YELLOW), (0.5, -0.9, lp.rgb(90, 140, 220)), (-0.4, 0.2, lp.rgb(110, 190, 90))):
        t.box("Retalho", c, (0.8, 0.05, 0.8), pos=(x, 0.87, z), material="Fabric")
    t.blob("Travesseiro", WHITE, 0.6, pos=(0, 0.75, D / 2 - 0.85), scale=(1.8, 0.38, 1.0), sub=2, seed=3)


def caixote(t, lv, k):
    """Caixote de feira virado de mesa: os cantos, as ripas e o tampo de tábuas (o lampião fica em cima)."""
    W, H, D = t.W, t.H, t.D
    h = H - 0.12
    for sx in (-1, 1):
        for sz in (-1, 1):
            t.box("Caixote", WOOD, (0.25, h, 0.25), pos=(sx * (W / 2 - 0.125), h / 2, sz * (D / 2 - 0.125)))
    for y in (0.3, 0.8):
        for sz in (-1, 1):
            t.box("Ripa", WOOD_LIGHT, (W - 0.1, 0.32, 0.12), pos=(0, y, sz * (D / 2 - 0.06)), r=0.04)
        for sx in (-1, 1):
            t.box("Ripa", WOOD_LIGHT, (0.12, 0.32, D - 0.3), pos=(sx * (W / 2 - 0.06), y, 0), r=0.04)
    for z in (-0.7, 0, 0.7):
        t.box("Tampo", WOOD_LIGHT, (W, 0.12, 0.62), pos=(0, h + 0.06, z), r=0.04)
    t.box("Paninho", lp.rgb(240, 230, 200), (1.1, 0.02, 1.1), pos=(0, H - 0.005, 0), rot=(0, 20, 0), material="Fabric")


def lampiao(t, lv, k):
    """Lampião de querosene: base, o vidro com a chama acesa (Neon), a tampa e a alça."""
    t.cyl("Base", lp.rgb(180, 60, 50), 0.25, 0.38, pos=(0, 0.125, 0), seg=10, material="Metal")
    t.lathe("Chama", WARM, [(0.0, 0.25), (0.26, 0.32), (0.3, 0.6), (0.2, 0.85), (0.0, 0.9)], seg=8, material="Neon")
    for a in range(4):
        x, z = 0.33 * math.cos(a * math.pi / 2 + 0.4), 0.33 * math.sin(a * math.pi / 2 + 0.4)
        t.cyl("Grade", DARK, 0.7, 0.03, pos=(x, 0.6, z), seg=4, material="Metal")
    t.lathe("Tampa", lp.rgb(180, 60, 50), [(0.0, 0.92), (0.36, 0.92), (0.2, 1.08), (0.0, 1.1)], seg=10, material="Metal")
    t.torus("Alca", DARK, 0.13, 0.03, pos=(0, 1.12, 0), rot=(90, 0, 0), seg=8, tseg=3, material="Metal")


def toco(t, lv, k):
    r = t.W / 2
    t.cyl("Toco", WOOD_DARK, t.H - 0.06, r, pos=(0, (t.H - 0.06) / 2, 0), seg=10)
    t.cyl("Miolo", WOOD_LIGHT, 0.06, r - 0.08, pos=(0, t.H - 0.03, 0), seg=10)
    t.torus("Anel", WOOD, r * 0.5, 0.03, pos=(0, t.H - 0.03, 0), seg=10, tseg=3)


def fogareiro(t, lv, k):
    """Fogareiro de duas bocas em cima de tijolos, a panela no fogo (chama azul) e o botijão do lado."""
    W = t.W
    sx = -W / 2 + 0.65  # o meio do fogareiro
    for x in (sx - 0.35, sx + 0.35):
        for j in range(3):
            t.box("Tijolo", BRICK if j % 2 == 0 else darker(BRICK, 0.85), (0.5, 0.26, 1.2), pos=(x, 0.13 + j * 0.27, 0))
    t.box("Fogareiro", DARK, (1.3, 0.22, 1.2), pos=(sx, 0.92, 0), r=0.06, material="Metal")
    for z in (-0.3, 0.3):
        t.cyl("Boca", INK, 0.06, 0.22, pos=(sx, 1.06, z), seg=8)
    t.lathe("Fogo", lp.rgb(80, 160, 255), [(0.0, 1.06), (0.2, 1.08), (0.0, 1.22)], pos=(sx, 0, 0.3), seg=6, material="Neon")
    t.lathe("Panela", lp.rgb(170, 176, 186), [(0.0, 1.12), (0.42, 1.12), (0.45, 1.55), (0.0, 1.55)], pos=(sx, 0, -0.3),
            seg=10, material="Metal")
    t.cyl("Tampa", lp.rgb(150, 156, 166), 0.06, 0.44, pos=(sx, 1.58, -0.3), seg=10, material="Metal")
    t.sphere("Pegador", INK, 0.08, pos=(sx, 1.64, -0.3), seg=5, rings=3)
    bx = W / 2 - 0.42
    t.lathe("Botijao", ORANGE, [(0.0, 0.0), (0.38, 0.05), (0.4, 1.0), (0.22, 1.25), (0.0, 1.28)], pos=(bx, 0, 0.2), seg=10)
    t.cyl("Valvula", STEEL, 0.25, 0.08, pos=(bx, 1.38, 0.2), seg=6, material="Metal")


def prateleira(t, lv, k):
    """Prateleira de tábua na parede (Barraco: latas e pote) ou armário de cozinha em cima da bancada."""
    W, H, D = t.W, t.H, t.D
    if lv == 1:
        for y in (0.4, 1.12):
            t.box("Tabua", WOOD_LIGHT, (W, 0.12, D), pos=(0, y, 0), r=0.04)
            for x in (-W / 2 + 0.3, W / 2 - 0.3):
                t.box("Mao", WOOD_DARK, (0.12, 0.32, D * 0.7), pos=(x, y - 0.22, D * 0.1))
        for i, c in enumerate((RED, YELLOW, GREEN, BLUE)):
            ins.can(t, c, (-W / 2 + 0.5 + i * 0.55, 0.46, -0.05), h=0.55, r=0.18)
        t.lathe("Pote", lp.rgb(200, 230, 240), [(0.0, 1.18), (0.22, 1.18), (0.22, 1.5), (0.11, 1.57), (0.0, 1.57)],
                pos=(0.5, 0, 0), seg=8, material="Glass")
        t.cyl("Pote", RED, 0.08, 0.14, pos=(0.5, 1.6, 0), seg=8)
        t.cyl("Prato", WHITE, 0.06, 0.35, pos=(1.2, 1.21, 0), seg=10)
        return
    color = WHITE if lv == 3 else lp.rgb(60, 70, 90)
    t.box("Armario", color, (W, H, D - 0.2), pos=(0, H / 2, 0.1), r=0.1)
    n = 3 if W > 4 else 2
    for i in range(n):
        x = -W / 2 + (i + 0.5) * W / n
        t.box("Porta", darker(color, 0.92) if lv == 3 else lp.rgb(80, 92, 118), (W / n - 0.18, H - 0.2, 0.06),
              pos=(x, H / 2, -D / 2 + 0.13))
        t.box("Puxador", GOLD if lv == 4 else STEEL, (0.08, 0.4, 0.08), pos=(x + W / n / 2 - 0.3, 0.35, -D / 2 + 0.06),
              material="Metal")


def balde(t, lv, k):
    t.lathe("Balde", lp.rgb(90, 150, 220), [(0.0, 0.0), (0.42, 0.0), (0.56, 1.1), (0.5, 1.1), (0.0, 0.25)], seg=10,
            material="Metal")
    t.cyl("Agua", SKY, 0.04, 0.5, pos=(0, 0.95, 0), seg=10)
    t.torus("Alca", STEEL, 0.5, 0.03, pos=(0, 1.02, 0), rot=(0, 0, 90), scale=(0.5, 1, 1), seg=10, tseg=3,
            material="Metal")


def vassoura(t, lv, k):
    """Vassoura encostada na parede (cabo inclinado para o fundo do item, a parede)."""
    H = t.H
    t.sweep("Cabo", lp.rgb(230, 80, 60), [(0, 0.9, -0.15), (0, H - 0.1, 0.3)], 0.07, seg=6)
    t.box("Vassoura", YELLOW, (0.75, 0.25, 0.3), pos=(0, 0.95, -0.15), r=0.08)
    t.lathe("Cerdas", lp.rgb(230, 190, 90), [(0.0, 0.0), (0.42, 0.0), (0.3, 0.85), (0.0, 0.85)], pos=(0, 0, -0.15),
            scale=(1, 1, 0.5), seg=8)


def cartaz(t, lv, k):
    """Cartaz do time na parede: papel amarelo, a bola, a faixa e as letras (barrinhas)."""
    W, H = t.W, t.H
    t.box("Cartaz", lp.rgb(255, 214, 90), (W, H, 0.04), pos=(0, H / 2, 0.02))
    t.box("Faixa", lp.rgb(40, 150, 80), (W, 0.6, 0.02), pos=(0, H - 0.4, -0.01))
    t.cyl("Bola", WHITE, 0.04, 0.6, pos=(0, H * 0.45, -0.02), rot=(90, 0, 0), seg=12)
    t.cyl("Gomo", INK, 0.04, 0.18, pos=(0, H * 0.45, -0.05), rot=(90, 0, 0), seg=5)
    ins.text_bars(t, lp.rgb(40, 150, 80), -W / 2 + 0.3, W / 2 - 0.3, 0.75, -0.02, n=2, gap=0.3, h=0.12, depth=0.02)
    for x in (-W / 2 + 0.12, W / 2 - 0.12):
        t.sphere("Tacha", RED, 0.06, pos=(x, H - 0.12, -0.02), seg=5, rings=3)


# -- sala

def sofa(t, lv, k):
    """Sofá gordinho: base em pezinhos, assento de almofadas, encosto, braços redondos e almofadas soltas."""
    W, D = t.W, t.D
    c = SOFA[lv]
    dark = darker(c, 0.82)
    for x in (-W / 2 + 0.35, W / 2 - 0.35):
        for z in (-D / 2 + 0.3, D / 2 - 0.3):
            t.cyl("Pe", WOOD_DARK if lv < 4 else GOLD, 0.3, 0.1, pos=(x, 0.15, z), seg=5)
    t.box("Sofa", dark, (W, 0.6, D), pos=(0, 0.6, 0), r=0.2, material="Fabric")
    n = 2 if W < 4.5 else 3
    seat = (W - 1.3) / n
    for i in range(n):
        x = -W / 2 + 0.65 + (i + 0.5) * seat
        t.box("Almofada", c, (seat - 0.08, 0.45, D - 0.75), pos=(x, 1.12, -0.25), r=0.2, material="Fabric")
        t.box("Encosto", c, (seat - 0.08, 1.1, 0.55), pos=(x, 1.6, D / 2 - 0.4), r=0.24, material="Fabric")
    for s in (-1, 1):
        t.box("Braco", dark, (0.62, 1.25, D), pos=(s * (W / 2 - 0.31), 1.12, 0), r=0.28, material="Fabric")
    t.blob("Almofadinha", PILLOW[lv], 0.45, pos=(-W / 2 + 1.1, 1.55, D / 2 - 0.85), rot=(20, 15, 0), scale=(1, 1, 0.45),
           sub=1, seed=1)
    t.blob("Almofadinha", WHITE if lv < 4 else PINK, 0.42, pos=(W / 2 - 1.1, 1.55, D / 2 - 0.85), rot=(20, -15, 0),
           scale=(1, 1, 0.45), sub=1, seed=2)


def poltrona(t, lv, k):
    W, D = t.W, t.D
    c = {3: lp.rgb(240, 170, 60), 4: lp.rgb(200, 60, 90)}[lv]
    dark = darker(c, 0.82)
    t.box("Poltrona", dark, (W, 0.65, D), pos=(0, 0.52, 0), r=0.2, material="Fabric")
    t.box("Almofada", c, (W - 1.0, 0.42, D - 0.6), pos=(0, 1.05, -0.2), r=0.18, material="Fabric")
    t.box("Encosto", c, (W - 0.9, 1.3, 0.5), pos=(0, 1.55, D / 2 - 0.3), r=0.22, material="Fabric")
    for s in (-1, 1):
        t.box("Braco", dark, (0.5, 1.15, D), pos=(s * (W / 2 - 0.25), 1.0, 0), r=0.24, material="Fabric")
    for x in (-W / 2 + 0.3, W / 2 - 0.3):
        for z in (-D / 2 + 0.3, D / 2 - 0.3):
            t.cyl("Pe", WOOD_DARK, 0.2, 0.08, pos=(x, 0.1, z), seg=6)


def mesa_centro(t, lv, k):
    """Mesinha de centro (tampo de vidro no Sobrado): a revista e a tigela de frutas em cima."""
    W, H, D = t.W, t.H, t.D
    top = {2: WOOD, 3: WOOD_LIGHT, 4: lp.rgb(200, 230, 245)}[lv]
    th = H - 0.35  # o tampo; as coisas em cima vão até H
    for x in (-W / 2 + 0.2, W / 2 - 0.2):
        for z in (-D / 2 + 0.2, D / 2 - 0.2):
            t.cyl("Pe", WOOD_DARK if lv < 4 else GOLD, th - 0.2, 0.09, pos=(x, (th - 0.2) / 2, z), seg=6,
                  material="Metal" if lv == 4 else "")
    t.box("Tampo", top, (W, 0.2, D), pos=(0, th - 0.1, 0), r=0.08, material="Glass" if lv == 4 else "")
    t.box("Revista", RED, (0.5, 0.05, 0.7), pos=(-W * 0.22, th + 0.025, 0), rot=(0, 12, 0))
    t.lathe("Tigela", ORANGE if lv != 4 else GOLD, [(0.0, th), (0.15, th), (0.32, th + 0.2), (0.0, th + 0.07)],
            pos=(W * 0.2, 0, 0), seg=8)
    for j, c in enumerate((RED, GREEN, YELLOW)):
        t.sphere("Fruta", c, 0.12, pos=(W * 0.2 - 0.1 + j * 0.1, th + 0.2, (j % 2) * 0.08), seg=5, rings=3)


def tv(t, lv, k):
    """Rack com a TV: de tubo com antena (Casa de Madeira), tela plana nas outras, com a cena acesa (Neon)."""
    W, H, D = t.W, t.H, t.D
    rack = {2: WOOD, 3: lp.rgb(246, 244, 238), 4: WOOD_DARK}[lv]
    rh = 1.5
    t.box("Rack", rack, (W, rh, D - 0.2), pos=(0, rh / 2, 0.1), r=0.12)
    for s in (-1, 1):
        t.box("Porta", darker(rack, 0.9), (W / 2 - 0.25, rh - 0.4, 0.06), pos=(s * W / 4, rh / 2, -D / 2 + 0.17))
        t.sphere("Puxador", GOLD if lv == 4 else INK, 0.07, pos=(s * 0.35, rh / 2, -D / 2 + 0.08), seg=5, rings=3)
    if lv == 2:
        tw, th = 2.6, 2.1
        t.box("TV", lp.rgb(150, 100, 60), (tw, th, D - 0.1), pos=(-0.3, rh + th / 2, 0.05), r=0.25)
        t.box("Tela", lp.rgb(60, 140, 255), (tw - 0.9, th - 0.5, 0.08), pos=(-0.55, rh + th / 2, -D / 2 + 0.05), r=0.2,
              material="Neon")
        for j in range(2):
            t.cyl("Botao", INK, 0.1, 0.11, pos=(0.65, rh + 0.6 + j * 0.45, -D / 2 + 0.03), rot=(90, 0, 0), seg=6)
        for s in (-1, 1):
            t.sweep("Antena", STEEL, [(-0.3, rh + th, 0.05), (-0.3 + s * 0.9, H - 0.05, 0.05)], 0.04, seg=4)
            t.sphere("Ponta", STEEL, 0.07, pos=(-0.3 + s * 0.9, H - 0.08, 0.05), seg=5, rings=3)
        t.blob("Vaso", lp.rgb(240, 120, 150), 0.25, pos=(1.45, rh + 0.25, 0), scale=(1, 1.3, 1), sub=1, seed=4)
        return
    tw, th = W - 0.4, H - rh - 0.45
    ins.screen(t, (0, rh + 0.35, 0.15), tw, th, lp.rgb(70, 170, 255), depth=0.28, bezel=INK, frame=0.18)
    # a cena da tela: o sol e o morro (Neon também, na frente da tela)
    t.cyl("Sol", YELLOW, 0.03, 0.35, pos=(tw / 4, rh + 0.35 + th * 0.68, 0.15 - 0.14 - 0.06), rot=(90, 0, 0), seg=8,
          material="Neon")
    t.prism("Morro", lp.rgb(90, 220, 110), hill(tw * 0.3, 0.55), 0.04, pos=(-tw / 6, rh + 0.53, 0.15 - 0.14 - 0.07),
            material="Neon")
    for s in (-1, 1):
        t.box("Caixinha", INK, (0.45, 0.9, 0.45), pos=(s * (W / 2 - 0.35), rh + 0.45, -0.1))
        t.cyl("Alto", GREY, 0.05, 0.14, pos=(s * (W / 2 - 0.35), rh + 0.55, -0.33), rot=(90, 0, 0), seg=6)


def abajur(t, lv, k):
    H = t.H
    shade = {2: YELLOW, 3: lp.rgb(255, 236, 190), 4: lp.rgb(255, 220, 230)}[lv]
    t.cyl("Base", WOOD_DARK if lv < 4 else GOLD, 0.15, 0.5, pos=(0, 0.075, 0), seg=10, material="Metal" if lv == 4 else "")
    t.cyl("Haste", WOOD_DARK if lv < 4 else GOLD, H - 1.3, 0.06, pos=(0, 0.15 + (H - 1.3) / 2, 0), seg=6,
          material="Metal" if lv == 4 else "")
    t.sphere("Lampada", WARM, 0.22, pos=(0, H * 0.85, 0), seg=5, rings=3, material="Neon")
    r = min(0.58, t.W / 2 - 0.02)
    t.lathe("Cupula", shade, [(0.0, H - 0.25), (0.32, H - 0.25), (r, H - 1.05), (r - 0.08, H - 1.05), (0.26, H - 0.33),
                              (0.0, H - 0.33)], seg=10, material="Fabric")


def quadro(t, lv, k):
    """Quadro na parede: moldura e a paisagem (céu, morro, sol); no Sobrado, moldura dourada."""
    W, H = t.W, t.H
    frame = {2: WOOD_DARK, 3: WOOD, 4: GOLD}[lv]
    t.box("Moldura", frame, (W, H, 0.08), pos=(0, H / 2, 0.02), r=0.04, material="Metal" if lv == 4 else "")
    t.box("Ceu", SKY, (W - 0.3, H - 0.3, 0.02), pos=(0, H / 2, -0.03))
    t.prism("Morro", GREEN, hill(W * 0.32, H * 0.42), 0.02, pos=(-W * 0.12, 0.15, -0.04))
    t.cyl("Sol", YELLOW, 0.02, min(W, H) * 0.12, pos=(W * 0.22, H * 0.68, -0.05), rot=(90, 0, 0), seg=8)


def planta(t, lv, k):
    """Vaso de barro com folhas redondas (no Sobrado, folhas grandes de costela-de-adão)."""
    W, H = t.W, t.H
    pot = {2: TERRACOTTA, 3: lp.rgb(240, 240, 236), 4: lp.rgb(60, 70, 90)}[lv]
    ph = H * 0.33
    t.lathe("Vaso", pot, [(0.0, 0.0), (W * 0.32, 0.0), (W * 0.45, ph), (W * 0.4, ph), (0.0, ph - 0.1)], seg=8)
    t.cyl("Caule", LEAF_DARK, H * 0.4, 0.06, pos=(0, ph + H * 0.2, 0), seg=4)
    rng = [(0.0, 0.66, 0.0), (-0.25, 0.55, 0.18), (0.25, 0.58, -0.15), (0.05, 0.8, 0.1), (-0.15, 0.75, -0.2)]
    for j, (dx, fy, dz) in enumerate(rng[:3]):
        t.blob("Folha", LEAF if j % 2 == 0 else lp.rgb(90, 190, 90), W * 0.28,
               pos=(dx * W, fy * H, dz * W), rot=(20 * (j - 2), 40 * j, 0), scale=(1.0, 0.45, 0.7), sub=1, seed=j)


# -- mesa, cadeiras e cama

def mesa(t, lv, k):
    """Mesa de jantar (tampo a 2,35; o que tem em cima vai até a caixa): de madeira com jarra de flores, redonda de toalha
    xadrez na Casa de Tijolo, comprida de toalha branca com castiçais e fruteira dourada no Sobrado."""
    W, D = t.W, t.D
    wood = TABLE[lv]
    th = 2.35
    if lv == 3:
        t.cyl("Pe", WOOD_DARK, th - 0.2, 0.2, pos=(0, (th - 0.2) / 2, 0), seg=8)
        t.lathe("Base", WOOD_DARK, [(0.0, 0.0), (0.9, 0.0), (0.2, 0.25), (0.0, 0.25)], seg=10)
        t.cyl("Toalha", RED, 0.3, W / 2, pos=(0, th - 0.25, 0), seg=16, material="Fabric")
        t.cyl("Toalha", WHITE, 0.06, W / 2 - 0.15, pos=(0, th - 0.07, 0), seg=16, material="Fabric")
    else:
        for x in (-W / 2 + 0.25, W / 2 - 0.25):
            for z in (-D / 2 + 0.25, D / 2 - 0.25):
                t.box("Pe", wood, (0.22, th - 0.2, 0.22), pos=(x, (th - 0.2) / 2, z))
        t.box("Tampo", wood, (W, 0.22, D), pos=(0, th - 0.11, 0), r=0.08)
        if lv == 4:
            t.box("Toalha", WHITE, (W * 0.5, 0.03, D - 0.2), pos=(0, th + 0.015, 0), material="Fabric")
    top = th + 0.03
    if lv == 4:
        for z in (-1.2, 1.2):
            t.cyl("Castical", GOLD, 0.5, 0.08, pos=(0, top + 0.25, z), seg=6, material="Metal")
            t.sphere("Vela", WARM, 0.1, pos=(0, top + 0.56, z), seg=5, rings=3, material="Neon")
        t.lathe("Fruteira", GOLD, [(0.0, top), (0.2, top), (0.55, top + 0.3), (0.0, top + 0.1)], seg=10, material="Metal")
        for j, c in enumerate((RED, ORANGE, GREEN)):
            t.sphere("Fruta", c, 0.16, pos=(-0.2 + j * 0.2, top + 0.3, -0.1 + (j % 2) * 0.2), seg=5, rings=3)
        return
    t.lathe("Jarra", lp.rgb(120, 200, 240), [(0.0, top), (0.2, top), (0.24, top + 0.4), (0.14, top + 0.5), (0.0, top + 0.5)],
            pos=(0.3, 0, 0.3), seg=8, material="Glass")
    t.blob("Flores", PINK, 0.2, pos=(0.3, top + 0.6, 0.3), sub=1, seed=7)
    t.cyl("Prato", WHITE, 0.05, 0.38, pos=(-0.4, top + 0.025, -0.4), seg=10)


def cadeira(t, lv, k):
    W, H, D = t.W, t.H, t.D
    wood = TABLE[lv]
    seat_y = 1.35
    for x in (-W / 2 + 0.15, W / 2 - 0.15):
        for z in (-D / 2 + 0.15, D / 2 - 0.15):
            t.box("Pe", wood, (0.16, seat_y, 0.16), pos=(x, seat_y / 2, z))
    t.box("Assento", wood, (W, 0.16, D), pos=(0, seat_y + 0.08, 0))
    t.box("Almofada", ACCENT[lv] if lv != 4 else lp.rgb(200, 60, 90), (W - 0.2, 0.14, D - 0.2), pos=(0, seat_y + 0.23, 0),
          material="Fabric")
    t.box("Encosto", wood, (W, H - seat_y - 0.16, 0.18), pos=(0, seat_y + 0.16 + (H - seat_y - 0.16) / 2, D / 2 - 0.09),
          r=0.08)


def cama(t, lv, k):
    """Cama: estrado de madeira, cabeceira redonda, colchão branco, cobertor da cor do nível com a dobra e os travesseiros."""
    W, H, D = t.W, t.H, t.D
    wood = {2: WOOD, 3: WOOD_LIGHT, 4: lp.rgb(250, 248, 244)}[lv]
    t.box("Estrado", wood, (W, 0.6, D - 0.3), pos=(0, 0.5, -0.15), r=0.12)
    for x in (-W / 2 + 0.2, W / 2 - 0.2):
        t.box("Pe", wood, (0.25, 0.25, 0.25), pos=(x, 0.125, -D / 2 + 0.3))
    t.slab("Cabeceira", wood, lp.rounded_outline([(-W / 2, 0.0), (W / 2, 0.0), (W / 2, H), (-W / 2, H)], [0, 0, 0.6, 0.6],
                                                 steps=3), 0.3, pos=(0, 0, D / 2 - 0.15), plane="XY", bevel=0.06)
    t.box("Colchao", WHITE, (W - 0.2, 0.45, D - 0.5), pos=(0, 1.0, -0.1), r=0.15, material="Fabric")
    t.box("Cobertor", BLANKET[lv], (W, 0.18, D * 0.62), pos=(0, 1.25, -D * 0.19 + 0.05), r=0.08, material="Fabric")
    t.box("Dobra", WHITE, (W + 0.02, 0.2, 0.4), pos=(0, 1.28, D * 0.12 + 0.05), r=0.08, material="Fabric")
    n = 2 if W > 3 else 1
    for i in range(n):
        x = 0 if n == 1 else (i - 0.5) * W * 0.48
        t.blob("Travesseiro", WHITE, 0.62, pos=(x, 1.38, D / 2 - 0.85), scale=(1.15, 0.36, 0.72), sub=2, seed=i)
    if lv == 4:
        t.box("Peseira", GOLD, (W - 0.4, 0.1, 0.3), pos=(0, 1.0, -D / 2 + 0.2), material="Metal")


def criado_mudo(t, lv, k):
    W, H, D = t.W, t.H, t.D
    wood = {2: WOOD_LIGHT, 3: WOOD, 4: lp.rgb(250, 248, 244)}[lv]
    t.box("Criado", wood, (W, H - 0.7, D - 0.1), pos=(0, (H - 0.7) / 2, 0.05), r=0.1)
    t.box("Gaveta", darker(wood, 0.9), (W - 0.25, 0.32, 0.05), pos=(0, H - 1.05, -D / 2 + 0.08))
    t.sphere("Puxador", GOLD, 0.06, pos=(0, H - 1.05, -D / 2 + 0.05), seg=5, rings=3)
    t.cyl("Abajurzinho", WOOD_DARK, 0.25, 0.05, pos=(0, H - 0.57, 0), seg=6)
    t.lathe("Cupula", lp.rgb(255, 230, 170), [(0.0, H - 0.05), (0.2, H - 0.05), (0.32, H - 0.45), (0.0, H - 0.45)], seg=8,
            material="Fabric")


def estante(t, lv, k):
    """Estante de livros (lombadas coloridas, um vaso e um porta-retrato)."""
    W, H, D = t.W, t.H, t.D
    wood = {2: WOOD, 3: WOOD_LIGHT}.get(lv, WOOD)
    for x in (-W / 2 + 0.1, W / 2 - 0.1):
        t.box("Estante", wood, (0.2, H, D), pos=(x, H / 2, 0), r=0.05)
    t.box("Estante", wood, (W, 0.2, D), pos=(0, H - 0.1, 0), r=0.05)
    t.box("Fundo", darker(wood, 0.8), (W - 0.2, H - 0.2, 0.08), pos=(0, H / 2, D / 2 - 0.04))
    shelves = 4
    colors = (RED, BLUE, YELLOW, GREEN, PURPLE, ORANGE, TEAL, PINK)
    for i in range(shelves):
        y = 0.1 + i * (H - 0.3) / shelves
        t.box("Estante", wood, (W - 0.3, 0.12, D - 0.1), pos=(0, y, 0))
        if i == 0:
            continue
        x = -W / 2 + 0.35
        j = 0
        while x < W / 2 - 0.6:
            bw = 0.22 + 0.08 * ((i + j) % 3)
            bh = 0.75 + 0.15 * ((i * 3 + j) % 3)
            if (i + j) % 7 == 5:
                t.blob("Vaso", lp.rgb(120, 200, 230), 0.25, pos=(x + 0.25, y + 0.3, 0), scale=(1, 1.3, 1), sub=1, seed=j)
                x += 0.6
            else:
                t.box("Livro", colors[(i * 3 + j) % len(colors)], (bw, bh, D - 0.35), pos=(x + bw / 2, y + 0.06 + bh / 2, 0))
                x += bw + 0.03
            j += 1


def luminaria(t, lv, k):
    """Luminária pendurada no forro: o fio, a cúpula e a lâmpada acesa."""
    H = t.H
    shade = {2: lp.rgb(240, 120, 60), 3: lp.rgb(64, 124, 222) if k == 0 else RED}[lv]
    t.cyl("Fio", INK, H - 1.0, 0.04, pos=(0, 1.0 + (H - 1.0) / 2, 0), seg=4)
    t.lathe("Cupula", shade, [(0.0, 1.15), (0.25, 1.1), (t.W / 2, 0.35), (t.W / 2 - 0.08, 0.3), (0.0, 0.95)], seg=10)
    t.sphere("Lampada", WARM, 0.26, pos=(0, 0.45, 0), seg=5, rings=3, material="Neon")


def lustre(t, lv, k):
    """Lustre dourado: a corrente, o aro, os braços com as velas acesas e os pingentes de cristal."""
    W, H = t.W, t.H
    r = W / 2 - 0.25
    t.cyl("Corrente", GOLD, H - 0.75, 0.05, pos=(0, 0.75 + (H - 0.75) / 2, 0), seg=4, material="Metal")
    t.lathe("Copa", GOLD, [(0.0, 0.2), (0.35, 0.35), (0.2, 0.8), (0.0, 0.8)], seg=6, material="Metal")
    t.torus("Aro", GOLD, r, 0.07, pos=(0, 0.45, 0), seg=8, tseg=3, material="Metal")
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        x, z = r * math.cos(ang), r * math.sin(ang)
        t.cyl("Vela", WHITE, 0.35, 0.07, pos=(x, 0.65, z), seg=4)
        t.sphere("Chama", WARM, 0.11, pos=(x, 0.9, z), seg=4, rings=3, material="Neon")
        t.lathe("Cristal", lp.rgb(210, 240, 255), [(0.0, 0.0), (0.09, 0.15), (0.0, 0.32)], pos=(x * 0.75, 0.0, z * 0.75),
                seg=4, material="Glass")


# -- quarto e cozinha

def guarda_roupa(t, lv, k):
    """Guarda-roupa de duas portas: a coroa em cima, os pés, os puxadores dourados (e o espelho no Sobrado)."""
    W, H, D = t.W, t.H, t.D
    wood = {3: WOOD, 4: lp.rgb(250, 248, 244)}[lv]
    t.box("Armario", wood, (W - 0.15, H - 0.55, D - 0.2), pos=(0, 0.3 + (H - 0.55) / 2, 0.1), r=0.15)
    t.box("Topo", darker(wood, 0.88), (W, 0.25, D - 0.05), pos=(0, H - 0.125, 0.025), r=0.08)
    for x in (-W / 2 + 0.25, W / 2 - 0.25):
        t.box("Pe", WOOD_DARK, (0.25, 0.3, 0.25), pos=(x, 0.15, -D / 2 + 0.35))
        t.box("Pe", WOOD_DARK, (0.25, 0.3, 0.25), pos=(x, 0.15, D / 2 - 0.3))
    front = -D / 2 + 0.2
    for s in (-1, 1):
        t.box("Porta", darker(wood, 0.93), (W / 2 - 0.25, H - 1.3, 0.06), pos=(s * W / 4, 0.3 + (H - 0.55) / 2, front - 0.02))
        t.box("Puxador", GOLD, (0.08, 0.7, 0.08), pos=(s * 0.25, 0.3 + (H - 0.55) / 2, front - 0.09), material="Metal")
    if lv == 4:
        t.box("Espelho", lp.rgb(200, 230, 245), (W / 2 - 0.7, H - 2.2, 0.03), pos=(-W / 4, 0.3 + (H - 0.55) / 2, front - 0.065))


def geladeira(t, lv, k):
    """Geladeira redonda: o corpo branco, o congelador em cima, os puxadores e os ímãs coloridos."""
    W, H, D = t.W, t.H, t.D
    body = WHITE if lv == 3 else lp.rgb(210, 220, 232)
    t.box("Geladeira", body, (W, H - 0.15, D - 0.2), pos=(0, 0.15 + (H - 0.15) / 2, 0.1), r=0.3,
          material="Metal" if lv == 4 else "")
    t.box("Rodape", GREY, (W - 0.3, 0.15, D - 0.3), pos=(0, 0.075, 0))
    split = H * 0.68
    t.box("Junta", GREY, (W - 0.1, 0.06, 0.05), pos=(0, split, -D / 2 + 0.195))
    for y0, y1 in ((0.6, split - 0.4), (split + 0.3, H - 0.4)):
        t.box("Puxador", STEEL, (0.12, y1 - y0, 0.12), pos=(W / 2 - 0.35, (y0 + y1) / 2, -D / 2 + 0.08), r=0.05,
              material="Metal")
    for j, (x, y, c) in enumerate(((-0.4, split + 0.8, RED), (0.1, split + 1.2, YELLOW), (-0.3, split - 0.9, BLUE),
                                   (0.2, split - 1.5, GREEN))):
        t.sphere("Ima", c, 0.13, pos=(x, y, -D / 2 + 0.18), scale=(1, 1, 0.4), seg=5, rings=3)
    t.box("Bilhete", lp.rgb(255, 250, 200), (0.55, 0.7, 0.02), pos=(-0.1, split - 1.4, -D / 2 + 0.19), rot=(0, 0, 6))


def armario(t, lv, k):
    """Bancada com armários embaixo (tampo a H - 0,6), a chaleira, a tábua e a fruteira em cima."""
    W, H, D = t.W, t.H, t.D
    body = lp.rgb(240, 120, 100) if lv == 3 else lp.rgb(60, 70, 90)
    top = lp.rgb(250, 250, 246) if lv == 3 else lp.rgb(240, 238, 232)
    th = H - 0.6
    t.box("Bancada", body, (W - 0.1, th - 0.3, D - 0.2), pos=(0, (th - 0.3) / 2, 0.1), r=0.1)
    t.box("Tampo", top, (W, 0.3, D), pos=(0, th - 0.15, 0), r=0.08, material="Marble" if lv == 4 else "")
    n = max(2, round(W / 1.3))
    for i in range(n):
        x = -W / 2 + (i + 0.5) * W / n
        t.box("Porta", darker(body, 1.1) if lv == 3 else lp.rgb(84, 96, 122), (W / n - 0.16, th - 0.65, 0.05),
              pos=(x, (th - 0.3) / 2, -D / 2 + 0.13))
        t.box("Puxador", STEEL if lv == 3 else GOLD, (0.4, 0.07, 0.07), pos=(x, th - 0.6, -D / 2 + 0.07), material="Metal")
    t.lathe("Chaleira", RED if lv == 3 else STEEL, [(0.0, th), (0.3, th), (0.32, th + 0.4), (0.12, th + 0.52), (0.0, th + 0.55)],
            pos=(-W / 2 + 0.55, 0, 0.1), seg=8, material="Metal")
    t.box("Tabua", WOOD_LIGHT, (0.9, 0.08, 0.6), pos=(0.2, th + 0.04, 0.05), r=0.03)
    t.lathe("Fruteira", lp.rgb(240, 200, 90), [(0.0, th), (0.15, th), (0.4, th + 0.25), (0.0, th + 0.08)],
            pos=(W / 2 - 0.6, 0, 0), seg=8)
    for j, c in enumerate((RED, YELLOW, GREEN)):
        t.sphere("Fruta", c, 0.13, pos=(W / 2 - 0.7 + j * 0.12, th + 0.25, (j % 2) * 0.1), seg=5, rings=3)


def pia(t, lv, k):
    """Pia (tampo a H - 0,9): o gabinete, o tampo com a cuba funda, a torneira e o escorredor de pratos."""
    W, H, D = t.W, t.H, t.D
    body = lp.rgb(240, 120, 100) if lv == 3 else lp.rgb(60, 70, 90)
    th = H - 0.9
    t.box("Gabinete", body, (W - 0.1, th - 0.25, D - 0.2), pos=(0, (th - 0.25) / 2, 0.1), r=0.1)
    t.box("Tampo", lp.rgb(250, 250, 246), (W, 0.25, D), pos=(0, th - 0.125, 0), r=0.08, material="Marble" if lv == 4 else "")
    t.box("Cuba", lp.rgb(170, 180, 192), (W * 0.45, 0.04, D - 0.6), pos=(-0.25, th + 0.005, 0.1), r=0.015, material="Metal")
    t.box("Cuba", lp.rgb(110, 120, 135), (W * 0.36, 0.03, D - 0.9), pos=(-0.25, th + 0.03, 0.1), material="Metal")
    t.sweep("Torneira", STEEL, [(-0.25, th, D / 2 - 0.3), (-0.25, th + 0.7, D / 2 - 0.3), (-0.25, th + 0.7, D / 2 - 0.75),
                                (-0.25, th + 0.5, D / 2 - 0.8)], 0.06, seg=5)
    t.box("Escorredor", STEEL, (0.9, 0.12, 1.0), pos=(W / 2 - 0.55, th + 0.06, 0.1), material="Metal")
    for j in range(3):
        t.cyl("Prato", (WHITE, SKY, YELLOW)[j], 0.06, 0.38, pos=(W / 2 - 0.55, th + 0.5, -0.15 + j * 0.25), rot=(90, 0, 0),
              seg=8)
    t.box("Porta", darker(body, 1.1) if lv == 3 else lp.rgb(84, 96, 122), (W - 0.3, th - 0.65, 0.05),
          pos=(0, (th - 0.25) / 2, -D / 2 + 0.13))
    t.box("Puxador", STEEL, (1.0, 0.07, 0.07), pos=(0, th - 0.55, -D / 2 + 0.07), material="Metal")


def fogao(t, lv, k):
    """Fogão (até H - 0,3; a panela em cima): a mesa preta com 4 bocas (uma acesa), o forno, os botões e a panela."""
    W, H, D = t.W, t.H, t.D
    body = WHITE if lv == 3 else STEEL
    fh = H - 0.3
    t.box("Fogao", body, (W, fh - 0.2, D - 0.15), pos=(0, (fh - 0.2) / 2, 0.075), r=0.12, material="Metal" if lv == 4 else "")
    t.box("Mesa", INK, (W - 0.1, 0.12, D - 0.25), pos=(0, fh - 0.26, 0.075))
    for i, (x, z) in enumerate(((-0.45, -0.35), (0.45, -0.35), (-0.45, 0.45), (0.45, 0.45))):
        t.cyl("Boca", DARK, 0.06, 0.26, pos=(x, fh - 0.17, z), seg=6)
        if i == 1:
            t.torus("Fogo", lp.rgb(80, 160, 255), 0.2, 0.05, pos=(x, fh - 0.12, z), seg=8, tseg=3, material="Neon")
    front = -D / 2 + 0.15
    t.box("Forno", INK, (W - 0.5, fh * 0.42, 0.05), pos=(0, fh * 0.4, front - 0.02))
    t.box("Puxador", STEEL, (W - 0.6, 0.08, 0.08), pos=(0, fh * 0.66, front - 0.07), material="Metal")
    for j in range(3):
        t.cyl("Botao", INK, 0.08, 0.1, pos=(-0.45 + j * 0.45, fh - 0.48, front - 0.04), rot=(90, 0, 0), seg=4)
    t.lathe("Panela", RED, [(0.0, fh - 0.1), (0.32, fh - 0.1), (0.34, fh + 0.25), (0.0, fh + 0.25)], pos=(-0.45, 0, -0.35),
            seg=10, material="Metal")


def coifa(t, lv, k):
    """Coifa de inox em cima do fogão, com a luz acesa embaixo e o duto até o forro."""
    W, H, D = t.W, t.H, t.D
    t.box("Coifa", STEEL, (W, 0.5, D), pos=(0, 0.25, 0), r=0.12, material="Metal")
    t.box("Duto", STEEL, (W * 0.45, H - 0.5, D * 0.5), pos=(0, 0.5 + (H - 0.5) / 2, D * 0.25), r=0.06, material="Metal")
    t.box("Luz", WARM, (0.5, 0.03, 0.3), pos=(0, 0.015, -0.2), material="Neon")


def divisoria(t, lv, k):
    estante(t, lv, k)


def ilha(t, lv, k):
    """Ilha da cozinha (tampo de mármore a H - 1): a fruteira dourada e o vaso de flores."""
    W, H, D = t.W, t.H, t.D
    th = H - 1.0
    t.box("Ilha", lp.rgb(60, 70, 90), (W - 0.2, th - 0.3, D - 0.2), pos=(0, (th - 0.3) / 2, 0), r=0.1)
    t.box("Tampo", lp.rgb(245, 244, 240), (W, 0.3, D), pos=(0, th - 0.15, 0), r=0.1, material="Marble")
    t.lathe("Fruteira", GOLD, [(0.0, th), (0.2, th), (0.5, th + 0.3), (0.0, th + 0.1)], pos=(0.6, 0, 0), seg=10,
            material="Metal")
    for j, c in enumerate((RED, ORANGE, GREEN, YELLOW, RED)):
        t.sphere("Fruta", c, 0.15, pos=(0.4 + (j % 3) * 0.2, th + 0.3, -0.15 + (j // 3) * 0.3), seg=5, rings=3)
    t.lathe("Vaso", lp.rgb(120, 200, 240), [(0.0, th), (0.18, th), (0.22, th + 0.45), (0.0, th + 0.45)], pos=(-0.9, 0, 0),
            seg=8, material="Glass")
    t.blob("Flores", PINK, 0.28, pos=(-0.9, th + 0.68, 0), sub=1, seed=9)


def banqueta(t, lv, k):
    r = t.W / 2
    t.cyl("Base", INK, 0.12, r - 0.1, pos=(0, 0.06, 0), seg=8)
    t.cyl("Haste", STEEL, 1.75, 0.09, pos=(0, 0.95, 0), seg=6, material="Metal")
    t.torus("Apoio", STEEL, r - 0.15, 0.04, pos=(0, 0.75, 0), seg=6, tseg=3, material="Metal")
    t.lathe("Assento", lp.rgb(200, 60, 90), [(0.0, 1.85), (r - 0.05, 1.85), (r, 2.15), (0.0, 2.3)], seg=8,
            material="Fabric")


def cabideiro(t, lv, k):
    H = t.H
    t.lathe("Base", WOOD_DARK, [(0.0, 0.0), (0.45, 0.0), (0.12, 0.25), (0.0, 0.25)], seg=8)
    t.cyl("Haste", WOOD_DARK, H - 0.5, 0.07, pos=(0, 0.25 + (H - 0.5) / 2, 0), seg=6)
    t.sphere("Topo", WOOD_DARK, 0.13, pos=(0, H - 0.2, 0), seg=5, rings=3)
    for a in range(4):
        ang = a * math.pi / 2 + 0.4
        t.sweep("Gancho", GOLD, [(0, H - 0.6, 0), (0.35 * math.cos(ang), H - 0.4, 0.35 * math.sin(ang))], 0.035, seg=4)
    t.blob("Casaco", lp.rgb(170, 60, 60), 0.35, pos=(0.18, H - 1.5, 0.05), scale=(0.9, 2.2, 0.7), sub=1, seed=3)
    t.cyl("Chapeu", INK, 0.12, 0.32, pos=(-0.2, H - 0.55, 0.1), rot=(0, 0, 25), seg=8)
    t.cyl("Chapeu", INK, 0.3, 0.2, pos=(-0.25, H - 0.4, 0.1), rot=(0, 0, 25), seg=8)


def escada(t, lv, k):
    """Escada de madeira até o teto (sobe para -x, encostada na parede do fundo): 10 degraus (a Hitbox é a rampa pelas
    pontas), o espelho de cada degrau, a lateral do lado da sala (+z) com a portinha do armarinho embaixo e o corrimão em
    balaústres na beira."""
    W, H, D = t.W, t.H, t.D  # facing -z: o frame do item é o da casa (W em x, D em z)
    n = 10
    run, rise = W / n, H / n
    wood, step_c = WOOD_DARK, WOOD_LIGHT
    for i in range(n):
        x1 = W / 2 - i * run  # a ponta do degrau (do lado de baixo)
        y = (i + 1) * rise
        t.box("Degrau", step_c, (run, 0.16, D - 0.5), pos=(x1 - run / 2, y - 0.08, -0.1))
        t.box("Espelho", WHITE, (0.08, rise - 0.16, D - 0.6), pos=(x1 - 0.06, y - rise / 2 - 0.08, -0.1))
    prof = [(W / 2, 0.0), (-W / 2, 0.0), (-W / 2, H - 0.3), (W / 2, rise * 0.5)]
    t.prism("Lateral", wood, prof, 0.2, pos=(0, 0, D / 2 - 0.25), plane="XY")
    t.box("Portinha", lp.rgb(240, 236, 228), (1.6, 2.4, 0.06), pos=(-2.4, 1.3, D / 2 - 0.12), r=0.025)
    t.sphere("Puxador", GOLD, 0.07, pos=(-1.8, 1.3, D / 2 - 0.06), seg=5, rings=3)
    for i in range(0, n, 2):
        x = W / 2 - (i + 0.5) * run
        y = (i + 1) * rise
        if y + 2.4 <= H:
            t.cyl("Balaustre", WHITE, 2.4, 0.06, pos=(x, y + 1.2, D / 2 - 0.4), seg=4)
    a = (W / 2 - 0.5 * run, rise + 2.4, D / 2 - 0.4)
    b = (W / 2 - (n - 1.5) * run, (n - 1) * rise + 2.4, D / 2 - 0.4)
    if b[1] > H - 0.1:
        f = (H - 0.1 - a[1]) / (b[1] - a[1])
        b = (a[0] + (b[0] - a[0]) * f, H - 0.1, b[2])
    t.sweep("Corrimao", wood, [a, b], 0.1, seg=6)
    t.cyl("Pilar", wood, 3.0, 0.16, pos=(W / 2 - 0.2, 1.5 + rise * 0.3, D / 2 - 0.4), seg=8)
    t.sphere("Pilar", GOLD, 0.2, pos=(W / 2 - 0.2, 3.1 + rise * 0.3, D / 2 - 0.4), seg=6, rings=4, material="Metal")


DRAW = dict(
    TapeteCofre=tapete_cofre, Tapete=tapete, PisoCozinha=piso_cozinha,
    Colchao=colchao, Caixote=caixote, Lampiao=lampiao, Toco=toco, Fogareiro=fogareiro, Prateleira=prateleira, Balde=balde,
    Vassoura=vassoura, Cartaz=cartaz,
    Sofa=sofa, Poltrona=poltrona, MesaCentro=mesa_centro, TV=tv, Abajur=abajur, Quadro=quadro, Planta=planta,
    Mesa=mesa, Cadeira=cadeira, Cama=cama, CriadoMudo=criado_mudo, Estante=estante, Luminaria=luminaria, Lustre=lustre,
    GuardaRoupa=guarda_roupa, Geladeira=geladeira, Armario=armario, Pia=pia, Fogao=fogao, Coifa=coifa,
    Divisoria=divisoria, Ilha=ilha, Banqueta=banqueta, Cabideiro=cabideiro, Escada=escada,
)


def build():
    return [House(lv).build() for lv in (1, 2, 3, 4)]


if __name__ == "__main__":
    lp.run(build)
