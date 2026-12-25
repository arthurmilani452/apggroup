"""Rolo de fumaça de desenho animado (a cena de abertura, StarterPlayerScripts/Opening.luau): uma bola de gomos fofos, para o pneu cantando e a
troca do ator pela pessoa não serem bolas lisas. Cada rolo da cena é uma cópia desta, girada de um jeito e no tamanho da vez; a cor quem põe é a
cena. Cabe num cubo de 1 stud, com a origem no meio."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
import bmesh  # noqa: E402  (o bmesh e o mathutils só existem depois do bpy, que o lowpoly carrega)
from mathutils import Euler, Matrix, Vector  # noqa: E402

CLOUD = lp.rgb(242, 239, 234)
# os gomos: (para onde, quanto sai do meio, raio), do maior para o menor; nenhum do tamanho do vizinho
LUMPS = [((0.1, 0.9, 0.2), 0.3, 0.36), ((0.95, 0.1, 0.1), 0.34, 0.31), ((-0.8, 0.3, 0.5), 0.33, 0.33), ((-0.35, -0.2, -0.95), 0.34, 0.31), ((0.3, -0.35, 0.95), 0.35, 0.29),
         ((0.55, 0.45, -0.75), 0.36, 0.27), ((-0.6, -0.75, 0.05), 0.34, 0.29), ((0.45, -0.85, -0.2), 0.35, 0.27), ((-0.75, 0.45, -0.5), 0.37, 0.24), ((0.7, 0.45, 0.65), 0.4, 0.22)]


def shape_cloud(bm):
    """O cacho de bolas sem o que fica por dentro: a dobra entre dois gomos é a bola de um entrando na do outro, limpa de qualquer lado."""
    balls = [(Vector(way).normalized() * out, r) for way, out, r in LUMPS]
    for k, (center, r) in enumerate(balls):
        new = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(center) @ Euler((k * 1.1, k * 0.7, k * 0.4)).to_matrix().to_4x4())["verts"]
        lost = [f for f in {f for v in new for f in v.link_faces}
                if any(j != k and all((v.co - c).length < far * 0.985 for v in f.verts) for j, (c, far) in enumerate(balls))]
        bmesh.ops.delete(bm, geom=lost, context="FACES")
    low = [min(v.co[k] for v in bm.verts) for k in range(3)]
    high = [max(v.co[k] for v in bm.verts) for k in range(3)]
    for v in bm.verts:  # o cubo de 1 stud, com o meio na origem
        v.co = Vector([(v.co[k] - (low[k] + high[k]) / 2) / (high[k] - low[k]) for k in range(3)])


def build():
    m = lp.Model("Fumacinha", limit=600, view=(1.0, 0.6, -1.4), sharp=math.radians(26))
    m.add("Nuvem", CLOUD, shape_cloud)
    return m


if __name__ == "__main__":
    lp.run(build)
