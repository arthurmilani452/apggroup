"""Os pavimentos que a base ganha a cada nível dentro de um minério (Shared/LevelBook: 30 níveis, 8 minérios): Andar2 a Andar8, um por minério, da Pedra em diante.

O nível que traz o minério põe o andar dele inteiro (Predio<n>, 8 studs, com varanda e enfeites); cada nível depois dele põe um destes em cima, embaixo do telhado:
é o mesmo andar, sem o que é dos passos (P2_ a P4_) nem o telhado (Topo_), mais baixo (ALTO studs). O da Pedra é só o de cima dos dois dela, sem o térreo.

Rodar: python3 avenida/art/blender/build_all.py Andares"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import lowpoly as lp  # noqa: E402,I001
import Predios  # noqa: E402

ALTO = 5.6  # Shared/LevelBook.Tower.Extra
CORTE = {2: 8.3}  # de que altura para cima vale o andar do Predio<n> (o da Pedra tem dois: vale o de cima)
TETO = {2: 16.0}  # onde ele acaba no Predio<n>
SAI = re.compile(r"^(P\d|Topo\d?)_")


def p_claro():
    return Predios.TOM[2][1]


def andar(n):
    m = Predios.FAZ[n - 1]()
    m.name, m.limit = f"Andar{n}", 2600
    base, topo = CORTE.get(n, 0.0), TETO.get(n, 8.0)
    for chave in [k for k, g in m.groups.items() if SAI.match(g["label"] + "_") or SAI.match(g["label"])]:
        m.groups[chave]["bm"].free()
        del m.groups[chave]
    for g in m.groups.values():
        bm = g["bm"]
        if g["label"] == "Pivot":
            continue
        if base:
            tudo = bm.verts[:] + bm.edges[:] + bm.faces[:]
            corte = bmesh.ops.bisect_plane(bm, geom=tudo, plane_co=(0, base, 0), plane_no=(0, 1, 0), clear_inner=True)
            aberta = [e for e in corte["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if aberta:
                bmesh.ops.holes_fill(bm, edges=aberta, sides=0)
        for v in bm.verts:
            v.co.y = (v.co.y - base) * ALTO / (topo - base)
        bm.normal_update()
    if n == 2:  # no Predio2 o meio da frente é liso (a portaria fica ali embaixo): aqui em cima ele ganha as janelas dele
        p = Predios.Predio.__new__(Predios.Predio)
        p.m, frente = m, Predios.lado("F", 30.0, 25.9, -0.05)
        for i, u in enumerate((-4.9, 0.0, 4.9)):
            p.janela(frente, u, 2.55, Predios.arco(2.5, 2.8, 5), p_claro(), Predios.NOITE if i == 1 else Predios.LUZ, ("Quina", "Vidro" if i == 1 else "Janela"), larga=0.5, sai=0.62,
                     chanfro=0.2, grade=((0, -0.15, 0.24, 2.6),), peitoril=3.8, h=2.8)
    vazias = [k for k, g in m.groups.items() if not g["bm"].faces]
    for k in vazias:
        del m.groups[k]
    return m


def build():
    return [andar(n) for n in range(2, 9)]


if __name__ == "__main__":
    lp.run(build)
