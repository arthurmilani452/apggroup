"""
Postos policiais e viaturas paradas (fase 3, parte C, Task 3), a pasta Workspace.Police:
  Post_<zona>     peça fantasma no chão da calçada, com o atributo Zone (2 a 6: a zona 1, a do tutorial, e a praça não têm
                  polícia), no meio de uma pista dos pedestres (Map.Walkways) da zona, num trecho que o gerador já deixou livre de
                  porta, poste e móvel (a pista só existe onde nada atrapalha). É de onde o Game/Police faz a patrulha.
  Viatura_<zona>  a âncora de troca Viatura na rua junto do meio-fio, ao lado do posto: Model3D, Anchor fantasma e Hitbox que
                  colide, como os carros parados. O corpo de blocos por baixo (que fica de reserva quando o modelo do Blender
                  chega) é um carro azul-escuro e branco, com duas peças Giroflex de 0,5 stud (atributo Color 1 e 2) no teto, que a
                  tela de cada jogador pisca (WorldLife, atributo Siren; Config.Police.Post). Nenhuma pista passa por baixo dela.
Nada aqui sorteia: as pistas e as peças do mapa já montadas decidem onde cada coisa fica.
"""
import math

import common
import props
import travessas
import world
from decor import D, DL, frame
from rbxlx import Inst
from swap import anchor, hitbox

ZONES = (2, 3, 4, 5, 6)
# (x, lado) de onde se procura o lugar do posto, no lugar do meio da zona: no Centro Financeiro, logo depois do arco e do outro lado da rua do Banco
PREFER = {6: (1260.0, 1)}
CAR_S = 1.45  # a escala da viatura: o teto na altura da cabeça do boneco (a mesma do Config.Police.Post.Scale e da cena de abertura)
BODY_W, BODY_L = 4.54 * CAR_S, 9.3 * CAR_S  # a carroceria (largura, comprimento): a do modelo do Blender, 6,6 por 13,5 studs
BODY_H = 4.2 * CAR_S  # do chão ao alto do giroflex: 6,1 studs
CURB = travessas.ASPHALT  # a beira do asfalto; a viatura fica encostada nela
GAP = 0.6  # folga entre a viatura e a sarjeta (studs)
LANE_MIN = 14.0  # só pistas com pelo menos isso de comprimento hospedam o posto (a viatura fica ao lado, com folga)
STEP = 4.0  # de quanto em quanto se tenta um lugar ao longo da pista
CORNER = 4.0  # longe disto da curva da esquina de uma travessa: ninguém para carro na boca da rua
WIDTH = 0.5  # a folga extra (studs) de cada lado ao conferir a viatura com o mapa

NAVY, WHITE, GLASS, WHEEL = (28, 46, 108), (240, 242, 248), (60, 85, 120), (34, 34, 40)
SIREN = 0.5  # o lado do giroflex (studs)
SIREN_COLORS = {1: (255, 40, 40), 2: (40, 90, 255)}  # Config.Police.Post.Colors, na ordem do atributo Color


def _lane_spans(walkways):
    """As pistas das zonas com polícia: [(zona, (x, z) do meio, (ux, uz) do comprimento, comprimento, y do chão)]."""
    out = []
    for lane in walkways.children:
        zone = lane.attributes.get("Zone")
        if zone not in ZONES:
            continue
        cf, size = lane.props["CFrame"], lane.props["Size"]
        r = cf.r
        out.append((zone, (cf.p[0], cf.p[2]), (r[0], r[6]), size.x, cf.p[1] - size.y / 2))
    return out


def _free(obstacles, x, z, ry):
    """A caixa da viatura em (x, z) girada ry, crescida WIDTH, não toca nenhuma peça do mapa na altura do carro (o pé passa por
    cima do que é baixo, como o meio-fio)?"""
    L = frame(x, z, ry)
    margin = WIDTH
    for k in range(-2, 3):  # 5 cortes ao longo da largura, cada um do rabo ao nariz
        a, b = L(k * BODY_W / 4, -BODY_L / 2), L(k * BODY_W / 4, BODY_L / 2)
        for shape in obstacles:
            if world._span_hit(a, b, shape, margin):
                return False
    return True


