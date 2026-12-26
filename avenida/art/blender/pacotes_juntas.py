#!/usr/bin/env python3
"""Escreve o src/ReplicatedStorage/Shared/GiftLook.luau com as medidas do pombo-correio e das doze embalagens dos presentes (Pacotes.py): onde cada peça
gira, como a tampa abre, onde a corda prende, de onde sai o prêmio, onde o pombo pousa, e as peças simples para quando o modelo não está no jogo.

    python3 avenida/art/blender/pacotes_juntas.py [pasta do Pacotes.py]

Rodar de novo quando o desenho mudar: tests/test_pacotes.py confere se o arquivo do jogo é o deste desenho."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and __name__ == "__main__" else HERE)

from caes_juntas import box, number, row, shape  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared", "GiftLook.luau")
# as cores que viram peça simples: (rótulo, cor, forma) usa a caixa daquela cor no desenho; com tamanho e meio, a medida é a daqui
BOLA, BLOCO, DISCO = "Ball", "Block", "Cylinder"
SIMPLES = {
    "PomboCorreio": [("Corpo", c, BOLA) for c in ("7F97C6", "E3E9F6", "8B5BCB", "2DB48C")] + [("Cabeca", c, BOLA) for c in ("7F97C6", "243873", "FF8B2B", "FFF8EC")]
    + [(r + s, c, BOLA) for r, c in (("Asa", "7F97C6"), ("Ponta", "46568A"), ("Pe", "FF8B2B")) for s in "ED"] + [("Rabo", "46568A", BOLA), ("Bico", "FF8B2B", BOLA), ("Solto", "B56E3B", BLOCO)],
    "PacPao": [("Corpo", "E0A35A", BLOCO), ("Corpo", "DD8F35", BOLA), ("Tampa", "F0C084", BLOCO), ("Dentro", "DD8F35", BOLA)],
    "PacSapato": [("Corpo", "12A79E", BLOCO), ("Tampa", "FF7A2F", BLOCO), ("Dentro", "F7C53A", BOLA), ("Dentro", "A6E34B", BOLA)],
    "PacBiscoito": [("Corpo", "2657D0", DISCO), ("Tampa", "2657D0", DISCO), ("Tampa", "FFC634", DISCO), ("Dentro", "F4553A", BOLA), ("Dentro", "EF3B52", BOLA)],
    "PacSorvete": [("Corpo", "6E3B22", BLOCO), ("Corpo", "FF7FA6", BLOCO), ("Corpo", "FFE8B8", BLOCO), ("Tampa", "F2336A", BLOCO), ("Dentro", "93472A", BOLA), ("Dentro", "E0A05A", BOLA)],
    "PacPizza": [("Corpo", "27A05A", BLOCO), ("Tampa", "E5392E", BLOCO), ("Tampa", "FFCB45", DISCO), ("Dentro", "FFC93C", BOLA), ("Dentro", "D98832", BOLA)],
    "PacMarmita": [("Corpo", "C4CEDD", BLOCO), ("Tampa", "E03A35", BOLA), ("Dentro", "E03A35", BLOCO, (3.1, 0.08, 2.56), (0, 0.04, 0)), ("Dentro", "FFF6E4", BOLA), ("Dentro", "5E2C1C", BOLA)],
    "PacFragil": [("Corpo", "C58B4F", BLOCO), ("Tampa", "DDA96A", BLOCO), ("Tampa2", "DDA96A", BLOCO), ("Dentro", "1FA7A0", BOLA), ("Dentro", "E986B4", BOLA)],
    "PacIsopor": [("Corpo", "B9D2E8", BLOCO), ("Corpo", "FF8A1F", BOLA), ("Tampa", "B9D2E8", BLOCO), ("Dentro", "9BDCF7", BLOCO), ("Dentro", "FF7A3C", BOLA), ("Dentro", "F2453D", BOLA)],
    "PacFerramenta": [("Corpo", "E23A2E", BLOCO), ("Tampa", "E23A2E", BLOCO), ("Tampa2", "E23A2E", BLOCO), ("Dentro", "FFD21F", BOLA), ("Dentro", "2F6FE0", BOLA), ("Dentro", "2D74D6", BLOCO)],
    "PacBau": [("Corpo", "9A5528", BLOCO), ("Tampa", "864619", BLOCO), ("Tampa", "F2B93B", BOLA), ("Dentro", "F09A1A", BOLA), ("Dentro", "E8483F", BOLA)],
    "PacCofre": [("Corpo", "5A5C9E", BLOCO), ("Tampa", "8C97D2", BLOCO), ("Tampa", "F4B63A", BOLA), ("Dentro", "5A5C9E", BLOCO)],
    "PacDourado": [("Corpo", "F9B729", BLOCO), ("Tampa", "FFD25E", BLOCO, (2.13, 0.3, 2.13), (0, 1.65, 0))]
    + [("Tampa", "A8163F", BOLA, (1.15, 0.66, 0.62), (s * 0.62, 2.22, 0)) for s in (-1, 1)] + [("Dentro", "F9B729", BOLA)],
}


def simples(parts, nome, gancho):
    out = []
    for label, cor, forma, *medida in SIMPLES[nome]:
        achada = next(c for c in parts[label] if c.split("|")[0] == cor)
        size, middle = medida if medida else box(parts[label][achada])
        size = [max(0.08, s) for s in size]
        if forma == DISCO:  # o cilindro do Roblox é deitado em X: em pé, gira em Z
            size = [size[1], size[0], size[2]]
        out.append((label, cor, forma, middle, size, 90 if forma == DISCO else 0, achada.partition("|")[2]))
    if gancho:  # o nó e o laço
        x, y, z = gancho
        out += [("Corda", "EBCF8E", BOLA, (x, y - 0.52, z), (0.34, 0.26, 0.3), 0, ""), ("Corda", "EBCF8E", BOLA, (x, y - 0.22, z), (0.42, 0.6, 0.12), 0, "")]
    return out


def topo(m):
    """A altura em que o pombo pousa: o mais alto da embalagem fechada, sem a corda, embaixo dos pés dele."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    pts, faces = [], []
    for g in m.groups.values():
        if g["label"] in ("Corpo", "Tampa", "Tampa2"):
            for f in g["bm"].faces:
                faces.append(list(range(len(pts), len(pts) + len(f.verts))))
                pts += [v.co.copy() for v in f.verts]
    tree, alto = BVHTree.FromPolygons(pts, faces), 0.0
    for s in (-1, 1):
        for x in (0.16, 0.23, 0.3):
            for z in (-0.25, -0.1, 0.02, 0.1):
                p = tree.ray_cast(Vector((s * x + 0.0013, 9, z)), Vector((0, -1, 0)))[0]
                alto = max(alto, p.y if p else 0.0)
    return alto


