"""
Chão em xadrez: uma camada visual fina por cima do Terreno (o Terreno continua sendo o chão de verdade).

Cada região é uma peça de 0,1 de espessura com o topo 0,05 acima do chão (TERRAIN["Top"]), sem colisão, toque nem consulta
(a linha de visão e o raycast do chão continuam vendo o Terreno), com uma Texture de 16 studs por ladrilho (2 x 2
quadrados de 8) na face de cima. Fica de fora tudo que é água: os lagos e o mar da Praia. Região sem ID de imagem não
ganha peça (sem imagem enviada, o chão continua só o Terreno). O Centro Financeiro, que abriu, trocou o piso cinza da obra pela grama
aparada (IMAGES).
"""
from common import GAP, MAP, TERRAIN, box
from rbxlx import Content, Inst, Token

# (claro, escuro) de cada bioma; as imagens avenida/art/checker/xadrez_<chave>.png saem daqui
TONES = {
    "bairro": ((118, 196, 86), (98, 172, 72)),
    "praia": ((244, 226, 170), (232, 210, 150)),
    "deserto": ((236, 160, 84), (222, 142, 70)),
    "neon": ((34, 34, 46), (44, 36, 64)),
    "nobre": ((70, 140, 70), (56, 120, 60)),
    "financeiro": ((150, 156, 170), (132, 138, 152)),
    "montanha": ((244, 248, 255), (222, 232, 246)),
    "vulcao": ((64, 46, 44), (52, 38, 36)),
}
# a região que usa outra imagem no lugar do xadrez dela: (imagem, a cor da peça embaixo), a primeira que já foi enviada
IMAGES = {"financeiro": (("gramado_financeiro", (92, 170, 90)), ("xadrez_nobre", TONES["nobre"][0]))}
ZONE_KEYS = ["bairro", "praia", "deserto", "neon", "nobre", "financeiro", "montanha", "vulcao"]  # zona 1 a 8
WEST = -260  # muro oeste: o chão do lado oeste (praça e bases) vai daqui até o começo da avenida
SIDE = 271  # muros dos lados (|z|)
THICK = 0.12  # (a face de baixo em -0,12: -0,1 é a de baixo dos caminhos e dos pisos finos, que cintilaria)
TILE = 16  # studs por ladrilho (2 x 2 quadrados)
BEACH_ZONE = 2
# A rampa do mar começa 2 voxels (8 studs) antes de Shore e a areia some debaixo da água uns studs depois: a camada
# para ali, senão ficaria no ar em cima da água.
BEACH_DRY = 2 * 4


def _minus(rect, hole):
    """Retângulo (x0, x1, z0, z1) sem o buraco; até 4 retângulos."""
    x0, x1, z0, z1 = rect
    hx0, hx1, hz0, hz1 = hole
    if hx0 >= x1 or hx1 <= x0 or hz0 >= z1 or hz1 <= z0:
        return [rect]
    out = []
    if hx0 > x0:
        out.append((x0, hx0, z0, z1))
    if hx1 < x1:
        out.append((hx1, x1, z0, z1))
    mx0, mx1 = max(x0, hx0), min(x1, hx1)
    if hz0 > z0:
        out.append((mx0, mx1, z0, hz0))
    if hz1 < z1:
        out.append((mx0, mx1, hz1, z1))
    return out


def regions():
    """[(chave, x0, x1, z0, z1)]: o chão seco, sem lagos nem mar."""
    holes = [(px - sx / 2, px + sx / 2, pz - sz / 2, pz + sz / 2) for px, pz, sx, sz in TERRAIN["Ponds"]]
    # (as divisas das zonas ficam 0,05 depois das pontas da pista e das calçadas: faces de lado no mesmo plano cintilam)
    x_start, length = MAP["AvenueStartX"] + GAP, MAP["ZoneLength"]
    bases = [("bairro", (WEST, x_start, -SIDE, SIDE))]
    for i in range(1, MAP["ZoneCount"] + 1):
        half = TERRAIN["Shore"] - BEACH_DRY if i == BEACH_ZONE else SIDE
        bases.append((ZONE_KEYS[i - 1], (x_start + length * (i - 1), x_start + length * i, -half, half)))
    out = []
    for key, rect in bases:
        pieces = [rect]
        for hole in holes:
            pieces = [q for p in pieces for q in _minus(p, hole)]
        out.extend((key, *p) for p in pieces)
    return out


def layer(asset_ids):
    """Folder `Checker` com uma peça por região que tem imagem em asset_ids["xadrez_<chave>"] (ou a dela em IMAGES)."""
    folder = Inst("Folder", "Checker")
    cy = TERRAIN["Top"] + 0.05 - THICK / 2
    for n, (key, x0, x1, z0, z1) in enumerate(regions()):
        choices = (*IMAGES.get(key, ()), (f"xadrez_{key}", TONES[key][0]))
        url, light = next(((asset_ids[name], tone) for name, tone in choices if asset_ids.get(name)), (None, None))
        if not url:
            continue
        p = box(f"Checker_{key}_{n}", (x0 + x1) / 2, cy, (z0 + z1) / 2, x1 - x0, THICK, z1 - z0, light,
                collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
        p.add(Inst("Texture", "Xadrez", Face=Token(1), StudsPerTileU=float(TILE), StudsPerTileV=float(TILE), Texture=Content(url)))
        folder.add(p)
    return folder