def _body(m, x, z, ry, y0):
    """O corpo de blocos: carro de polícia azul-escuro e branco, frente para +Z local, com as duas peças Giroflex no teto."""
    s = CAR_S
    L = frame(x, z, ry)
    bw, bl = BODY_W, BODY_L
    yb = y0 + 0.6 * s
    DL(m, "CarBody", L, 0, 0, yb + 0.8 * s, bw, 1.6 * s, bl, NAVY, "SmoothPlastic", ry, shadow=True, exact=True)
    for k in (-1, 1):  # a faixa branca das portas
        DL(m, "DoorStripe", L, k * (bw / 2 + 0.02), -0.4 * s, yb + 0.8 * s, 0.06, 0.9 * s, 3.6 * s, WHITE, "SmoothPlastic", ry,
           exact=True, shadow=False)
    ytop = yb + 1.6 * s
    cab_h = 1.45 * s
    DL(m, "CarCabin", L, 0, -0.5 * s, ytop - 0.05 + cab_h / 2, bw - 0.6 * s, cab_h, 4.5 * s, WHITE, "SmoothPlastic", ry, shadow=True,
       exact=True)
    DL(m, "CarGlass", L, 0, -0.5 * s, ytop + 0.62 * s, bw - 0.5 * s, 0.85 * s, 4.6 * s, GLASS, "Glass", ry, exact=True, shadow=False)
    roof = ytop - 0.05 + cab_h
    DL(m, "LightBar", L, 0, -0.5 * s, roof + 0.1, bw - 1.4 * s, 0.2, 0.9, (30, 32, 40), "SmoothPlastic", ry, exact=True, shadow=False)
    for color_id, k in ((1, -1), (2, 1)):
        g = DL(m, "Giroflex", L, k * 1.0 * s, -0.5 * s, roof + 0.2 + SIREN / 2, SIREN, SIREN, SIREN, SIREN_COLORS[color_id], "Neon", ry,
               exact=True, shadow=False)
        g.attributes["Color"] = color_id
    rw = 0.95 * s
    for k in (-1, 1):
        for j in (-1, 1):
            wx, wz = L(k * (bw / 2 - 0.25 * s), j * 2.9 * s)
            props._cyl_yaw(m, "Wheel", wx, y0 + rw, wz, 0.9 * s, 2 * rw, ry, WHEEL, "Slate", shadow=False, exact=True)
    DL(m, "Headlights", L, 0, bl / 2 + 0.05, yb + 1.0 * s, bw - 0.8 * s, 0.45 * s, 0.1, (255, 240, 190), "SmoothPlastic", ry,
       exact=True, shadow=False)
    DL(m, "Taillights", L, 0, -bl / 2 - 0.05, yb + 1.0 * s, bw - 0.8 * s, 0.4 * s, 0.1, (220, 40, 40), "SmoothPlastic", ry,
       exact=True, shadow=False)


def build_police(m, shop_folder, walkways):
    """A pasta Police: um posto e uma viatura por zona com polícia (2 a 6), do mapa `m`, das lojas e das pistas já montados."""
    folder = Inst("Folder", "Police")
    spans = _lane_spans(walkways)
    parts = world._walk_parts([m, shop_folder])
    y0 = world.ROAD
    # o que o carro bate: o que passa de step e fica abaixo do giroflex, e a pintura da pista que não pode ficar embaixo dele
    # (a faixa de pedestre, que tem 0,05 de altura, o bueiro, a seta, o DEVAGAR e a lombada)
    obstacles = [shape for p, shape, _ in parts
                 if (shape[-1] > y0 + world.WALK["step"] and shape[-2] < y0 + BODY_H) or p.name in ("Zebra", "Manhole", "ArrowShaft", "SlowText", "Bump")]
    for zone in ZONES:
        center, only = PREFER.get(zone, (world.zone_x0(zone) + world.ZL / 2, 0))
        # as pistas de cada lado, as mais perto do meio da zona primeiro; em cada uma, os lugares do meio para as pontas
        spots = []
        for z, (cx, cz), (ux, uz), length, ground in _lane_spans(walkways):
            if z != zone or length < LANE_MIN or cz * only < 0:
                continue
            k = 0
            while abs(k) * STEP <= length / 2 - 2.0 + 1e-9:
                spots.append((abs(cx + ux * k * STEP - center), cx + ux * k * STEP, cz + uz * k * STEP, ground))
                k = -k if k > 0 else -k + 1
        spots = sorted(s for s in spots if all(abs(s[1] - x) >= travessas.MOUTH + CORNER + BODY_L / 2 for x, _ in travessas.mouths()))
        for _, px, pz, ground in spots:
            side = 1 if pz > 0 else -1
            cz = side * (CURB - GAP - BODY_W / 2)
            ry = 90 if side > 0 else 270  # de frente para o sentido de quem anda rente a esse meio-fio (a direita da mão)
            if _free(obstacles, px, cz, ry):
                break
        else:
            raise RuntimeError(f"zona {zone}: nenhum lugar livre para o posto e a viatura")
        post = common.ghost(folder, f"Post_{zone}", round(px, 3), round(ground + 0.1, 3), round(pz, 3), 1.5, 0.2, 1.5)
        post.attributes["Zone"] = zone
        car = Inst("Model", f"Viatura_{zone}")
        car.attributes["Siren"] = True
        _body(car, px, cz, ry, y0)
        anchor(car, "Viatura", px, y0, cz, ry=ry, scale=CAR_S)
        hitbox(car, px, y0 + 0.6 * CAR_S + 0.8 * CAR_S, cz, BODY_W, 1.6 * CAR_S, BODY_L, ry=ry)
        folder.add(car)
    return folder