def piada(m):
    return max(v.co.y for g in m.groups.values() if g["label"] == "Dentro" for v in g["bm"].verts)


def beirada(m, folga=0.06):
    """Os pontos da tampa que chegam primeiro ao chão, seja qual for o lado em que ela caia, a partir da junta dela: o bastante para a conta não errar mais que
    `folga`."""
    import math
    from mathutils import Vector
    pts = [v.co.copy() for g in m.groups.values() if g["label"] == "Tampa" for v in g["bm"].verts]
    lados = [Vector((x, math.cos(math.pi * i / 16), math.sin(math.pi * i / 16))).normalized() for x in (-0.7, -0.35, 0, 0.35, 0.7) for i in range(32)]
    longe = [max(p.dot(d) for p in pts) for d in lados]
    fica, falta = [], list(range(len(lados)))
    while falta:  # o ponto que resolve mais lados de uma vez
        p = max(pts, key=lambda p: (sum(p.dot(lados[i]) > longe[i] - folga for i in falta), round(p.x, 3), round(p.y, 3), round(p.z, 3)))
        fica.append(p)
        falta = [i for i in falta if p.dot(lados[i]) <= longe[i] - folga]
    return fica


def giros(lista):
    return "{ " + ", ".join('{ "%s", %s }' % (e, number(g)) for e, g in lista) + " }"


def juntas(j):
    return "{ " + ", ".join("%s = %s" % (k, row(j[k][0])) for k in sorted(j) if k != "Corpo" or any(j[k][0])) + " }"


def lista(simple, recuo="\t\t\t"):
    out = []
    for label, cor, forma, at, size, vira, stuff in simple:
        campos = ['"%s"' % label, "0x" + cor, '"%s"' % forma, row(at), row(size)] + ([str(vira)] if vira or stuff else []) + (['"%s"' % stuff] if stuff else [])
        out.append("%s{ %s }," % (recuo, ", ".join(campos)))
    return out


