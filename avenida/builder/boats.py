"""
Barcos e píer da Praia (fase 3, Task 12): as medidas dos modelos do Blender (art/blender/Barcos.py) num lugar só, para o
desenho, o gerador (props.py e world.py) e os testes baterem.

Barcos: cada um desenhado na escala 1 com a Pivot no NÍVEL DA ÁGUA (y = 0: o casco afunda abaixo, a borda sai acima) e a
proa para +Z local (como o props.boat em blocos). `hull` = (W, z0, z1, quilha, convés): a largura, a popa e a proa em z, o
fundo do casco e o topo do convés (onde se pisa) em y. É a caixa do casco, a Hitbox (dá para subir no barco nadando).
`casco`: se a âncora repinta o casco (Color_Casco, a cor do casco em blocos); a boia de pato fica sempre amarela.

Pier: píer de madeira de 4 x 24 com estacas, desenhado com a Pivot no chão da areia (y = 0 = o FLOOR do mapa), no meio do
tabuado, com o mar no +Z local. O tabuado tem o topo em `top` (no mapa, 0,6: o mesmo da passarela de madeira que vem da
calçada) e `thick` de espessura: é a Hitbox. Os 2 barcos amarrados ficam um de cada lado, com `gap` de água entre o
casco e o tabuado e o meio do casco a `moor` da ponta do mar; as cordas do modelo descem das estacas da ponta até eles.
"""

BOATS = {
    "Lancha": dict(hull=(4.2, -5.0, 6.2, -0.55, 1.0), casco=True),
    "Veleiro": dict(hull=(4.0, -5.2, 6.0, -0.6, 0.95), casco=True),
    "BarcoPesca": dict(hull=(4.8, -5.6, 6.6, -0.7, 1.1), casco=True),
    "Caiaque": dict(hull=(1.6, -3.3, 3.3, -0.3, 0.45), casco=True),
    "BoiaPato": dict(hull=(5.2, -3.6, 3.0, -0.9, 1.8), casco=False),
}
MOTOR = ("Lancha", "BarcoPesca")  # o props.boat sem vela sorteia entre estes; com vela é o Veleiro

PIER = dict(width=4.0, length=24.0, top=0.75, thick=0.4, gap=0.45, moor=4.0)


def hull_box(name):
    """A caixa do casco (a Hitbox) na escala 1, no frame da âncora: (cx, cy, cz, sx, sy, sz, redondo)."""
    W, z0, z1, keel, deck = BOATS[name]["hull"]
    return (0.0, (keel + deck) / 2, (z0 + z1) / 2, W, deck - keel, z1 - z0, False)


def solid_boxes(name):
    """As caixas que colidem (só o casco; o píer: só o tabuado), na escala 1: (cx, cy, cz, sx, sy, sz, redondo)."""
    if name == "Pier":
        p = PIER
        return [(0.0, p["top"] - p["thick"] / 2, 0.0, p["width"], p["thick"], p["length"], False)]
    return [hull_box(name)]


def moor_offset(name):
    """(u, w) da âncora de um barco amarrado no frame do píer, do lado +u (o -u é o espelho em u): o casco paralelo ao
    tabuado, a proa para o mar, `gap` do tabuado e o meio do casco a `moor` da ponta do mar."""
    W, z0, z1, _, _ = BOATS[name]["hull"]
    p = PIER
    u = p["width"] / 2 + p["gap"] + W / 2
    w = p["length"] / 2 - p["moor"] - (z0 + z1) / 2
    return u, w
