"""
A tranca da porta da frente das lojas grandes do Deserto em diante (Config.Hacker): o Model DoorLock, direto na loja.
  Look   a âncora Tranca<ShopId> (art/blender/Tranca.py), com a versão em peças redondas enquanto o modelo não tem ID: a moldura (dois lados e a
         viga), o encaixe de cada pistão no chão, os pistões P<k>_... (a tela desce) e as luzes L<k>_... (a tela troca a cor). Só os dois lados
         colidem (Hitbox), encostados na parede, fora do vão: a passagem fica com os mesmos 16 studs de antes.
  Card   a placa de papelão pendurada na viga por dois barbantes (String); o texto escrito à mão é da tela (StarterPlayerScripts/LockFX), que
         troca as duas linhas (Big e Small) e esconde a placa quando a loja está FECHADA (a placa vermelha fica logo atrás).
Pistão não colide: quem segura quem está na rua é a folha da porta fechada e a parede da tela dele (Game/Hacker confere no servidor), e quem está
dentro sai quando quiser. Nada aqui sorteia: a semente da loja fica como estava. As medidas são do frame da loja (x de lado, y acima do piso e
OUT para a rua a partir da face da parede); o Tranca.py e o Config.Hacker.Look usam as mesmas."""
import common
import swap
from rbxlx import Color, Inst, Int, Token, UDim2

OUT = 0.95  # o meio dos pistões e da moldura, para a rua
HEAD = (12.05, 13.0)  # a viga, por cima do vão
TRAVEL = 7.3  # quanto o pistão desce: a luz fica rente ao chão
# x: o meio de cada pistão; r: a grossura; post: (o meio, a largura, a profundidade) de cada lado, da beirada do vão para fora
LOCKS = {
    "Posto": dict(x=(-3.1, 3.1), r=1.2, post=(9.45, 2.4, 1.9), body=(255, 200, 44), ring=(232, 52, 48), side=(246, 242, 232), beam=(255, 200, 44), socket=(246, 242, 232), material="SmoothPlastic"),
    "Eletronicos": dict(x=(-4.75, 0.0, 4.75), r=1.3, post=(9.05, 1.5, 1.3), body=(255, 122, 46), ring=(255, 240, 206), side=(70, 62, 112), beam=(70, 62, 112), socket=(58, 60, 78), material="SmoothPlastic"),
    "Joalheria": dict(x=(-5.52, -1.84, 1.84, 5.52), r=0.8, post=(8.78, 0.96, 1.35), body=(255, 200, 61), ring=(214, 150, 40), side=(250, 248, 244), beam=(250, 248, 244), socket=(250, 248, 244), material="Metal"),
}
LIGHT = (255, 62, 56)
CARD = dict(y=9.9, w=6.6, h=2.8, t=0.14, out=OUT + 1.0, color=(205, 160, 106), ink=(44, 34, 40), string=2.5)
CARD_TEXT = {"Posto": ("Trancado!", "volto já (mentira)"), "Eletronicos": ("Trancado!", "nem tenta, gênio"), "Joalheria": ("Trancado!", "só com hora marcada")}  # LOCK_<loja> do Strings
MARKER, FACE_FRONT, SIZING_PPS = 38, 5, 1  # Enum.Font.PermanentMarker, a face da frente, pixels por stud
DECO = dict(collide=False, CanTouch=False, CanQuery=False)


