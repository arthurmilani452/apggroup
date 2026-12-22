"""Fachadas das 5 lojas (fase 3, Task 17, spec A.6b e A.10): FachadaPastelaria, FachadaQuiosque, FachadaPosto,
FachadaEletronicos e FachadaJoalheria, a casca inteira de cada loja no tamanho da Task 16c, por fora e por dentro, no
lugar da casca em blocos (o Model Shell do shops.py).

Frame da âncora (shops.py): o mesmo do interior (Task 9), origem no chão da frente da loja, no meio, em
(xc, FLOOR_TOP, s·EDGE), giro 0 do lado s = +1 e 180 do lado s = −1: x = s·u, z = d (a calçada em z < 0). As medidas
saem do gerador (shops.frame_parts, a loja montada de verdade), então o modelo e a versão em blocos andam juntos.

No jogo a casca em blocos continua lá, colidindo e quase invisível (o Swaps deixa a estrutura em WallModelAlpha); por
isso o modelo a embrulha: as paredes 0,05 mais grossas para fora e para dentro, o piso 0,02 acima, o forro 0,05 abaixo
do telhado, a divisória e as faixas da base embrulhadas. Ficam livres (o teste test_facade_models_leave_gameplay_free
confere): a passagem da porta da frente (a Task 19 põe a porta), o vão das vitrines (o vidro Vidro_..._Glass, que a âncora
deixa transparente), o vão da divisória, o balcão e o caixa até o teto, os postos de segurança, as câmeras, os lasers, a
porta dos fundos, o alarme e o meio dos três ambientes (o interior da Task 9 e as vitrines de itens da Task 18).

Cada loja (desenho animado: cantos chanfrados, formas redondas, cor forte):
  - comum: paredes com rodapé de fora, cornija redonda e pilastras nas quinas, molduras redondas e peitoris nas
    vitrines, portal da porta, telhado de beiral redondo com platibanda, o portal da porta dos fundos com a luminária;
    por dentro, o forro das paredes com rodapé e sanca, o piso com o desenho da loja, o forro do teto com luminárias e a
    divisória com os batentes do vão;
  - Pastelaria: azulejo xadrez vermelho e branco embaixo das vitrines e no piso, toldo redondo listrado com a franja, o
    pastel gigante dourado de borda franzida no telhado (com o vapor), a placa redonda de bandeira na quina e o cavalete
    do cardápio;
  - Quiosque: tábuas brancas de cabana, postes de bambu nas quinas, o telhado de palha em três saias com a franja, o coco
    gigante com canudo e guarda-chuvinha, as pranchas encostadas, a boia na parede e as estrelas-do-mar;
  - Posto: a loja de conveniência de beira de estrada: faixa verde da fachada, toldos laranja, o totem de preços (o "$" é
    o texto da placa em blocos, na frente do modelo), a pilha de pneus, a caixa de gelo, os tambores e o copo gigante de
    refrigerante no telhado;
  - Eletrônicos: a loja de neon: a parede escura com o contorno de neon, as molduras de neon das vitrines, a marquise da
    porta, as trilhas de circuito, o raio de neon numa moldura e o notebook gigante no telhado;
  - Joalheria: mármore com veios e acabamento dourado, as colunas da porta com o frontão e o diamante no meio, os toldos
    verdes, o tapete vermelho com os pedestais e a corda, os topiários em vasos dourados e o diamante gigante no telhado.

Rodar: python3 avenida/art/blender/build_all.py Fachadas"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import shops  # noqa: E402
from CasasBase import rects  # noqa: E402

FACADE_TRIS = 8000
GROW = 0.05  # o modelo embrulha a casca em blocos por tanto
FLOOR_LIFT = 0.02  # o piso do modelo fica tanto acima do de blocos
SINK = -0.3  # as paredes descem até aqui (abaixo do chão)
VIEW = (0.75, 0.55, -1.25)  # da calçada (−z), de lado e de cima
SHARP = math.radians(50)
SCALLOP = 1.1  # raio máximo das meias-luas da franja dos toldos

WHITE = lp.rgb(250, 250, 247)
CREAM = lp.rgb(255, 238, 200)
INK = lp.rgb(30, 30, 40)
DARK = lp.rgb(52, 54, 66)
GREY = lp.rgb(140, 144, 156)
STEEL = lp.rgb(196, 200, 210)
GLASS = lp.rgb(176, 226, 248)
WARM = lp.rgb(255, 222, 160)  # luz quente (Neon)
RED = lp.rgb(222, 52, 46)
RED_DARK = lp.rgb(170, 36, 36)
ORANGE = lp.rgb(255, 146, 48)
YELLOW = lp.rgb(255, 206, 60)
GOLD = lp.rgb(255, 196, 58)
GREEN = lp.rgb(64, 168, 86)
LEAF = lp.rgb(70, 160, 72)
LEAF_DARK = lp.rgb(40, 120, 60)
TEAL = lp.rgb(46, 214, 200)
CYAN = lp.rgb(46, 230, 214)
PINK = lp.rgb(255, 111, 181)
PURPLE = lp.rgb(163, 91, 255)
BLUE = lp.rgb(58, 128, 236)
WOOD = lp.rgb(170, 112, 64)
WOOD_LIGHT = lp.rgb(222, 178, 118)
NEON = "Neon"
METAL = "Metal"

# a cara de cada loja: parede de fora, acabamento (rodapé, cornija, pilastras, molduras, portal), telhado, platibanda,
# piso, forro das paredes, rodapé e sanca de dentro, teto e luz
LOOK = {
    "Pastelaria": dict(wall=lp.rgb(255, 228, 156), base=RED_DARK, trim=RED, frame=WHITE, roof=lp.rgb(206, 54, 46),
                       parapet=WHITE, floor=WHITE, inner=lp.rgb(255, 244, 222), inner_base=RED, crown=WHITE,
                       ceiling=lp.rgb(255, 250, 240), light=WARM, sill=WHITE, door=RED),
    "Quiosque": dict(wall=lp.rgb(250, 250, 246), base=lp.rgb(36, 170, 160), trim=TEAL, frame=TEAL, roof=lp.rgb(204, 160, 92),
                     parapet=None, floor=lp.rgb(214, 168, 108), inner=lp.rgb(226, 248, 246), inner_base=WOOD,
                     crown=WHITE, ceiling=lp.rgb(240, 222, 186), light=WARM, sill=WHITE, door=TEAL),
    "Posto": dict(wall=lp.rgb(226, 146, 100), base=lp.rgb(120, 70, 50), trim=lp.rgb(250, 240, 214), frame=lp.rgb(48, 140, 76),
                  roof=lp.rgb(174, 92, 66), parapet=lp.rgb(48, 140, 76), floor=lp.rgb(236, 232, 222),
                  inner=lp.rgb(255, 246, 228), inner_base=lp.rgb(48, 140, 76), crown=lp.rgb(250, 240, 214),
                  ceiling=lp.rgb(250, 248, 242), light=lp.rgb(230, 246, 255), sill=lp.rgb(250, 240, 214),
                  door=lp.rgb(48, 140, 76)),
    "Eletronicos": dict(wall=lp.rgb(36, 36, 52), base=lp.rgb(22, 22, 32), trim=lp.rgb(62, 58, 90), frame=CYAN,
                        roof=lp.rgb(28, 28, 40), parapet=lp.rgb(62, 58, 90), floor=lp.rgb(40, 38, 56),
                        inner=lp.rgb(58, 48, 92), inner_base=CYAN, crown=PURPLE, ceiling=lp.rgb(30, 28, 44),
                        light=lp.rgb(210, 240, 255), sill=lp.rgb(62, 58, 90), door=lp.rgb(62, 58, 90)),
    "Joalheria": dict(wall=lp.rgb(248, 246, 240), base=lp.rgb(36, 96, 60), trim=GOLD, frame=GOLD, roof=lp.rgb(238, 236, 230),
                      parapet=GOLD, floor=lp.rgb(250, 248, 244), inner=lp.rgb(36, 96, 60), inner_base=GOLD, crown=GOLD,
                      ceiling=lp.rgb(252, 250, 244), light=WARM, sill=lp.rgb(248, 246, 240), door=GOLD),
}


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def half_disc_up(r, steps=8, cx=0.0, cy=0.0):
    """Meia lua para cima (o pastel): pontos (x, y) do meio círculo de cima, de raio r, com o lado reto embaixo."""
    return [(cx + r * math.cos(math.pi * k / steps), cy + r * math.sin(math.pi * k / steps)) for k in range(steps + 1)]


def half_disc_down(r, steps=5):
    """Meia lua para baixo (a franja do toldo)."""
    return [(r * math.cos(math.pi + math.pi * k / steps), r * math.sin(math.pi + math.pi * k / steps)) for k in range(steps + 1)]


def star_outline(r_out, r_in, n=5):
    return [((r_out if k % 2 == 0 else r_in) * math.cos(math.pi / 2 + math.pi * k / n),
             (r_out if k % 2 == 0 else r_in) * math.sin(math.pi / 2 + math.pi * k / n)) for k in range(2 * n)]


def shape_thatch(bm, hx0, hz0, hx1, hz1, h, waves=0, scallop=0.0, n=48, e=5.0, caps=("bottom", "top")):
    """Saia de palha retangular: superelipse de meias larguras (hx0, hz0) em y = 0 e (hx1, hz1) em y = h, a borda de
    baixo com `waves` ondas de `scallop` para baixo (a franja); tampas embaixo e em cima, as que estão em `caps` (a camada
    que a de cima cobre não precisa delas)."""
    def ring(hx, hz, y, wavy):
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s = math.cos(a), math.sin(a)
            x, z = hx * math.copysign(abs(c) ** (2 / e), c), hz * math.copysign(abs(s) ** (2 / e), s)
            dy = -scallop * abs(math.sin(waves * math.pi * k / n)) ** 0.6 if wavy else 0.0
            out.append(bm.verts.new((x, y + dy, z)))
        return out

    low, high = ring(hx0, hz0, 0.0, waves > 0), ring(hx1, hz1, h, False)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((low[k], low[k2], high[k2], high[k]))
    if "bottom" in caps:
        bm.faces.new(list(reversed(low)))
    if "top" in caps:
        bm.faces.new(high)


class Facade:
    """A fachada de uma loja: o Model, as medidas da loja montada e as contas da casca."""

    def __init__(self, sid):
        self.sid, self.s = sid, shops.SIDE[sid]
        self.look = LOOK[sid]
        self.W, self.D = shops.size(sid)
        self.t = shops.scale(sid)  # a grossura das paredes
        self.H = shops.H
        self.parts = shops.frame_parts(sid)
        self.m = lp.Model(f"Fachada{sid}", limit=FACADE_TRIS, view=VIEW, sharp=SHARP)
        self.m.pivot()
        op = shops.window_opening(sid)
        (self.o0, self.o1), (self.h0, self.h1) = op["u"], op["y"]
        self.door = shops.DOOR
        self.door_top = self.box("Shell/Lintel")[0][1]
        self.roof_lo, self.roof_hi = self.box("Shell/Roof")
        self.ceil = self.roof_lo[1] - GROW  # o forro do teto
        walls = self.all_boxes("Shell/Partition")
        self.mid = (walls[0][0][2] + walls[0][1][2]) / 2  # o meio da divisória (z)
        self.pass_x = sorted(self.s * u for u in shops.PASSAGE)  # o vão da divisória (x)
        self.inner = self.W / 2 - self.t  # o lado de dentro das paredes dos lados (x)
        self.back_in = self.D - self.t  # o lado de dentro da parede do fundo (z)

    # -- as peças da loja montada (shops.frame_parts)

    def all_boxes(self, path):
        """As caixas (lo, hi) das peças da loja com esse caminho, no frame da âncora."""
        return [self.boxes_of(p) for p in self.parts if p["path"] == path]

    def box(self, path):
        boxes = self.all_boxes(path)
        assert len(boxes) == 1, (self.sid, path, len(boxes))
        return boxes[0]

    def busy(self):
        """Caixas (lo, hi) do que pendura do teto ou encosta nele (câmeras, a luz do caixa, as luminárias e o lustre do
        interior), para as luminárias do forro não baterem."""
        out = []
        for p in self.parts:
            name = p["path"].split("/")[-1]
            if p["path"].startswith("Cameras/") or name.startswith(("Lens", "Pendant", "Counter", "Register")) or \
                    p["path"].startswith(f"Interior{self.sid}/") and p["pos"][1] + p["size"][1] / 2 > 12:
                out.append(self.boxes_of(p))
        return out

    @staticmethod
    def boxes_of(p):
        half = [v / 2 for v in p["size"]]
        lo, hi = [], []
        for a in range(3):
            ext = sum(abs(p["rot"][3 * a + k]) * half[k] for k in range(3))
            lo.append(p["pos"][a] - ext)
            hi.append(p["pos"][a] + ext)
        return lo, hi

    # -- formas

    def rbox(self, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, seg=1, material=""):
        bevel = min(bevel, 0.45 * min(size))
        self.m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel, segments=seg)

    def span(self, label, color, x0, x1, y0, y1, z0, z1, bevel=0.0, seg=1, material=""):
        """Caixa de x0 a x1, y0 a y1, z0 a z1."""
        self.rbox(label, color, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), bevel=bevel,
                  seg=seg, material=material)

    def cyl(self, label, color, length, radius, pos, rot=(0, 0, 0), axis="Y", radius2=None, seg=12, bevel=0.0, material=""):
        self.m.cylinder(label, color, length, radius, pos=pos, rot=rot, axis=axis, radius2=radius2, segments=seg,
                        bevel=bevel, material=material)

    def awning(self, x0, x1, y_top, depth, drop, colors, n, th=0.35, steps=4, z0=0.0, scallops=True, valance=None):
        """Toldo redondo listrado de x0 a x1 preso na parede (z0) em y_top, que avança `depth` para a calçada caindo
        `drop` numa curva (a frente redonda); cada listra é uma peça e a franja de meias-luas fica embaixo da frente."""
        w = (x1 - x0) / n
        outer = [(z0 - depth * math.sin(math.pi / 2 * k / steps), y_top - drop + drop * math.cos(math.pi / 2 * k / steps))
                 for k in range(steps + 1)]
        inner = [(z0 - (depth - th) * math.sin(math.pi / 2 * k / steps), y_top - drop + (drop - th) * math.cos(math.pi / 2 * k / steps))
                 for k in range(steps + 1)]
        inner[0] = (z0, y_top - th)
        outline = outer + list(reversed(inner))
        for k in range(n):
            x = x0 + w * (k + 0.5)
            c = colors[k % len(colors)]
            self.m.prism("Toldo", c, outline, w + 0.01, pos=(x, 0, 0), plane="ZY")
            if scallops:  # meias-luas de no máximo SCALLOP de raio
                c2 = valance or colors[(k + 1) % len(colors)]
                ns = max(1, math.ceil(w / (2 * SCALLOP)))
                for j in range(ns):
                    self.m.prism("Toldo", c2, half_disc_down(w / (2 * ns) - 0.02, steps=3), 0.18,
                                 pos=(x - w / 2 + w * (j + 0.5) / ns, y_top - drop + 0.02, z0 - depth + 0.12), plane="XY")
        # as pontas redondas: um tubo em cada lado, na borda da curva
        for x in (x0, x1):
            pts = [(x, y, z) for z, y in outer]
            self.m.sweep("Toldo", colors[0], pts, 0.22, segments=5)

    # -- a casca de fora

    def walls(self):
        """As paredes de fora (cor da parede), embrulhando as de blocos, com o vão da porta e das vitrines."""
        W, D, t, H, g = self.W, self.D, self.t, self.H, GROW
        color = self.look["wall"]
        holes = [(-self.door + g, self.door - g, SINK - 1, self.door_top - g)]
        for k in (-1, 1):
            a, b = sorted((k * self.o0, k * self.o1))
            holes.append((a + g, b - g, self.h0 + g, self.h1 - g))
        x_in = W / 2 - t - g
        for a, b, y0, y1 in rects(-x_in, x_in, SINK, H, holes):
            self.span("Parede", color, a, b, y0, y1, -g, t + g)
        self.span("Parede", color, -x_in, x_in, SINK, H, D - t - g, D + g)
        for x0, x1 in ((-W / 2 - g, -W / 2 + t + g), (W / 2 - t - g, W / 2 + g)):
            self.span("Parede", color, x0, x1, SINK, H, -g, D + g)

    def plinth(self, color=None, h=2.5, front=None, bevel=0.22):
        """O rodapé de fora: embrulha as faixas da base (Skirt) na frente e dá a volta no prédio."""
        W, D, g = self.W, self.D, GROW
        color = color or self.look["base"]
        skirt = self.box("Shell/Skirt0")
        front = front or (-skirt[0][2] + 0.1)  # quanto sai da parede na frente
        top = max(h, skirt[1][1] + g)
        x_door = self.door + 1.9
        for k in (-1, 1):
            a, b = sorted((k * x_door, k * (W / 2 + 0.4)))
            self.span("Base", color, a, b, SINK, top, -front, 0.2, bevel=bevel)
        for k in (-1, 1):
            a, b = sorted((k * (W / 2 - 0.2), k * (W / 2 + 0.4)))
            self.span("Base", color, a, b, SINK, top, -0.4, D + 0.4, bevel=bevel)
        self.span("Base", color, -W / 2 - 0.4, W / 2 + 0.4, SINK, top, D - 0.2, D + 0.4, bevel=bevel)

    def cornice(self, color=None, y0=15.9, out=0.7, bevel=0.35):
        """A cornija redonda em volta do alto das paredes."""
        W, D, H = self.W, self.D, self.H
        color = color or self.look["trim"]
        y1 = H - 0.02
        self.span("Cornija", color, -W / 2 - out, W / 2 + out, y0, y1, -out, 0.4, bevel=bevel, seg=2)
        for k in (-1, 1):
            a, b = sorted((k * (W / 2 - 0.4), k * (W / 2 + out)))
            self.span("Cornija", color, a, b, y0, y1, -out, D + out, bevel=bevel, seg=2)
        self.span("Cornija", color, -W / 2 - out, W / 2 + out, y0, y1, D - 0.4, D + out, bevel=bevel, seg=2)

    def pilasters(self, color=None, w=2.6, top=15.9, cap=None):
        """As pilastras redondas nas quatro quinas."""
        color = color or self.look["trim"]
        for kx in (-1, 1):
            for z in (0.0, self.D):
                x = kx * self.W / 2
                self.rbox("Pilastra", color, (w, top - SINK, w), (x, (top + SINK) / 2, z), bevel=0.5, seg=2)
                if cap:
                    self.rbox("Pilastra", cap, (w + 0.6, 0.7, w + 0.6), (x, top - 0.35, z), bevel=0.25, seg=1)

    def windows(self, frame=None, sill=None, tube=0.55, neon=False):
        """O vidro (Vidro, transparente pela âncora) embrulhando o de blocos, a moldura redonda em volta do vão e o
        peitoril embaixo."""
        frame = frame or self.look["frame"]
        sill = sill or self.look["sill"]
        for k in (0, 1):
            glo, ghi = self.box(f"Shell/Window{k}")
            self.span("Vidro", GLASS, glo[0] - GROW, ghi[0] + GROW, glo[1] - GROW, ghi[1] + GROW, glo[2] - GROW, ghi[2] + GROW,
                      material="Glass")
            cx = (glo[0] + ghi[0]) / 2
            corner = 0.6  # a curva da quina entra 0,3 de corner para dentro: a moldura fica fora do vão
            hw, hh = (self.o1 - self.o0) / 2 + tube + 0.3 * corner + 0.05, (self.h1 - self.h0) / 2 + tube + 0.3 * corner + 0.05
            cy = (self.h0 + self.h1) / 2
            z = glo[2] - GROW - tube * 0.6
            pts = lp.rounded_outline([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)], corner, steps=2)
            self.m.loop("Moldura", frame, [(cx + x, cy + y, z) for x, y in pts], tube, depth_radius=tube * 0.7,
                        normal=(0, 0, 1), segments=6, material=NEON if neon else "")
            self.span("Peitoril", sill, cx - hw - 0.6, cx + hw + 0.6, self.h0 - 0.75, self.h0 - 0.05, glo[2] - GROW - 1.5, 0.0,
                      bevel=0.25)

    def door_frame(self, color=None, w=1.8, out=0.8, top=1.8):
        """O portal da porta da frente: os batentes e a verga, na frente da parede, fora do vão."""
        color = color or self.look["door"]
        d, y1 = self.door, self.door_top
        for k in (-1, 1):
            a, b = sorted((k * d, k * (d + w)))
            self.span("Portal", color, a, b, SINK, y1 + top, -out, 0.0, bevel=0.3)
        self.span("Portal", color, -d - w, d + w, y1, y1 + top, -out, 0.0, bevel=0.3)
        # a soleira, um degrauzinho acima da calçada
        self.span("Soleira", GREY, -d - 0.6, d + 0.6, -0.25, 0.14, -1.4, self.t + 0.3, bevel=0.06)

    def roof(self, color=None, parapet=None, bevel=0.6):
        """O telhado embrulhando o de blocos, com o beiral redondo, e a platibanda baixa na beira."""
        color = color or self.look["roof"]
        lo, hi = self.roof_lo, self.roof_hi
        g = GROW
        self.span("Telhado", color, lo[0] - g, hi[0] + g, lo[1] - g, hi[1] + g, lo[2] - g, hi[2] + g, bevel=bevel, seg=2)
        parapet = self.look["parapet"] if parapet is None else parapet
        if parapet:
            y0, y1, w = hi[1] - 0.2, hi[1] + 1.3, 1.1
            self.span("Platibanda", parapet, lo[0] - g, hi[0] + g, y0, y1, lo[2] - g, lo[2] + w, bevel=0.4)
            self.span("Platibanda", parapet, lo[0] - g, hi[0] + g, y0, y1, hi[2] - w, hi[2] + g, bevel=0.4)
            for x0, x1 in ((lo[0] - g, lo[0] + w), (hi[0] - w, hi[0] + g)):
                self.span("Platibanda", parapet, x0, x1, y0, y1, lo[2] + w - 0.2, hi[2] - w + 0.2, bevel=0.4)

    def back_door(self, color=None, lamp=None):
        """O portal em volta da porta dos fundos (que é do jogo e fica como está) e a luminária em cima."""
        color = color or self.look["door"]
        lo, hi = self.box("BackDoor")
        z0, z1 = self.D + GROW, self.D + 0.9
        x0, x1 = lo[0] - 0.35, hi[0] + 0.35
        for a, b in ((x0 - 1.4, x0), (x1, x1 + 1.4)):
            self.span("Portal", color, a, b, SINK, hi[1] + 1.8, z0, z1, bevel=0.3)
        self.span("Portal", color, x0 - 1.4, x1 + 1.4, hi[1] + 0.35, hi[1] + 1.8, z0, z1, bevel=0.3)
        cx = (lo[0] + hi[0]) / 2
        self.rbox("Lampada", DARK, (2.4, 0.5, 1.4), (cx, hi[1] + 3.0, self.D + 0.7), bevel=0.2)
        self.rbox("Lampada", lamp or WARM, (1.8, 0.5, 1.0), (cx, hi[1] + 2.6, self.D + 0.8), bevel=0.2, material=NEON)

    # -- a casca de dentro

    def inside(self):
        """O forro das paredes (com o vão da porta e das vitrines), o rodapé, a sanca, o piso, o forro do teto e a
        divisória embrulhada com os batentes do vão."""
        lk, g, t = self.look, GROW, self.t
        lin = 0.04
        xa, xb, za, zb = -self.inner + g, self.inner - g, t + g, self.back_in - g
        y0, y1 = FLOOR_LIFT, self.ceil
        front_holes = [(-self.door + g, self.door - g, -9, self.door_top - g)]
        for k in (-1, 1):
            a, b = sorted((k * self.o0, k * self.o1))
            front_holes.append((a + g, b - g, self.h0 + g, self.h1 - g))
        for a, b, ya, yb in rects(xa, xb, y0, y1, front_holes):
            self.span("Forro", lk["inner"], a, b, ya, yb, za, za + lin)
        self.span("Forro", lk["inner"], xa, xb, y0, y1, zb - lin, zb)
        for x0, x1 in ((xa, xa + lin), (xb - lin, xb)):
            self.span("Forro", lk["inner"], x0, x1, y0, y1, za, zb)
        # rodapé e sanca: na frente, dos lados da porta; dos lados e no fundo, inteiros
        base, crown = lk["inner_base"], lk["crown"]
        for k in (-1, 1):
            a, b = sorted((k * (self.door + 0.1), k * (xb - 0.1)))
            self.span("Rodape", base, a, b, y0, y0 + 0.9, za + lin, za + lin + 0.18)
        self.span("Rodape", base, xa + 0.1, xb - 0.1, y0, y0 + 0.9, zb - lin - 0.18, zb - lin)
        for x0, x1 in ((xa + lin, xa + lin + 0.18), (xb - lin - 0.18, xb - lin)):
            self.span("Rodape", base, x0, x1, y0, y0 + 0.9, za + lin, zb - lin)
        cy0 = y1 - 0.7
        self.span("Sanca", crown, xa + lin, xb - lin, cy0, y1, za + lin, za + lin + 0.4)
        self.span("Sanca", crown, xa + lin, xb - lin, cy0, y1, zb - lin - 0.4, zb - lin)
        for x0, x1 in ((xa + lin, xa + lin + 0.4), (xb - lin - 0.4, xb - lin)):
            self.span("Sanca", crown, x0, x1, cy0, y1, za + lin + 0.4, zb - lin - 0.4)
        # piso (embrulha o de blocos, FLOOR_LIFT acima) e o forro do teto (GROW abaixo do telhado de blocos)
        self.span("Piso", lk["floor"], -self.inner, self.inner, -0.25, FLOOR_LIFT, t - g, self.back_in + g)
        self.span("Teto", lk["ceiling"], -self.inner, self.inner, y1 - 0.12, y1, t - g, self.back_in + g)
        # a divisória (a de blocos tem PARTITION_T de grossura e vai de parede a parede, menos o vão)
        half = shops.PARTITION_T / 2 + g
        p0, p1 = self.pass_x
        for a, b in ((-self.inner, p0 - g), (p1 + g, self.inner)):
            self.span("Divisoria", lk["inner"], a, b, y0, y1, self.mid - half, self.mid + half)
            self.span("Rodape", base, a + (0.2 if a > -self.inner else 0.25), b - (0.2 if b < self.inner else 0.25),
                      y0, y0 + 0.9, self.mid - half - 0.18, self.mid + half + 0.18)
        for x0, x1 in ((p0 - 1.3, p0), (p1, p1 + 1.3)):
            self.span("Batente", lk["crown"], x0, x1, y0, y1, self.mid - half - 0.3, self.mid + half + 0.3, bevel=0.2, seg=1)

    def ceiling_lights(self, nx=3, size=(6.0, 2.6), color=None, frame=None):
        """Luminárias redondas no forro do teto, num xadrez que desvia das câmeras, da luz do caixa e do que pendura do
        interior."""
        color = color or self.look["light"]
        frame = frame or self.look["crown"]
        busy = self.busy()
        sx, sz = size
        y1 = self.ceil - 0.12
        span = 2 * self.inner - 12
        rooms = [self.box(f"Rooms/{r}") for r in ("SalesFloor", "DisplayArea", "BackRoom")]
        for lo, hi in rooms:
            for z in ((lo[2] + hi[2]) / 2,) if hi[2] - lo[2] < 22 else (lo[2] + (hi[2] - lo[2]) * 0.3, lo[2] + (hi[2] - lo[2]) * 0.7):
                for i in range(nx):
                    x = -span / 2 + span * (i + 0.5) / nx
                    if any(b[0][0] - 3 < x < b[1][0] + 3 and b[0][2] - 3 < z < b[1][2] + 3 for b in busy):
                        continue
                    self.rbox("Luminaria", frame, (sx + 0.5, 0.25, sz + 0.5), (x, y1 - 0.125, z))
                    self.rbox("Luminaria", color, (sx, 0.2, sz), (x, y1 - 0.3, z), material=NEON)

    def belt(self, color, y0, y1, out=0.35, bevel=0.15, front=True, material=""):
        """A cinta: uma faixa saliente em volta do prédio (na frente, só fora dos vãos e da porta)."""
        W, D = self.W, self.D
        if front:
            for k in (-1, 1):
                for a, b in ((self.door + 1.9, self.o0 - 1.4), (self.o1 + 1.4, W / 2 + out)):
                    if b - a > 0.5:
                        a2, b2 = sorted((k * a, k * b))
                        self.span("Cinta", color, a2, b2, y0, y1, -out, 0.1, bevel=bevel, material=material)
        for k in (-1, 1):
            a, b = sorted((k * (W / 2 - 0.1), k * (W / 2 + out)))
            self.span("Cinta", color, a, b, y0, y1, -out, D + out, bevel=bevel, material=material)
        self.span("Cinta", color, -W / 2 - out, W / 2 + out, y0, y1, D - 0.1, D + out, bevel=bevel, material=material)

    def side_panels(self, frame, fill, zs=None, y=(5.0, 13.0), w=10.0, icon=None):
        """Painéis emoldurados nas paredes dos lados (quebram a parede comprida): a moldura redonda, o fundo e, com
        icon(x, y, z, side), o desenho de cada um."""
        zs = zs or (self.D * 0.3, self.D * 0.7)
        y0, y1 = y
        for side in (-1, 1):
            xw = side * (self.W / 2 + GROW)
            for z in zs:
                self.rbox("Painel", frame, (0.5, y1 - y0, w), (xw + side * 0.2, (y0 + y1) / 2, z), bevel=0.22)
                self.rbox("Painel", fill, (0.3, y1 - y0 - 1.2, w - 1.2), (xw + side * 0.4, (y0 + y1) / 2, z), bevel=0.1)
                if icon:
                    icon(xw + side * 0.55, (y0 + y1) / 2, z, side)

    def floor_lines(self, color, step_x=None, step_z=None, w=0.12):
        """Juntas no piso (as tábuas ou a grade dos ladrilhos), um fio por cima do piso."""
        y0, y1 = FLOOR_LIFT, FLOOR_LIFT + 0.012
        z0, z1 = self.t + 0.3, self.back_in - 0.3
        if step_x:
            n = round(2 * self.inner / step_x)
            for k in range(1, n):
                x = -self.inner + k * 2 * self.inner / n
                self.span("Junta", color, x - w / 2, x + w / 2, y0, y1, z0, z1)
        if step_z:
            n = round((z1 - z0) / step_z)
            for k in range(1, n):
                z = z0 + k * (z1 - z0) / n
                self.span("Junta", color, -self.inner + 0.3, self.inner - 0.3, y0, y1, z - w / 2, z + w / 2)

    def common(self, plinth=True, cornice=True, pilasters=True):
        self.walls()
        self.roof()
        self.inside()
        if plinth:
            self.plinth()
        if cornice:
            self.cornice()
        if pilasters:
            self.pilasters()
        self.windows()
        self.door_frame()
        self.back_door()
        self.ceiling_lights()


# ---------------------------------------------------------------------------
# Pastelaria
# ---------------------------------------------------------------------------

def pastelaria():
    f = Facade("Pastelaria")
    f.common()
    W = f.W
    # azulejo xadrez vermelho e branco embaixo das vitrines (fundo branco, quadrados vermelhos)
    y0, y1, tile = 2.55, f.h0 - 0.8, 1.25
    rows = 2
    th = (y1 - y0) / rows
    for k in (-1, 1):
        a, b = sorted((k * (f.door + 1.9), k * (W / 2 - 1.4)))
        f.span("Azulejo", WHITE, a, b, y0, y1, -0.32, 0.0)
        n = int((b - a) / tile)
        w = (b - a) / n
        for i in range(n):
            for j in range(rows):
                if (i + j) % 2 == 0:
                    f.span("Azulejo", RED, a + i * w + 0.04, a + (i + 1) * w - 0.04, y0 + j * th + 0.04, y0 + (j + 1) * th - 0.04,
                           -0.4, -0.2)
    # o piso de dentro em xadrez (quadrados vermelhos sobre o branco)
    step = 8.0
    nx, nz = int(2 * f.inner / step), int((f.back_in - f.t) / step)
    sx, sz = 2 * f.inner / nx, (f.back_in - f.t) / nz
    for i in range(nx):
        for j in range(nz):
            if (i + j) % 2 == 0:
                x0, z0 = -f.inner + i * sx, f.t + j * sz
                f.span("Piso", RED, x0 + 0.06, x0 + sx - 0.06, FLOOR_LIFT, FLOOR_LIFT + 0.02, z0 + 0.06, z0 + sz - 0.06)
    # faixa de azulejo vermelho por dentro, na altura do balcão
    for x0, x1, z0, z1 in ((-f.inner + 0.09, f.inner - 0.09, f.back_in - 0.25, f.back_in - 0.09),
                           (-f.inner + 0.09, -f.inner + 0.25, f.t + 0.3, f.back_in - 0.3),
                           (f.inner - 0.25, f.inner - 0.09, f.t + 0.3, f.back_in - 0.3)):
        f.span("Faixa", RED, x0, x1, 4.6, 5.3, z0, z1)
    # o toldo redondo listrado na frente toda, com a franja
    f.awning(-W / 2 + 2.6, W / 2 - 2.6, 16.0, 6.6, 3.2, [RED, WHITE], n=14)
    # o pastel gigante no telhado (atrás da placa): meia-lua dourada e gorda, borda franzida, bolhas e o vapor
    top = f.roof_hi[1]
    z = 9.0
    f.span("Suporte", RED, -9.0, 9.0, top - 0.1, top + 8.7, z - 3.0, z + 3.0, bevel=0.7, seg=2)
    f.span("Suporte", WHITE, -12.6, 12.6, top + 8.3, top + 9.0, z - 3.4, z + 3.4, bevel=0.3, seg=1)
    r, cy = 12.0, top + 9.0
    f.m.slab("Pastel", lp.rgb(240, 172, 70), half_disc_up(r, steps=10, cy=cy), 4.6, pos=(0, 0, z), plane="XY", bevel=1.4,
             segments=3)
    rim = [(r * math.cos(math.pi * k / 22), cy + r * math.sin(math.pi * k / 22) + 0.05, z) for k in range(23)]
    f.m.sweep("Pastel", lp.rgb(214, 136, 52), rim, [0.95 if k % 2 == 0 else 1.35 for k in range(23)], segments=6)
    for x, y, rr in ((-5.0, cy + 5.5, 1.0), (2.5, cy + 8.0, 0.8), (6.0, cy + 3.6, 0.9), (-1.5, cy + 2.6, 0.7)):
        for dz in (-2.25, 2.25):
            f.m.sphere("Pastel", lp.rgb(250, 200, 110), rr, pos=(x, y, z + dz), scale=(1, 1, 0.45), segments=6, rings=4)
    for k, (x, y, rr) in enumerate(((-4.6, cy + r + 0.3, 1.1), (4.2, cy + r - 0.2, 0.9))):
        f.m.blob("Vapor", WHITE, rr, pos=(x, y, z), scale=(1, 0.8, 0.7), subdivisions=1, lumps=0.12, seed=k)
    # nos lados: a cinta vermelha e os painéis de azulejo xadrez emoldurados
    f.belt(RED, 8.6, 9.4, bevel=0.0)

    def azulejos(x, y, z, side):
        for i in range(3):
            for j in range(2):
                if (i + j) % 2 == 0:
                    f.rbox("Painel", RED, (0.2, 2.6, 2.6), (x, y - 1.45 + j * 2.9, z - 2.9 + i * 2.9))

    f.side_panels(RED, WHITE, y=(1.6 + 2.5, 1.6 + 2.5 + 7.4), w=9.6, icon=azulejos)
    # a placa redonda de bandeira na quina (o pastel na moldura), presa num braço
    x = f.s * -(W / 2 + 2.0)
    f.cyl("Placa", RED, 0.7, 3.4, pos=(x, 13.0, -3.2), axis="X", seg=16)
    f.m.torus("Placa", WHITE, 3.4, 0.38, pos=(x, 13.0, -3.2), rot=(0, 0, 90), segments=16, tube_segments=5)
    for dx in (-0.42, 0.42):
        f.m.prism("Placa", lp.rgb(240, 172, 70), half_disc_up(2.2, steps=6, cy=-0.9), 0.3, pos=(x + dx, 13.0, -3.2),
                  rot=(0, 90, 0), plane="XY")
    f.cyl("Placa", DARK, 3.6, 0.16, pos=(x, 16.6, -1.8), axis="Z", seg=6)
    # o cavalete do cardápio (lousa na moldura de madeira) e os vasos com arbusto redondo dos lados da porta
    board = f.box("Shell/MenuBoard")
    bx = (board[0][0] + board[1][0]) / 2
    bz = board[0][2] - 1.4  # um pouco mais para a calçada: o cavalete não entra no vão da vitrine
    for k, rot in ((-1, -12), (1, 12)):
        f.rbox("Cardapio", WOOD, (5.2, 6.4, 0.5), (bx, 3.2, bz + k * 0.7), rot=(rot, 0, 0), bevel=0.2)
    f.rbox("Cardapio", lp.rgb(40, 56, 46), (4.2, 5.0, 0.2), (bx, 3.35, bz - 0.88), rot=(-12, 0, 0), bevel=0.06)
    for i, c in enumerate((WHITE, YELLOW, lp.rgb(255, 150, 150))):
        f.rbox("Cardapio", c, (3.0 - 0.4 * i, 0.3, 0.1), (bx, 4.6 - i * 0.9, bz - 1.2 + i * 0.19), rot=(-12, 0, 0))
    for k in (-1, 1):
        pot = f.all_boxes("Shell/Pot")
        px = sorted((p[0][0] + p[1][0]) / 2 for p in pot)[0 if k < 0 else -1]
        pz = (pot[0][0][2] + pot[0][1][2]) / 2
        f.m.lathe("Vaso", WHITE, [(0.0, 0.1), (1.2, 0.1), (1.55, 2.0), (1.75, 2.3), (0.0, 2.3)], pos=(px, 0, pz), segments=10)
        f.m.blob("Arbusto", LEAF, 1.9, pos=(px, 3.6, pz), scale=(1, 0.95, 1), subdivisions=2, lumps=0.1, seed=3 + k)
        for j in range(2):
            a = math.pi * j + k
            f.m.sphere("Flor", RED, 0.32, pos=(px + 1.5 * math.cos(a), 3.9 + 0.5 * j, pz + 1.5 * math.sin(a)), segments=6,
                       rings=4)
    return f.m


# ---------------------------------------------------------------------------
# Quiosque
# ---------------------------------------------------------------------------

def quiosque():
    f = Facade("Quiosque")
    W, D = f.W, f.D
    f.walls()
    f.roof(parapet=False, bevel=0.4)
    f.inside()
    f.plinth(h=2.0)
    f.cornice(color=WHITE, y0=16.4, out=0.5, bevel=0.25)
    f.windows()
    f.door_frame()
    f.back_door()
    f.ceiling_lights()
    f.floor_lines(lp.rgb(168, 122, 72), step_x=3.4)
    # tábuas de cabana na frente (frisos um pouco mais escuros que a parede)
    plank = lp.rgb(214, 232, 236)
    holes = [(-f.door - 1.9, f.door + 1.9, -1, f.door_top + 1.9)]
    for k in (-1, 1):
        a, b = sorted((k * f.o0, k * f.o1))
        holes.append((a - 0.7, b + 0.7, f.h0 - 0.8, f.h1 + 0.7))
    y = 3.4
    while y < 16.0:
        for a, b, y0, y1 in rects(-W / 2 + 1.4, W / 2 - 1.4, y - 0.09, y + 0.09, holes):
            if b - a > 1.0:
                f.span("Friso", plank, a, b, y0, y1, -GROW - 0.08, -GROW)
        for side in (-1, 1):
            x = side * (W / 2 + GROW + 0.04)
            f.span("Friso", plank, x - 0.04, x + 0.04, y - 0.09, y + 0.09, 1.4, D - 1.4)
        y += 1.6
    # postes de bambu nas quinas, com os nós
    for kx in (-1, 1):
        for z in (0.0, D):
            x = kx * W / 2
            f.cyl("Bambu", lp.rgb(214, 186, 112), 19.6, 1.05, pos=(x, 19.6 / 2 + SINK, z), seg=8)
            for yy in (5.0, 11.0, 17.0):
                f.cyl("Bambu", lp.rgb(176, 146, 78), 0.55, 1.25, pos=(x, yy, z), seg=8)
    # o toldo redondo listrado verde-água e branco
    f.awning(-W / 2 + 3.0, W / 2 - 3.0, 16.3, 5.0, 3.0, [TEAL, WHITE], n=14)
    # o telhado de palha em camadas, como fileiras de sapê sobrepostas: cada fileira é uma saia mais curta que a de baixo, de franja
    # em pontas (a franja de cada uma com seu número de pontas, para as pontas não ficarem em coluna) e de um tom mais claro que
    # a de baixo; a de baixo passa do telhado de blocos como o de blocos. No telhado de cima, duas fileiras e o topete. As saias
    # cobertas pela de cima ficam sem a tampa (só a de cima de todas e a franja de baixo levam)
    thatch = f.box("Shell/Thatch")
    top = f.box("Shell/ThatchTop")
    hx0, hz0 = (thatch[1][0] - thatch[0][0]) / 2, (thatch[1][2] - thatch[0][2]) / 2
    zc = (thatch[0][2] + thatch[1][2]) / 2
    y0 = f.roof_hi[1] - 1.1
    f.m.add("Palha", lp.rgb(176, 130, 64), shape_thatch, at((0, y0 - 0.9, zc)), hx0=hx0 - 0.6, hz0=hz0 - 0.6, hx1=hx0 - 1.0,
            hz1=hz0 - 1.0, h=1.0, waves=0, n=56)
    # cada fileira nasce um pouco para fora da de baixo (a franja dela passa por cima da fileira de baixo, como telha), então a de
    # baixo só aparece em faixa
    hx, hz, h, step, slope, lap = hx0 - 0.3, hz0 - 0.3, 1.5, 0.6, 1.6, 0.55
    for k, (color, n, waves) in enumerate(((lp.rgb(146, 98, 46), 56, 28), (lp.rgb(204, 152, 76), 52, 26), (lp.rgb(250, 214, 138), 48, 24))):
        f.m.add("Palha", color, shape_thatch, at((0, y0 + step * k, zc)), hx0=hx, hz0=hz, hx1=hx - slope, hz1=hz - slope, h=h,
                waves=waves, scallop=1.3, n=n, caps=("top",) if k == 2 else ())
        # a próxima fileira começa `lap` para fora da superfície desta na altura dela
        cut = slope * step / h
        hx, hz = hx - cut + lap, hz - cut + lap
    hx1, hz1 = (top[1][0] - top[0][0]) / 2, (top[1][2] - top[0][2]) / 2
    zc1 = (top[0][2] + top[1][2]) / 2
    hx, hz, h, step, slope = hx1 + 2.0, hz1 + 2.0, 1.5, 0.7, 1.5
    for k, (color, n, waves) in enumerate(((lp.rgb(184, 134, 66), 44, 22), (lp.rgb(248, 216, 146), 40, 20))):
        f.m.add("Palha", color, shape_thatch, at((0, top[0][1] - 0.3 + step * k, zc1)), hx0=hx, hz0=hz, hx1=hx - slope, hz1=hz - slope,
                h=h, waves=waves, scallop=1.1, n=n, caps=("top",) if k == 1 else ())
        cut = slope * step / h
        hx, hz = hx - cut + lap, hz - cut + lap
    f.m.add("Palha", lp.rgb(222, 182, 106), shape_thatch, at((0, top[1][1] + 0.8, zc1)), hx0=hx1 - 2.0, hz0=hz1 - 4.0,
            hx1=hx1 - 9.0, hz1=hz1 - 9.0, h=2.0, waves=20, scallop=0.5, n=32)
    # o coco gigante com canudo e guarda-chuvinha no telhado de palha
    coco = f.box("Shell/GiantCoconut")
    cx, cy, cz = [(a + b) / 2 for a, b in zip(*coco)]
    r = (coco[1][0] - coco[0][0]) / 2
    f.m.blob("Coco", lp.rgb(128, 84, 48), r, pos=(cx, cy, cz), scale=(1, 0.95, 1), subdivisions=2, lumps=0.05, seed=2)
    f.m.blob("Coco", lp.rgb(236, 230, 210), r * 0.6, pos=(cx, cy + r * 0.72, cz), scale=(1, 0.22, 1), subdivisions=1)
    straw = f.box("Shell/GiantStraw")
    sx = (straw[0][0] + straw[1][0]) / 2
    f.m.sweep("Canudo", lp.rgb(255, 90, 80), [(sx, cy + r * 0.6, cz), (sx, straw[1][1] - 1.6, cz),
                                             (sx + f.s * -1.2, straw[1][1], cz)], 0.38, segments=6)
    um = f.box("Shell/GiantUmbrella")
    ux, uy = (um[0][0] + um[1][0]) / 2, (um[0][1] + um[1][1]) / 2
    f.cyl("Guardachuva", WHITE, uy - cy, 0.15, pos=(ux, (uy + cy) / 2 + 0.5, cz), seg=5)
    f.cyl("Guardachuva", PINK, 1.6, 3.0, pos=(ux, uy + 0.9, cz), radius2=0.15, seg=10)
    # as pranchas encostadas na parede, ao lado da vitrine (fora do vão), a boia e as estrelas-do-mar
    side = f.s * -1  # o lado das pranchas em blocos (u < 0)
    for k, (c, stripe) in enumerate(((TEAL, WHITE), (PINK, YELLOW), (YELLOW, TEAL))):
        x = side * (f.o1 + 3.2 + 2.6 * k)
        f.m.sphere("Prancha", c, 1.0, pos=(x, 6.1, -1.3), rot=(-8, 0, 4 * (k - 1)), scale=(1.0, 6.0, 0.28), segments=8, rings=8)
        f.rbox("Prancha", stripe, (0.35, 8.0, 0.62), (x, 6.1, -1.3), rot=(-8, 0, 4 * (k - 1)), bevel=0.1)
    bx = -side * (W / 2 - 6.5)
    f.m.torus("Boia", lp.rgb(255, 90, 80), 1.9, 0.6, pos=(bx, 9.0, -0.75), rot=(90, 0, 0), segments=12, tube_segments=5)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        f.rbox("Boia", WHITE, (0.9, 1.26, 1.3), (bx + 1.9 * math.cos(a), 9.0 + 1.9 * math.sin(a), -0.75),
               rot=(0, 0, math.degrees(a)), bevel=0.1)
    for k, (x, y, c) in enumerate(((f.door + 3.4, 15.0, ORANGE), (-(f.door + 3.4), 14.6, PINK))):
        f.m.prism("Estrela", c, star_outline(1.3, 0.55), 0.35, pos=(x, y, -GROW - 0.18), rot=(0, 0, 12 * k), plane="XY")
    return f.m


# ---------------------------------------------------------------------------
# Posto
# ---------------------------------------------------------------------------

def posto():
    f = Facade("Posto")
    W = f.W
    green, cream, orange = lp.rgb(48, 140, 76), lp.rgb(250, 240, 214), lp.rgb(255, 150, 60)
    f.common()
    f.floor_lines(lp.rgb(196, 196, 204), step_x=8.0, step_z=8.0)
    # a faixa verde da fachada (a loja de conveniência) com o filete amarelo
    f.span("Faixa", green, -W / 2 - 0.2, W / 2 + 0.2, 12.9, 15.7, -0.55, 0.2, bevel=0.3)
    f.span("Faixa", YELLOW, -W / 2 - 0.1, W / 2 + 0.1, 12.55, 12.95, -0.62, 0.1)
    f.belt(green, 12.9, 15.7, out=0.55, bevel=0.3, front=False)

    def cartaz(x, y, z, side):
        f.cyl("Cartaz", RED, 0.3, 2.0, pos=(x, y + 0.6, z - 1.8), axis="X", seg=10)
        f.rbox("Cartaz", WHITE, (0.32, 0.5, 3.0), (x + side * 0.02, y + 0.6, z - 1.8), bevel=0.1)
        f.rbox("Cartaz", YELLOW, (0.3, 4.2, 2.6), (x, y - 0.2, z + 2.0), bevel=0.4)
        f.rbox("Cartaz", orange, (0.34, 1.0, 2.7), (x + side * 0.02, y + 0.3, z + 2.0), bevel=0.2)

    f.side_panels(green, cream, y=(4.0, 11.4), w=11.0, icon=cartaz)
    # os toldos: verde e creme na porta, laranja e creme nas vitrines
    f.awning(-f.door - 3.0, f.door + 3.0, 14.4, 6.0, 1.8, [green, cream], n=6)
    for k in (-1, 1):
        a, b = sorted((k * (f.o0 - 0.8), k * (f.o1 + 0.8)))
        f.awning(a, b, 12.6, 4.6, 2.0, [orange, cream], n=6)
    # o totem de preços: base, poste, a caixa verde redonda com a moldura, as faixas de preço acesas e a estrela em cima;
    # o "$" é o texto da placa em blocos (TotemSign), que fica na frente da caixa: a caixa do modelo começa atrás dela
    base = f.box("Shell/TotemBase")
    pole = f.box("Shell/TotemPole")
    box = f.box("Shell/TotemBox")
    sign = f.box("Shell/TotemSign")
    tx, tz = (base[0][0] + base[1][0]) / 2, (base[0][2] + base[1][2]) / 2
    f.span("Totem", lp.rgb(96, 96, 108), base[0][0], base[1][0], SINK, base[1][1], base[0][2], base[1][2], bevel=0.5)
    f.cyl("Totem", STEEL, pole[1][1] - base[1][1] + 1.0, (pole[1][0] - pole[0][0]) / 2, pos=(tx, (pole[1][1] + base[1][1]) / 2, tz),
          seg=10, material=METAL)
    face = sign[1][2] + 0.05  # atrás do texto
    f.span("Totem", green, box[0][0], box[1][0], box[0][1], box[1][1], face, box[1][2], bevel=1.0, seg=2)
    sx, sy = (sign[0][0] + sign[1][0]) / 2, (sign[0][1] + sign[1][1]) / 2
    hw, hh = (sign[1][0] - sign[0][0]) / 2 + 0.6, (sign[1][1] - sign[0][1]) / 2 + 0.6
    pts = lp.rounded_outline([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)], 1.0, steps=2)
    f.m.loop("Totem", cream, [(sx + x, sy + y, face - 0.1) for x, y in pts], 0.45, normal=(0, 0, 1), segments=5)
    for k, c in enumerate((YELLOW, orange, WHITE)):
        lo, hi = f.all_boxes("Shell/TotemPrice")[k]
        f.span("Preco", c, lo[0], hi[0], lo[1], hi[1], face - 0.12, face + 0.02, bevel=0.05, material=NEON)
    f.m.prism("Totem", YELLOW, star_outline(1.5, 0.65), 0.8, pos=(tx, box[1][1] + 0.4, tz), plane="XY")
    # a pilha de pneus, a caixa de gelo e os tambores na calçada
    tires = f.all_boxes("Shell/TireStack")
    for lo, hi in tires:
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        f.m.torus("Pneu", lp.rgb(40, 40, 46), 1.85, 0.72, pos=c, segments=10, tube_segments=5)
        f.cyl("Pneu", lp.rgb(150, 150, 160), 0.5, 1.05, pos=c, seg=8, material=METAL)
    gx = -(tires[0][0][0] + tires[0][1][0]) / 2  # do outro lado da porta
    f.rbox("Gelo", BLUE, (5.0, 3.6, 2.8), (gx, 1.9, -2.0), bevel=0.45, seg=2)
    f.rbox("Gelo", WHITE, (5.3, 0.6, 3.1), (gx, 3.9, -2.0), bevel=0.25)
    f.m.prism("Gelo", WHITE, star_outline(0.9, 0.35, n=6), 0.12, pos=(gx, 2.0, -3.45), plane="XY")
    for k in range(2):
        x = gx - math.copysign(3.6 + 2.6 * k, gx)  # os tambores ao lado da caixa, para o lado da porta
        f.cyl("Tambor", RED if k == 0 else BLUE, 3.6, 1.15, pos=(x, 1.9, -1.9), seg=10, bevel=0.15)
        f.cyl("Tambor", lp.rgb(60, 60, 70), 0.25, 1.2, pos=(x, 2.4, -1.9), seg=10)
    # no telhado: o copo gigante de refrigerante com a tampa e o canudo, e as caixas do ar-condicionado
    top = f.roof_hi[1]
    cz = 14.0
    f.m.lathe("Copo", RED, [(0.0, top), (3.6, top), (4.0, top + 0.4), (5.2, top + 11.0), (0.0, top + 11.0)], pos=(0, 0, cz),
              segments=12)
    f.m.lathe("Copo", WHITE, [(0.0, top + 3.8), (4.55, top + 3.8), (4.85, top + 6.6), (0.0, top + 6.6)], pos=(0, 0, cz),
              segments=12)
    f.m.lathe("Copo", WHITE, [(0.0, top + 10.8), (5.5, top + 10.8), (5.3, top + 11.8), (3.0, top + 12.5), (0.0, top + 12.6)],
              pos=(0, 0, cz), segments=12)
    f.m.sweep("Copo", YELLOW, [(0.6, top + 12.0, cz), (0.6, top + 16.0, cz), (2.4, top + 17.6, cz)], 0.5, segments=6)
    for x in (-24.0, 24.0):
        f.rbox("ArCondicionado", lp.rgb(214, 218, 226), (6.0, 3.0, 5.0), (x, top + 1.45, 40.0), bevel=0.4)
        f.cyl("ArCondicionado", DARK, 0.3, 1.8, pos=(x, top + 3.0, 40.0), seg=10)
    return f.m


# ---------------------------------------------------------------------------
# Eletrônicos
# ---------------------------------------------------------------------------

def eletronicos():
    f = Facade("Eletronicos")
    W, D = f.W, f.D
    f.walls()
    f.roof()
    f.inside()
    f.plinth()
    f.cornice(bevel=0.3)
    f.pilasters()
    f.windows(neon=True, tube=0.4)
    f.door_frame()
    f.back_door(lamp=CYAN)
    f.ceiling_lights(color=lp.rgb(200, 240, 255), frame=PURPLE)
    f.belt(CYAN, 2.75, 3.1, out=0.25, bevel=0.0, front=False, material=NEON)
    # o contorno de neon da fachada: em cima (roxo) e nas quinas (ciano e rosa), como o de blocos
    f.cyl("NeonFachada", PURPLE, W - 1.5, 0.32, pos=(0, 15.4, -0.95), axis="X", seg=6, material=NEON)
    for k, c in ((-1, CYAN), (1, PINK)):
        f.cyl("NeonFachada", c, 13.0, 0.32, pos=(k * f.s * (W / 2 - 1.9), 8.6, -0.5), seg=6, material=NEON)
    # a marquise redonda da porta com a borda de neon
    can = f.box("Shell/Canopy")
    x0, x1 = can[0][0], can[1][0]
    f.span("Marquise", lp.rgb(48, 46, 68), x0, x1, can[0][1], can[1][1] + 0.2, can[0][2], 0.0, bevel=0.35, seg=2)
    f.cyl("Marquise", CYAN, x1 - x0 - 0.6, 0.22, pos=(0, can[0][1] - 0.05, can[0][2] + 0.25), axis="X", seg=6, material=NEON)
    # trilhas de circuito de neon nas paredes dos lados (um caminho em L com as bolinhas nas pontas)
    for side in (-1, 1):
        xw = side * (W / 2 + GROW + 0.06)
        for k, (z0, y0, z1, y1, c) in enumerate(((8.0, 4.0, 26.0, 9.0, CYAN), (30.0, 13.5, 52.0, 6.0, PINK),
                                                 (56.0, 3.5, 66.0, 11.0, PURPLE))):
            f.span("Circuito", c, xw - 0.06, xw + 0.06, y0 - 0.12, y0 + 0.12, z0, z1, material=NEON)
            f.span("Circuito", c, xw - 0.06, xw + 0.06, min(y0, y1) - 0.12, max(y0, y1) + 0.12, z1 - 0.24, z1, material=NEON)
            for zz, yy in ((z0, y0), (z1, y1)):
                f.cyl("Circuito", c, 0.3, 0.45, pos=(xw, yy, zz), axis="X", seg=8, material=NEON)
        # o raio de neon na moldura, no meio da parede
        zc, yc = 40.0, 9.5
        bolt = [(0.6, 3.2), (-1.6, -0.2), (0.1, -0.2), (-0.8, -3.4), (1.8, 0.6), (0.1, 0.6), (1.3, 3.2)]
        f.m.prism("Raio", YELLOW, bolt, 0.3, pos=(xw + side * 0.1, yc, zc), rot=(0, -90 * side, 0), plane="XY", material=NEON)
        pts = lp.rounded_outline([(-3.6, -4.2), (3.6, -4.2), (3.6, 4.2), (-3.6, 4.2)], 1.2, steps=2)
        f.m.loop("Raio", PINK, [(xw, yc + y, zc + x) for x, y in pts], 0.25, normal=(1, 0, 0), segments=5, material=NEON)
    # o letreiro de LED corrido em cima das vitrines, as faixas de neon nas pilastras e o contorno de neon no telhado
    for k in (-1, 1):
        a, b = sorted((k * (f.o0 + 0.5), k * (f.o1 - 0.5)))
        n = 9
        for i in range(n):
            x = a + (b - a) * (i + 0.5) / n
            c = (CYAN, PINK, YELLOW)[i % 3]
            f.rbox("Led", c, ((b - a) / n - 0.7, 0.7, 0.2), (x, 14.25, -GROW - 0.12), material=NEON)
    for kx in (-1, 1):
        for z in (0.0, D):
            x = kx * W / 2
            c = CYAN if kx * f.s < 0 else PINK
            out = -1.35 if z == 0.0 else 1.35
            f.cyl("NeonPilastra", c, 15.0, 0.22, pos=(x, 8.2, z + out), seg=6, material=NEON)
            f.cyl("NeonPilastra", c, 15.0, 0.22, pos=(x + kx * 1.35, 8.2, z), seg=6, material=NEON)
    rl, rh = f.roof_lo, f.roof_hi
    hw, hd = (rh[0] - rl[0]) / 2 - 0.55, (rh[2] - rl[2]) / 2 - 0.55
    zc = (rl[2] + rh[2]) / 2
    rim = lp.rounded_outline([(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)], 2.0, steps=2)
    f.m.loop("NeonTelhado", PINK, [(x, rh[1] + 1.45, zc + z) for x, z in rim], 0.22, normal=(0, 1, 0), segments=5,
             material=NEON)
    # nos lados: o celular gigante de neon (moldura, tela e os ícones) e o controle de videogame
    for side in (-1, 1):
        xw = side * (W / 2 + GROW + 0.1)
        zc, yc = 18.0, 9.0
        pts = lp.rounded_outline([(-3.0, -5.6), (3.0, -5.6), (3.0, 5.6), (-3.0, 5.6)], 1.2, steps=2)
        f.m.loop("Celular", CYAN, [(xw, yc + y, zc + x) for x, y in pts], 0.3, normal=(1, 0, 0), segments=5, material=NEON)
        f.rbox("Celular", lp.rgb(24, 22, 40), (0.2, 10.0, 5.2), (xw, yc, zc), bevel=0.08)
        for i, c in enumerate((PINK, YELLOW, lp.rgb(120, 255, 140), PURPLE)):
            f.rbox("Celular", c, (0.24, 1.3, 1.3), (xw + side * 0.05, yc + 2.6 - (i // 2) * 2.2, zc - 1.1 + (i % 2) * 2.2),
                   bevel=0.2, material=NEON)
        f.cyl("Celular", CYAN, 0.24, 0.45, pos=(xw + side * 0.05, yc - 4.2, zc), axis="X", seg=8, material=NEON)
        zg = 58.0
        pad = lp.rounded_outline([(-4.2, -1.6), (4.2, -1.6), (4.2, 1.6), (-4.2, 1.6)], 1.5, steps=2)
        f.m.prism("Controle", lp.rgb(70, 64, 110), [(x, y) for x, y in pad], 0.5, pos=(xw, 9.0, zg), rot=(0, 90, 0), plane="XY")
        for dz, dy, c in ((-2.6, 0.0, CYAN), (2.0, 0.7, PINK), (2.9, -0.2, YELLOW), (1.2, -0.3, lp.rgb(120, 255, 140))):
            f.cyl("Controle", c, 0.3, 0.45, pos=(xw + side * 0.28, 9.0 + dy, zg + dz), axis="X", seg=8, material=NEON)
    # no telhado: a antena parabólica e a torre com a luz piscando
    top = f.roof_hi[1]
    f.m.lathe("Antena", lp.rgb(200, 204, 220), [(0.0, 0.0), (2.6, 0.5), (3.6, 1.6), (3.4, 1.7), (0.0, 0.4)],
              pos=(-26.0, top + 3.2, 52.0), rot=(-35, 0, 0), segments=12, material=METAL)
    f.cyl("Antena", DARK, 3.4, 0.35, pos=(-26.0, top + 1.6, 52.0), seg=6)
    f.cyl("Antena", lp.rgb(80, 84, 104), 9.0, 0.3, pos=(26.0, top + 4.5, 52.0), seg=6, material=METAL)
    f.m.sphere("Antena", PINK, 0.55, pos=(26.0, top + 9.3, 52.0), segments=6, rings=4, material=NEON)
    # por dentro: as faixas de neon nas paredes (embrulham as de blocos)
    band = f.box("Shell/NeonBand")
    yb0, yb1 = band[0][1] - GROW, band[1][1] + GROW
    xa, xb = -f.inner + GROW + 0.04, f.inner - GROW - 0.04
    f.span("NeonDentro", PURPLE, xa, xb, yb0, yb1, f.back_in - GROW - 0.3, f.back_in - GROW - 0.04, material=NEON)
    for x0, x1, c in ((xa, xa + 0.26, CYAN), (xb - 0.26, xb, PINK)):
        f.span("NeonDentro", c, x0, x1, yb0, yb1, f.t + 2.0, f.back_in - 2.0, material=NEON)
    # o piso escuro com a grade de neon fraca
    for k in range(1, 8):
        x = -f.inner + k * 2 * f.inner / 8
        f.span("Grade", lp.rgb(70, 60, 130), x - 0.08, x + 0.08, FLOOR_LIFT, FLOOR_LIFT + 0.01, f.t + 0.5, f.back_in - 0.5)
    # o notebook gigante no telhado: base, teclado, a tela acesa e a moldura
    lap_base = f.box("Shell/LaptopBase")
    lap_screen = f.box("Shell/LaptopScreen")
    stand = f.box("Shell/LaptopStand")
    f.span("Notebook", lp.rgb(48, 46, 68), stand[0][0], stand[1][0], f.roof_hi[1] - 0.1, stand[1][1], stand[0][2], stand[1][2],
           bevel=0.6, seg=1)
    f.span("Notebook", lp.rgb(80, 84, 104), lap_base[0][0], lap_base[1][0], lap_base[0][1], lap_base[1][1],
           lap_base[0][2], lap_base[1][2], bevel=0.6, seg=2)
    for j in range(3):
        f.span("Teclas", INK, lap_base[0][0] + 2.0, lap_base[1][0] - 2.0, lap_base[1][1], lap_base[1][1] + 0.15,
               lap_base[0][2] + 2.0 + j * 2.6, lap_base[0][2] + 4.0 + j * 2.6)
    f.span("Notebook", lp.rgb(80, 84, 104), lap_screen[0][0], lap_screen[1][0], lap_screen[0][1] - 0.6, lap_screen[1][1],
           lap_screen[0][2], lap_screen[1][2] + 0.3, bevel=0.6, seg=2)
    disp = f.box("Shell/LaptopDisplay")
    f.span("Tela", CYAN, disp[0][0], disp[1][0], disp[0][1], disp[1][1], lap_screen[0][2] - 0.12, lap_screen[0][2] + 0.1,
           bevel=0.15, material=NEON)
    f.m.prism("Tela", PINK, [(-3.0, -2.2), (3.0, -2.2), (0.0, 3.0)], 0.12, pos=(0, (disp[0][1] + disp[1][1]) / 2,
              lap_screen[0][2] - 0.18), rot=(0, 0, 90), plane="XY", material=NEON)
    return f.m


# ---------------------------------------------------------------------------
# Joalheria
# ---------------------------------------------------------------------------

def joalheria():
    f = Facade("Joalheria")
    lk = f.look
    W, D = f.W, f.D
    gold, marble, green = GOLD, lk["wall"], lp.rgb(36, 112, 64)
    f.walls()
    f.roof()
    f.inside()
    f.plinth()
    f.cornice(color=gold, bevel=0.3)
    f.pilasters(color=marble, cap=gold)
    f.windows()
    f.back_door()
    f.ceiling_lights(frame=gold)
    # veios do mármore na frente e dos lados
    vein = lp.rgb(196, 196, 204)
    for k, (x, y, a, length) in enumerate(((-40.4, 6, 30, 3.6), (-30, 14.4, -25, 3.4), (-13.2, 4, 40, 3.0), (13.2, 9, -35, 3.0),
                                            (30, 3.4, 20, 4.5), (40.4, 13, -30, 3.6), (-20, 14.6, 15, 3.5), (21, 14.8, -12, 3.5))):
        f.rbox("Veio", vein, (length, 0.14, 0.04), (x, y, -GROW - 0.02), rot=(0, 0, a))
    for side in (-1, 1):
        for z, y, a in ((10, 6, 25), (24, 12, -30), (40, 5, 35), (55, 13, -20), (64, 7, 15)):
            f.rbox("Veio", vein, (0.04, 0.14, 4.0), (side * (W / 2 + GROW + 0.02), y, z), rot=(a, 0, 0))
    f.belt(gold, 4.2, 4.7, out=0.3, bevel=0.1)
    for side in (-1, 1):
        for z in (D / 3, 2 * D / 3):
            x = side * W / 2
            f.rbox("Pilastra", marble, (2.0, 16.0 - SINK, 2.2), (x, (16.0 + SINK) / 2, z), bevel=0.45, seg=2)
            f.rbox("Pilastra", gold, (2.5, 0.7, 2.7), (x, 15.6, z), bevel=0.2)
    # as colunas da porta (base, fuste e capitel), o entablamento, o frontão com a moldura dourada e o diamante no meio
    for lo, hi in f.all_boxes("Shell/DoorColumn"):
        cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        r = (hi[0] - lo[0]) / 2
        f.m.lathe("Coluna", marble, [(0.0, SINK), (r + 0.5, SINK), (r + 0.5, 0.6), (r + 0.15, 1.1), (r, 1.4), (r, hi[1] - 1.6),
                                     (r + 0.2, hi[1] - 1.2), (0.0, hi[1] - 1.2)], pos=(cx, 0, cz), segments=12)
        f.m.lathe("Coluna", gold, [(0.0, hi[1] - 1.3), (r + 0.3, hi[1] - 1.3), (r + 1.0, hi[1] - 0.2), (r + 1.0, hi[1] + 0.5),
                                   (0.0, hi[1] + 0.5)], pos=(cx, 0, cz), segments=12)
        f.m.torus("Coluna", gold, r + 0.35, 0.22, pos=(cx, 1.2, cz), segments=12, tube_segments=4)
    ent = f.box("Shell/Entablature")
    f.span("Entablamento", marble, ent[0][0], ent[1][0], ent[0][1], ent[1][1], ent[0][2], 0.1, bevel=0.3)
    f.span("Entablamento", gold, ent[0][0] - 0.2, ent[1][0] + 0.2, ent[1][1] - 0.35, ent[1][1] + 0.1, ent[0][2] - 0.2, 0.1, bevel=0.12)
    peds = f.all_boxes("Shell/Pediment")
    px0, px1 = min(p[0][0] for p in peds), max(p[1][0] for p in peds)
    py0, py1 = ent[1][1] + 0.1, max(p[1][1] for p in peds)
    pz0, pz1 = min(p[0][2] for p in peds), 0.1
    tri = [(px0, py0), (px1, py0), (0.0, py1)]
    f.m.prism("Frontao", marble, tri, pz1 - pz0, pos=(0, 0, (pz0 + pz1) / 2), plane="XY")
    rim = [(px0 - 0.2, py0), (0.0, py1 + 0.3), (px1 + 0.2, py0)]
    f.m.sweep("Frontao", gold, [(x, y, pz0 - 0.1) for x, y in rim], 0.28, segments=5)
    f.m.prism("Frontao", lp.rgb(150, 240, 255), [(0.0, -1.5), (1.4, 0.2), (0.8, 0.9), (-0.8, 0.9), (-1.4, 0.2)], 0.4,
              pos=(0, py0 + (py1 - py0) * 0.42, pz0 - 0.2), plane="XY", material=NEON)
    # os toldos verdes com o dourado sobre as vitrines
    for k in (-1, 1):
        a, b = sorted((k * (f.o0 - 0.8), k * (f.o1 + 0.8)))
        f.awning(a, b, 15.4, 5.4, 2.6, [green, gold], n=7)
    # o tapete vermelho com a borda dourada, os pedestais dourados com a corda de veludo e os topiários nos vasos dourados
    car = f.box("Shell/Carpet")
    f.span("Tapete", lp.rgb(190, 30, 50), car[0][0], car[1][0], 0.1, 0.22, car[0][2], 0.0)
    for x in (car[0][0], car[1][0]):
        f.span("Tapete", gold, x - 0.2, x + 0.2, 0.1, 0.24, car[0][2], 0.0)
    posts = [(k * (car[1][0] + 1.4), z) for k in (-1, 1) for z in (car[0][2] + 1.0, (car[0][2] - 0.4) / 2)]
    for x, z in posts:
        f.cyl("Pedestal", gold, 3.0, 0.2, pos=(x, 1.6, z), seg=6, material=METAL)
        f.cyl("Pedestal", gold, 0.3, 0.8, pos=(x, 0.25, z), seg=8, material=METAL)
        f.m.sphere("Pedestal", gold, 0.38, pos=(x, 3.2, z), segments=6, rings=4, material=METAL)
    for k in (-1, 1):
        (x, z0), (_, z1) = [p for p in posts if (p[0] > 0) == (k > 0)]
        f.m.sweep("Corda", lp.rgb(150, 20, 50), [(x, 2.9, z0), (x, 2.1, (z0 + z1) / 2), (x, 2.9, z1)], 0.16, segments=5)
    for lo, hi in f.all_boxes("Shell/Pot"):
        px, pz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        f.m.lathe("Vaso", gold, [(0.0, 0.1), (1.1, 0.1), (1.5, 2.0), (1.7, 2.3), (0.0, 2.3)], pos=(px, 0, pz), segments=10,
                  material=METAL)
        f.m.blob("Topiario", LEAF_DARK, 1.6, pos=(px, 3.7, pz), subdivisions=2, lumps=0.06, seed=7)
        f.m.blob("Topiario", LEAF_DARK, 1.0, pos=(px, 6.0, pz), subdivisions=1, lumps=0.06, seed=8)
    # o diamante gigante no telhado, num pedestal dourado: a coroa e o pavilhão de vidro, o miolo aceso e o brilho
    stand = f.box("Shell/GemStand")
    gems = f.all_boxes("Shell/Gem")
    gx, gz = (stand[0][0] + stand[1][0]) / 2, (stand[0][2] + stand[1][2]) / 2
    top = f.roof_hi[1]
    f.m.lathe("Pedestal", gold, [(0.0, top - 0.1), (3.2, top - 0.1), (3.2, top + 0.8), (1.6, top + 1.6),
                                 (1.4, stand[1][1] + 0.4), (2.6, stand[1][1] + 1.4), (0.0, stand[1][1] + 1.4)], pos=(gx, 0, gz),
              segments=10, material=METAL)
    y0, y1 = min(g[0][1] for g in gems), max(g[1][1] for g in gems)
    lift = 1.4  # um pouco mais alto que o de blocos: a coroa aparece inteira por cima da placa
    y0, y1 = y0 + lift, y1 + lift
    rr = max(g[1][0] - g[0][0] for g in gems) / 2
    girdle = y0 + (y1 - y0) * 0.62
    f.m.lathe("Vidro", lp.rgb(150, 236, 255), [(0.0, y0), (rr, girdle), (rr * 0.62, y1), (0.0, y1)], pos=(gx, 0, gz), segments=8,
              material="Glass")
    f.m.lathe("Diamante", CYAN, [(0.0, y0 + 1.5), (rr * 0.55, girdle), (rr * 0.3, y1 - 1.2), (0.0, y1 - 1.2)], pos=(gx, 0, gz),
              segments=8, material=NEON)
    for k, (dx, dy, s) in enumerate(((-rr - 2.0, girdle + 1.5, 1.4), (rr + 1.6, y1 - 1.2, 1.0), (rr + 2.4, y0 + 1.0, 0.8))):
        f.m.prism("Brilho", WHITE, star_outline(s, s * 0.3, n=4), 0.3, pos=(gx + dx, dy, gz), plane="XY", material=NEON)
    # por dentro: o piso de mármore com losangos dourados
    for i in range(-3, 4):
        for z in (f.t + 6.0, 26.0, 46.0, 64.0):
            f.rbox("Losango", gold, (1.6, 0.02, 1.6), (i * 11.0, FLOOR_LIFT + 0.01, z), rot=(0, 45, 0))
    return f.m


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------

def build():
    return [pastelaria(), quiosque(), posto(), eletronicos(), joalheria()]


if __name__ == "__main__":
    lp.run(build)
