"""
As figurinhas da COMUNIDADE e do LIKE (ClubCard e ClubStrip): comunidade, a caixa de presente com a patinha do Critter Club, e curtir, a mãozinha de joinha
com a luva branca do ladrão, a manga azul do gorro dele. São só imagem: não viram modelo do mapa. Fundo transparente e o contorno de tinta das figurinhas
que aparecem pequenas (icones_veiculos). Sem letras. Saída: avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_clube.py                      # as três
  python3 avenida/art/icones_clube.py curtir               # só essa
  python3 avenida/art/icones_clube.py --em=/pasta curtir   # noutra pasta, para olhar antes
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import desenhos_base as desenhos  # noqa: E402
import desenhos_coisas as coisas  # noqa: E402
import icones_veiculos as foto  # noqa: E402
import lowpoly as lp  # noqa: E402
from PIL import Image  # noqa: E402

LARANJA, TAMPA = lp.rgb(255, 138, 32), lp.rgb(255, 160, 54)
FITA, NO = lp.rgb(74, 66, 214), lp.rgb(58, 50, 188)
CREME = lp.rgb(255, 240, 210)
LUVA, PUNHO = lp.rgb(214, 207, 200), lp.rgb(196, 188, 184)  # (a luz do estudo clareia: na figura saem branco e creme)
MANGA, MANGA_ESCURA = base.BLUE, base.BLUE_DARK
OURO = lp.rgb(246, 176, 28)


def shape_almofada(bm, bolas, macio, fundo, voltas=96, aneis=12):
    """A almofada da pata: o contorno liso em volta das `bolas` (x, y, raio) coladas umas nas outras (`macio` = quanto a emenda some), estufado para a frente."""
    def fora(x, y):  # a distância até as bolas, com a emenda derretida
        return -macio * math.log(sum(math.exp(-(math.hypot(x - bx, y - by) - r) / macio) for bx, by, r in bolas))
    cx, cy = (sum(b[k] for b in bolas) / len(bolas) for k in (0, 1))
    contorno = []
    for k in range(voltas):
        a = 2 * math.pi * k / voltas
        perto, longe = 0.0, 3.0
        for _ in range(40):
            meio = (perto + longe) / 2
            perto, longe = (meio, longe) if fora(cx + meio * math.cos(a), cy + meio * math.sin(a)) < 0 else (perto, meio)
        contorno.append((perto * math.cos(a), perto * math.sin(a)))
    filas = []
    for r in range(aneis + 1):
        a = math.radians(88) * r / aneis
        filas.append([bm.verts.new((cx + x * math.cos(a) ** 0.7, cy + y * math.cos(a) ** 0.7, -fundo * math.sin(a))) for x, y in contorno])
    for a, b in zip(filas, filas[1:]):
        for k in range(voltas):
            n = (k + 1) % voltas
            bm.faces.new((a[k], b[k], b[n], a[n]))
    bm.faces.new(filas[-1])
    bm.faces.new(filas[0][::-1])


def suave(pontos, passos=6):
    """O mesmo caminho com mais pontos, em curva (Catmull-Rom): o tubo dobra sem quina."""
    saida = []
    for k in range(len(pontos) - 1):
        a, b, c, d = (pontos[max(0, min(len(pontos) - 1, k + q))] for q in (-1, 0, 1, 2))
        for q in range(passos):
            t = q / passos
            saida.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in range(len(a))))
    return saida + [tuple(pontos[-1])]


def dedo(m, nome, pontos, segments=32):
    """`pontos` = (x, y, z, grossura): um dedo gordo, com a ponta redonda."""
    curva = suave(pontos)
    m.tube(nome, LUVA, [q[:3] for q in curva], [q[3] for q in curva], segments=segments, cap_rings=9)


def comunidade():
    """A caixa gorda, de frente e um pouco de cima, com o laço em cima e a patinha estufada no meio da frente."""
    m = lp.Model("comunidade", limit=10**9, view=(0.34, 0.40, -1.3), sharp=math.radians(50))
    m.box("Caixa", LARANJA, (3.1, 2.5, 2.7), (0, 1.25, 0), bevel=0.24, segments=6)
    m.box("Tampa", TAMPA, (3.5, 0.82, 3.1), (0, 2.72, 0), bevel=0.26, segments=6)
    m.box("Fita", FITA, (0.8, 0.9, 3.22), (0, 2.73, 0), bevel=0.24, segments=5)  # só na tampa: a frente é da patinha
    m.box("Fita", FITA, (3.62, 0.9, 0.8), (0, 2.73, 0), bevel=0.24, segments=5)
    for s in (-1, 1):
        m.add("Laco", FITA, base.shape_alca, lp.place((s * 0.08, 3.42, 0), (0, 90 - s * 90, s * 34)), comprido=1.85, meia_altura=0.6, largura=1.15, grossura=0.34)
        m.box("Laco", NO, (1.3, 0.15, 0.56), (s * 0.7, 3.24, -0.7), (0, s * 42, -s * 6), bevel=0.06, segments=3)
    m.sphere("No", NO, 0.46, (0, 3.45, -0.02), scale=(1.0, 0.92, 1.2), segments=32, rings=18)
    # a patinha: a almofada lisa e os quatro dedos em leque
    z = -1.33
    m.add("Pata", CREME, shape_almofada, lp.place((0, 0, z)), bolas=((0, 1.08, 0.5), (0.42, 0.74, 0.4), (-0.42, 0.74, 0.4)), macio=0.12, fundo=0.34)
    for s in (-1, 1):
        m.sphere("Pata", CREME, 0.31, (s * 0.34, 1.95, z), rot=(0, 0, -s * 8), scale=(0.88, 1.2, 0.8), segments=32, rings=18)
        m.sphere("Pata", CREME, 0.28, (s * 0.92, 1.5, z), rot=(0, 0, -s * 30), scale=(0.88, 1.2, 0.8), segments=32, rings=18)
    return m


def curtir():
    """O joinha, visto do lado dos dedos: a palma gorda, os quatro dedos dobrados na frente, o dedão em pé, o punho enrolado da luva e a manga. Quem olha vê
    o X ao contrário (a frente é o -Z): aqui u cresce para a direita de quem vê."""
    m = lp.Model("curtir", limit=10**9, view=(-0.30, 0.20, -1.3), sharp=math.radians(70))

    def p(u, v, z):
        return (-u, v, z)
    m.box("Palma", LUVA, (3.1, 2.98, 1.75), p(-0.22, 0.0, 0.0), bevel=0.7, segments=10)
    for k, (v, longe, grosso) in enumerate(((1.02, 1.42, 0.45), (0.25, 1.58, 0.48), (-0.52, 1.5, 0.45), (-1.2, 1.28, 0.39))):
        dedo(m, "Dedo%d" % k, [(*p(0.3, v, 0.5), grosso), (*p(longe - 0.3, v, 0.35), grosso), (*p(longe, v, -0.2), grosso), (*p(longe - 0.3, v, -0.82), grosso), (*p(0.55, v, -1.08), grosso), (*p(-0.12, v + 0.03, -1.05), grosso * 0.96)])
    dedo(m, "Dedao", [(*p(-0.95, 0.0, -0.45), 0.72), (*p(-0.78, 0.95, -0.55), 0.7), (*p(-0.42, 1.85, -0.45), 0.6), (*p(-0.2, 2.55, -0.3), 0.56), (*p(-0.24, 3.15, -0.18), 0.52)])
    # o punho enrolado e a manga, no eixo do braço
    m.torus("Punho", PUNHO, 1.02, 0.36, p(-1.62, -0.2, 0.0), rot=(0, 0, 90), segments=56, tube_segments=22)
    m.cylinder("Manga", MANGA, 1.5, 1.14, p(-2.4, -0.26, 0.0), axis="X", segments=56, bevel=0.2)
    m.torus("Barra", MANGA_ESCURA, 1.0, 0.24, p(-3.12, -0.26, 0.0), rot=(0, 0, 90), segments=56, tube_segments=18)
    return m


def favoritar():
    """A estrela da página do jogo, gordinha, com a máscara e os olhos de ladrão: quem favorita acha a base de novo amanhã."""
    m = desenhos.Figura("favoritar", vista=(-0.16, 0.14, 1))

    def estufa(x, y):  # a barriga da estrela: o meio salta para a frente
        return 0.5 * math.exp(-(x * x + y * y) / 3.2)
    m.fofo("Estrela", OURO, desenhos.arredonda(base.estrela(3.1, 0.6), 0.5), r=0.7, alto=0.6, forma=estufa)
    with m.em((0, 0.36, 1.12), (0, 0, -4), 0.8):
        coisas.mascara(m, faixa=MANGA)
    return m


ICONS = {"comunidade": comunidade, "curtir": curtir, "favoritar": favoritar}


def desenha(nome, pasta):
    path = os.path.join(pasta, nome + ".png")
    base.render(ICONS[nome](), path, foto.EDGE, rim=0.7)  # (menos luz de trás: a luva branca e a tampa não estouram)
    arte = Image.open(path).convert("RGBA")
    foto.contorno(arte, foto.recorte(arte)).save(path, optimize=True)


if __name__ == "__main__":
    pasta, nomes = base.OUT, []
    for arg in sys.argv[1:]:
        if arg.startswith("--em="):
            pasta = arg[5:]
        else:
            nomes.append(arg)
    os.makedirs(pasta, exist_ok=True)
    for nome in nomes or ICONS:
        desenha(nome, pasta)
        print("ok", nome, flush=True)