def build(shop, shop_id, xc, floor, z0, face):
    """Põe a tranca de `shop_id` na loja: xc e z0 são o meio do vão na face da parede, face o giro que olha para a rua (0 ou 180)."""
    look = LOCKS.get(shop_id)
    if not look:
        return None
    s = 1 if face == 0 else -1  # o frame da loja: +x é s no mundo; para a rua é -s em Z

    def at(x, y, out):
        return xc + s * x, floor + y, z0 - s * out

    lock = Inst("Model", "DoorLock")
    shop.add(lock)
    model = Inst("Model", "Look")
    lock.add(model)
    parts = {f"P{k}": ((x, 0.0, -OUT), (0, 1, 0)) for k, x in enumerate(look["x"], 1)}
    swap.anchor(model, f"Tranca{shop_id}", xc, floor, z0, ry=face, parts=parts)

    def up(name, x, y0, y1, r, color, material="SmoothPlastic", **kw):
        px, py, pz = at(x, (y0 + y1) / 2, OUT)
        return common.cyl(model, name, px, py, pz, y1 - y0, 2 * r, color, material, vary_color=False, **DECO, **kw)

    r = look["r"]
    for k, x in enumerate(look["x"], 1):
        up("Encaixe", x, 0.0, 0.3, r + 0.55, look["socket"])
        up("Buraco", x, 0.0, 0.34, r + 0.12, (28, 29, 38))
        up(f"P{k}_Corpo", x, 0.0, 6.9, r * 0.86, look["body"], look["material"])
        for y in (0.9, 2.5, 4.1, 5.7):
            up(f"P{k}_Anel", x, y, y + 0.55, r, look["ring"])
        up(f"P{k}_Tampa", x, 6.7, 7.1, r * 0.95, look["body"], look["material"])
        px, py, pz = at(x, 7.3, OUT)
        light = common.part(f"L{k}_Luz", (1.3, 1.3, 1.3), common.CF(px, py, pz), LIGHT, "Neon", shape=common.BALL, **DECO)
        model.add(light)
    mid, wide, deep = look["post"]
    for side in (-1, 1):
        px, py, pz = at(side * mid, HEAD[1] / 2, OUT)
        up("Lado", side * mid, 0.0, HEAD[1], wide / 2, look["side"])
        swap.hitbox(model, px, py, pz, wide, HEAD[1], deep, ry=face)
    px, py, pz = at(0, (HEAD[0] + HEAD[1]) / 2, OUT)
    beam = common.part("Viga", (2 * mid, HEAD[1] - HEAD[0], HEAD[1] - HEAD[0]), common.CF(px, py, pz), look["beam"], shape=common.CYL, **DECO)
    model.add(beam)

    c = CARD
    px, py, pz = at(0, c["y"], c["out"])
    card = common.pbox(lock, "Card", px, py, pz, c["w"], c["h"], c["t"], c["color"], ry=face, **DECO)
    card.add(card_gui(*CARD_TEXT[shop_id]))
    for side in (-1, 1):  # os barbantes, da viga aos cantos da placa
        top, foot = floor + HEAD[0] + 0.3, py + c["h"] / 2 - 0.12
        sx, _, sz = at(side * c["string"], 0, c["out"])
        common.cyl(lock, "String", sx, (top + foot) / 2, sz, top - foot, 0.1, (242, 236, 220), vary_color=False, **DECO)
    return lock


def card_gui(big, small):
    """O papelão visto da rua: as duas linhas de canetão, a borda mais escura e a fita crepe nos cantos."""
    ink = Color.rgb(*CARD["ink"])

    def line(name, y, h, text):
        return Inst("TextLabel", name, Position=UDim2(0.05, 0, y, 0), Size=UDim2(0.9, 0, h, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True,
                    Font=Token(MARKER), TextColor3=ink)

    def strip(name, x, y, w, h, color, turn=0.0):
        return Inst("Frame", name, Position=UDim2(x, 0, y, 0), Size=UDim2(w, 0, h, 0), BackgroundColor3=Color.rgb(*color), BorderSizePixel=Int(0), Rotation=float(turn))

    dark = tuple(int(0.82 * v) for v in CARD["color"])
    return Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=50.0, LightInfluence=0.35, AutoLocalize=False, children=[
        strip("EdgeTop", 0, 0, 1, 0.035, dark), strip("EdgeFoot", 0, 0.965, 1, 0.035, dark),
        strip("Tape1", 0.02, -0.02, 0.17, 0.15, (246, 232, 186), -8.0), strip("Tape2", 0.81, -0.03, 0.17, 0.15, (246, 232, 186), 6.0),
        line("Big", 0.13, 0.44, big), line("Small", 0.58, 0.3, small),
    ])
