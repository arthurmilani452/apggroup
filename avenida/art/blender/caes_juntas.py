#!/usr/bin/env python3
"""Escreve o src/ReplicatedStorage/Shared/DogLook.luau com as medidas dos cinco cachorros da casa (Caes.py) e dos cinco visuais raros (Feras.py): onde cada
peça gira, para onde a orelha levanta, o quanto o corpo desce para deitar, o quanto sobe de barriga para cima, onde os dentes seguram, como as asas abrem, e as
peças simples para quando o modelo não está no jogo.

    python3 avenida/art/blender/caes_juntas.py [pasta do Caes.py]

Rodar de novo quando o desenho mudar: tests/test_guardas.py confere se o arquivo do jogo é o deste desenho."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and __name__ == "__main__" else HERE)

OUT = os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared", "DogLook.luau")
KINDS = ["Caramelo", "Salsicha", "Marombeiro", "Agente", "TresCabecas"]
LOOKS = ["Cristal", "Anjo", "Dragao", "Carneiro", "Galaxia"]  # os raros, na ordem dos Rigs 6 a 10
# de barriga para cima, o rabo (graus) em que ele deita na grama em vez de entrar no chão; o dos raros sai da conta (rabo_na_grama)
FLAT = {"Caramelo": -86, "Salsicha": -52, "Marombeiro": -66, "Agente": -76, "TresCabecas": -94}
# a cor do clarão de cada um
TINT = {"Cristal": 0x5FDCFF, "Anjo": 0xFFE08C, "Dragao": 0xFF7A1A, "Carneiro": 0xFFB51E, "Galaxia": 0xA85CFF}
BELLY = 52  # de barriga para cima, o queixo vai para o peito e o alto da cabeça para a frente (graus)
HEADS = ("Cabeca", "CabecaE", "CabecaD")
FLOAT = 0.14  # a folga entre o anel do Galáxia e a grama (o balanço de quem flutua)
CHILD = {"Boca": "Cabeca", "OlhoE": "Cabeca", "OlhoD": "Cabeca", "OrelhaE": "Cabeca", "OrelhaD": "Cabeca", "BocaE": "CabecaE", "OlhosE": "CabecaE", "BocaD": "CabecaD", "OlhosD": "CabecaD"}


def shape(model, skip=()):
    """{ rótulo: { cor: [pontos] } } do desenho. skip: as cores que não contam (o fogo, que atravessa a grama)."""
    out = {}
    for group in model.groups.values():
        name = model.part_name(group).split("_")
        if name[0] == "Pivot" or name[1] in skip:
            continue
        dots = [tuple(v.co) for v in group["bm"].verts if v.link_faces]
        if dots:
            out.setdefault(name[0], {}).setdefault(name[1] + ("|" + name[2] if len(name) > 2 else ""), []).extend(dots)
    return out


def turn_x(p, at, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    y, z = p[1] - at[1], p[2] - at[2]
    return p[0], at[1] + y * c - z * s, at[2] + y * s + z * c


def turn(p, at, x=0.0, y=0.0, z=0.0):
    """O turn() do DogMoves: gira z, depois x, depois y em volta de at."""
    a, b, c = p[0] - at[0], p[1] - at[1], p[2] - at[2]
    k, s = math.cos(math.radians(z)), math.sin(math.radians(z))
    a, b = a * k - b * s, a * s + b * k
    k, s = math.cos(math.radians(x)), math.sin(math.radians(x))
    b, c = b * k - c * s, b * s + c * k
    k, s = math.cos(math.radians(y)), math.sin(math.radians(y))
    return at[0] + a * k + c * s, at[1] + b, at[2] - a * s + c * k


def around(p, at, axis, degrees):
    """p girado em volta do eixo que passa por at."""
    v = [p[i] - at[i] for i in range(3)]
    k, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    dot = sum(axis[i] * v[i] for i in range(3))
    cross = (axis[1] * v[2] - axis[2] * v[1], axis[2] * v[0] - axis[0] * v[2], axis[0] * v[1] - axis[1] * v[0])
    return tuple(at[i] + v[i] * k + cross[i] * s + axis[i] * dot * (1 - k) for i in range(3))


def rabo_na_grama(tail, at, tip, flip):
    """De barriga para cima, o menor ângulo do rabo em que ele fica na grama, e não dentro do chão (nunca menos que 60: caído, e não duro)."""
    def low(deg):
        return min(turn(turn(p, at["Rabo"], x=-deg), at["Corpo"], x=tip, z=180)[1] + flip for p in tail)
    good = [deg for deg in range(-60, -141, -2) if low(deg) >= -0.05]
    return good[0] if good else max(range(-60, -141, -2), key=low)


def box(dots):
    lo, hi = [min(p[i] for p in dots) for i in range(3)], [max(p[i] for p in dots) for i in range(3)]
    return [hi[i] - lo[i] for i in range(3)], [(hi[i] + lo[i]) / 2 for i in range(3)]


def rig_of(model, joints, ears, spots, flat=None):
    parts = shape(model)
    points = {label: [p for dots in colors.values() for p in dots] for label, colors in parts.items()}
    hard = {label: [p for dots in colors.values() for p in dots] for label, colors in shape(model, spots.get("fogo", ())).items()}
    at = {label: spot for label, (spot, _) in joints.items()}
    every = [p for dots in points.values() for p in dots]
    # o anel do Galáxia não entra no chão: ele deita, dorme e ganha carinho flutuando
    ring = [around(p, at["Aro"], spots["aro"][1], deg) for p in points["Aro"] for deg in range(0, 360, 15)] if spots.get("aro", ("",))[0] == "Corpo" else []
    # deitado: a barriga no chão (um dedo afundada na grama), e cada par de patas vira para a frente até encostar nele também
    lie = min(p[1] for p in points["Corpo"]) + 0.06

    def paws(labels, deg):
        return min(turn_x(p, at[label], deg)[1] for label in labels for p in points[label]) - lie
    fold = [min(range(56, 105), key=lambda deg: abs(paws(labels, deg) + 0.03)) for labels in (("PataFE", "PataFD"), ("PataTE", "PataTD"))]
    if ring:
        lie, fold = min(p[1] for p in ring) - FLOAT, spots["voa"]
    # de barriga para cima: o corpo virado em volta do meio dele e a cabeça deitada para a frente; inclina até o traseiro e a cabeça encostarem juntos no
    # chão, e sobe até nada passar dele
    mid = at["Corpo"]
    back, crown = [], []
    for label, dots in hard.items():
        head = label if label in HEADS else CHILD.get(label)
        if head or label == "Corpo":
            for p in dots:
                q = turn_x(p, at[head], -spots.get("queixo", BELLY)) if head else p
                (crown if head else back).append((2 * mid[0] - q[0], 2 * mid[1] - q[1], q[2]))

    back += [(2 * mid[0] - p[0], 2 * mid[1] - p[1], p[2]) for p in ring]

    def lowest(dots, tip):
        return min(turn_x(p, mid, tip)[1] for p in dots)
    lo, hi = 0.0, 30.0
    for _ in range(24):
        tip = (lo + hi) / 2
        if lowest(back, tip) > lowest(crown, tip):
            lo = tip
        else:
            hi = tip
    low = min(lowest(back, tip), lowest(crown, tip))
    size, middle = box(every)
    head, _ = box(points["Cabeca"])
    loose = spots.get("solto") or ("Corpo", "X", 25)
    loose = loose if isinstance(loose, (tuple, list)) else (loose, "X", 25)
    crown = max(points["Cabeca"] + (points["Aro"] if "Aro" in points and not ring else []), key=lambda p: p[1])
    flip = -low - 0.05 + (FLOAT if ring else 0.0)
    extra = {}
    if "queixo" in spots:
        extra["Belly"] = spots["queixo"]
    if "palpebra" in spots:
        extra["Lids"] = spots["palpebra"]
    if "asa" in spots:
        extra["Wing"] = {name: [*axis, deg] for name, (axis, deg) in (("Open", spots["asa"]["aberta"]["AsaD"]), ("Floor", spots["asa"]["chao"]["AsaD"]))}
    if "aro" in spots:
        extra["Aro"] = {"On": spots["aro"][0], "Axis": spots["aro"][1], "Spin": bool(ring)}
    # a sola: o que encosta no chão, à frente e atrás da junta (patas da frente, patas de trás)
    soles = [[p[2] - at[label][2] for p in points[label] if p[1] < 0.16] for label in ("PataFE", "PataTE")]
    return dict(
        Soles=[v for dots in soles for v in (-min(dots), max(dots))],
        Flat=rabo_na_grama(hard["Rabo"], at, tip, flip) if flat is None else flat, Extra=extra,
        Long=size[2], Lie=lie, Fold=fold, Flip=flip, Tip=tip, Box=size, Middle=middle, Head=max(head[0], head[1]), Teeth=spots["boca"], Crown=(at["Cabeca"][0], crown[1], at["Cabeca"][2] - 0.1),
        Joints=at, Ears={side: ([1.0 if a == axis else 0.0 for a in "XYZ"] + [deg]) for side, (axis, deg) in ears.items()}, Loose=loose,
        Simple=simple(parts) if flat is not None else simple_look(model, spots),
    )


def simple(parts):
    """As peças simples: de cada rótulo, as cores maiores viram uma bola do tamanho da caixa delas."""
    many = {"Corpo": 3, "Cabeca": 4, "CabecaE": 3, "CabecaD": 3}
    out = []
    for label in sorted(parts):
        if label.startswith("Olho"):
            continue
        rows = []
        for color, dots in parts[label].items():
            size, middle = box(dots)
            rows.append((size[0] * size[1] * size[2], color, size, middle))
        rows.sort(reverse=True)
        for _, color, size, middle in rows[: many.get(label, 1)]:
            out.append((label, color.split("|")[0], [max(0.08, s) for s in size], middle))
    return out


def islands(bm):
    """Os pedaços soltos de uma peça: [[pontos], ...]."""
    seen, out = set(), []
    bm.verts.index_update()
    for start in bm.verts:
        if start.index in seen or not start.link_faces:
            continue
        seen.add(start.index)
        stack, dots = [start], []
        while stack:
            v = stack.pop()
            dots.append(tuple(v.co))
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        out.append(dots)
    return out


def simple_look(model, spots):
    """As peças simples de um raro: cada pedaço solto do desenho vira uma bola do tamanho da caixa dele, os maiores primeiro. Chifre, anel e auréola são
    curvas: o desenho diz as bolinhas delas (PONTOS["bolas"])."""
    many = {"Corpo": 12, "Cabeca": 16, "Boca": 2, "Rabo": 5, "AsaE": 6, "AsaD": 6}
    rows, balls = {}, spots.get("bolas", {})
    for group in model.groups.values():
        name = model.part_name(group).split("_")
        if name[0] == "Pivot" or name[0].startswith("Olho") or (name[0], name[1]) in balls:
            continue
        for dots in islands(group["bm"]):
            size, middle = box(dots)
            rows.setdefault(name[0], []).append((size[0] * size[1] * size[2], name[1], size, middle))
    out = []
    for label in sorted(set(rows) | {key[0] for key in balls}):
        found = sorted(rows.get(label, []), reverse=True)[: many.get(label, 2)]
        out += [(label, color, [max(0.08, s) for s in size], middle) for _, color, size, middle in found]
        out += [(label, color, [2 * r] * 3, at) for (on, color), dots in balls.items() if on == label for at, r in dots]
    return out


def number(v):
    text = "%.3f" % (v + 0.0)
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text in ("-0", "") else text


def row(values):
    return "{ " + ", ".join(number(v) for v in values) + " }"


def extra_line(name, v):
    if name == "Wing":
        return "Wing = { Open = %s, Floor = %s }," % (row(v["Open"]), row(v["Floor"]))
    if name == "Aro":
        return 'Aro = { On = "%s", Axis = %s, Spin = %s },' % (v["On"], row(v["Axis"]), "true" if v["Spin"] else "false")
    return "%s = %s," % (name, row(v) if isinstance(v, (tuple, list)) else number(v))


def write(rigs):
    lines = ['''--[[
	DogLook: as medidas dos cachorros da casa (os modelos Cao<Kind>): os cinco níveis (art/blender/Caes.py) e, do 6 ao 10, os cinco visuais raros, que a
	pessoa troca por biscoito de ouro (art/blender/Feras.py; a força continua a do nível). ESCRITO PELO art/blender/caes_juntas.py: não mexa à mão.
	Puro: só números, no quadro do modelo (a origem no chão, no meio das patas; o focinho para -Z; a esquerda dele em -X; studs e graus).
	  Rigs[nível]: Joints = onde cada rótulo gira · Ears = { eixo x, y, z, graus } para levantar · Loose = a peça solta (de quem ela é e o quanto o vento da
	  corrida a leva, em X, Y e Z) · Lie, Fold = o quanto o corpo desce para deitar e as patas da frente e de trás viram · Flip, Tip = o quanto sobe e se
	  inclina de barriga para cima · Teeth = onde os dentes seguram · Crown = o alto da cabeça · Long = o comprimento · Box / Middle = a caixa dele ·
	  Flat = o rabo que deita na grama de barriga para cima · Tint = a cor do clarão dele · Soles = a sola das patas, à frente e atrás da junta (as da
	  frente, as de trás)
	  Só em alguns: Belly = a cabeça dele de barriga para cima, quando não é a de todos · Lids = { para cima, para o nariz }, a pálpebra que não abre como
	  as outras · Wing = as asas, desenhadas dobradas: o eixo (x, y, z) e os graus da DIREITA aberta (Open) e no chão, de barriga para cima (Floor); a
	  esquerda é o espelho · Aro = a auréola ou o anel: de quem é, o eixo, e se gira sempre (Spin: o do Galáxia, que por isso flutua em vez de deitar no
	  chão)
	  DogLook.Looks = os raros, na ordem do catálogo
	  DogLook.Get(nome) -> peças simples (como as do MalaLook), para quando o modelo não está no jogo
]]
local DogLook = {}

DogLook.Jaw = 32 -- a boca toda aberta
DogLook.Lids = 64 -- os olhos abertos
DogLook.Belly = %d -- a cabeça de quem está de barriga para cima
DogLook.Looks = { 6, 7, 8, 9, 10 }
''' % BELLY, "DogLook.Rigs = {"]
    for kind, r in zip(KINDS + LOOKS, rigs):
        lines.append("\t{")
        lines.append('\t\tKind = "%s", Long = %s, Lie = %s, Fold = %s, Flip = %s, Tip = %s, Head = %s, Box = %s, Middle = %s,' % (kind, number(r["Long"]), number(r["Lie"]), row(r["Fold"]), number(r["Flip"]), number(r["Tip"]), number(r["Head"]), row(r["Box"]), row(r["Middle"])))
        on, axis, deg = r["Loose"]
        lines.append('\t\tTeeth = %s, Crown = %s, Loose = { On = "%s", %s },' % (row(r["Teeth"]), row(r["Crown"]), on, ", ".join("%s = %s" % (a, number(deg if a == axis else 0)) for a in "XYZ")))
        lines.append("\t\tFlat = %s, Tint = 0x%06X, Soles = %s," % (number(r["Flat"]), TINT.get(kind, 0xFFC634), row(r["Soles"])))
        if r["Extra"]:
            lines.append("\t\t" + " ".join(extra_line(name, v) for name, v in r["Extra"].items()))
        lines.append("\t\tEars = { %s }," % ", ".join("%s = %s" % (side, row(v)) for side, v in sorted(r["Ears"].items())))
        lines.append("\t\tJoints = {")
        names = sorted(r["Joints"])
        for i in range(0, len(names), 4):
            lines.append("\t\t\t" + " ".join("%s = %s," % (n, row(r["Joints"][n])) for n in names[i:i + 4]))
        lines.append("\t\t},")
        lines.append("\t\tSimple = {")
        for label, color, size, middle in r["Simple"]:
            lines.append('\t\t\t{ "%s", 0x%s, %s, %s },' % (label, color, row(middle), row(size)))
        lines.append("\t\t},")
        lines.append("\t},")
    lines.append('''}

function DogLook.Get(name: string): { any }?
	for _, rig in DogLook.Rigs do
		if "Cao" .. rig.Kind == name then
			local out = {}
			for _, p in rig.Simple do
				table.insert(out, { Label = p[1], Shape = "Ball", Color = p[2], At = p[3], Size = p[4], Turn = { 0, 0, 0 } })
			end
			return out
		end
	end
	return nil
end

return DogLook
''')
    return "\n".join(lines)


def text():
    import Caes
    import Feras
    models = {m.name: m for m in Caes.build() + Feras.build()}
    return write([rig_of(models["Cao" + k], Caes.JUNTAS["Cao" + k], Caes.ORELHA["Cao" + k], Caes.PONTOS["Cao" + k], FLAT.get(k)) for k in KINDS + LOOKS])


if __name__ == "__main__":
    novo = text()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(novo)
    print(os.path.normpath(OUT))