def write(P, models):
    bird = P.JUNTAS["PomboCorreio"]
    lines = ['''--[[
	GiftLook: as medidas do pombo-correio e das doze embalagens dos presentes do dia (os modelos do art/blender/Pacotes.py). ESCRITO PELO
	art/blender/pacotes_juntas.py: não mexa à mão. Puro: só números, no quadro do modelo (a origem no chão; a frente para -Z; a esquerda dele em -X; studs e graus).
	  Packs[n]: Name = o modelo · Joints = onde cada rótulo gira · Open (e Open2, a segunda aba) = { eixo x, y, z, graus }: a dobradiça · Fly = a tampa voa e
	  Rest = onde ela cai, encostada no chão { x, y, z, graus em X, Y e Z } · Rim = os cantos da tampa que voa, a partir da junta dela: nenhum passa do chão ·
	  Swap = a trouxa: a Tampa some e o Dentro (o pano aberto) aparece no lugar · Hook = o alto do laço da corda · Mouth = de onde sai o prêmio ·
	  Top = onde o pombo pousa · Joke = até onde a piada (o Dentro) sobe · Box = a caixa dela
	  Bird: Joints, Fold e Salute = os giros da asa guardada e da continência, na ordem { eixo, graus } · Jaw, Lids = o bico e as pálpebras abertos · Grip = onde os pés seguram
	  GiftLook.Get(nome) -> peças simples (como as do MalaLook), para quando o modelo não está no jogo
]]
local GiftLook = {}
''', "GiftLook.Bird = {"]
    lines.append('\tName = "PomboCorreio", Jaw = %s, Lids = %s, Grip = { 0, 0.02, -0.06 },' % (number(P.BICO_ABRE), number(P.PALPEBRA)))
    names = sorted(bird)
    lines.append("\tJoints = {")
    for i in range(0, len(names), 4):
        lines.append("\t\t" + " ".join("%s = %s," % (n, row(bird[n][0])) for n in names[i:i + 4]))
    lines.append("\t},")
    lines.append("\tFold = {\n%s\n\t}," % "\n".join("\t\t%s = %s," % (k, giros(v)) for k, v in sorted(P.DOBRADA.items())))
    lines.append("\tSalute = { %s }," % ", ".join("%s = %s" % (k, giros(v)) for k, v in sorted(P.CONTINENCIA.items())))
    lines += ["\tSimple = {"] + lista(simples(shape(models["PomboCorreio"]), "PomboCorreio", None), "\t\t") + ["\t},", "}", "", "GiftLook.Packs = {"]
    for nome in [n for n in models if n != "PomboCorreio"]:
        d, m = P.DADOS[nome], models[nome]
        lines.append("\t{")
        abre = ["%s = %s" % (k, row(d[k])) for k in ("Open", "Open2") if d[k]]
        abre += ["Fly = true, Rest = %s" % row(d["Rest"])] if d["Rest"] else []
        abre += ["Swap = true"] if d.get("Swap") else []
        lines.append('\t\tName = "%s", %s,' % (nome, ", ".join(abre)))
        lines.append("\t\tHook = %s, Mouth = %s, Top = %s, Joke = %s, Box = %s," % (row(d["Hook"]), row(d["Mouth"]), number(topo(m)), number(piada(m)), row(d["Box"])))
        lines.append("\t\tJoints = %s," % juntas(P.JUNTAS[nome]))
        if d["Rest"]:
            x, y, z = P.JUNTAS[nome]["Tampa"][0]
            rim = [row((p.x - x, p.y - y, p.z - z)) for p in beirada(m)]
            lines.append("\t\tRim = {\n%s\n\t\t}," % "\n".join("\t\t\t%s," % ", ".join(rim[i:i + 6]) for i in range(0, len(rim), 6)))
        lines += ["\t\tSimple = {"] + lista(simples(shape(m), nome, d["Hook"])) + ["\t\t},", "\t},"]
    lines.append('''}

function GiftLook.Get(name: string): { any }?
	local look: any = if name == GiftLook.Bird.Name then GiftLook.Bird else nil
	for _, pack in GiftLook.Packs do
		look = if pack.Name == name then pack else look
	end
	if not look then
		return nil
	end
	local out = {}
	for _, p in look.Simple do
		table.insert(out, { Label = p[1], Color = p[2], Shape = p[3], At = p[4], Size = p[5], Turn = { 0, 0, p[6] or 0 }, Material = p[7] })
	end
	return out
end

return GiftLook
''')
    return "\n".join(lines)


def text():
    import Pacotes
    return write(Pacotes, {m.name: m for m in Pacotes.build()})


if __name__ == "__main__":
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text())
    print(os.path.normpath(OUT))
