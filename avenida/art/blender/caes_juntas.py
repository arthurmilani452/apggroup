#!/usr/bin/env python3
"""Escreve o src/ReplicatedStorage/Shared/DogLook.luau com as medidas dos cinco cachorros da casa (Caes.py): onde cada peça gira, para onde a orelha levanta,
o quanto o corpo desce para deitar, o quanto sobe de barriga para cima, onde os dentes seguram, e as peças simples para quando o modelo não está no jogo.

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
BELLY = 52  # de barriga para cima, o queixo vai para o peito e o alto da cabeça para a frente (graus)
HEADS = ("Cabeca", "CabecaE", "CabecaD")
CHILD = {"Boca": "Cabeca", "OlhoE": "Cabeca", "OlhoD": "Cabeca", "OrelhaE": "Cabeca", "OrelhaD": "Cabeca", "BocaE": "CabecaE", "OlhosE": "CabecaE", "BocaD": "CabecaD", "OlhosD": "CabecaD"}


def shape(model):
    """{ rótulo: { cor: [pontos] } } do desenho."""
    out = {}
    for group in model.groups.values():
        name = model.part_name(group).split("_")
        if name[0] == "Pivot":
            continue
        dots = [tuple(v.co) for v in group["bm"].verts if v.link_faces]
        if dots:
            out.setdefault(name[0], {}).setdefault(name[1] + ("|" + name[2] if len(name) > 2 else ""), []).extend(dots)
    return out


def turn_x(p, at, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    y, z = p[1] - at[1], p[2] - at[2]
    return p[0], at[1] + y * c - z * s, at[2] + y * s + z * c


def box(dots):
    lo, hi = [min(p[i] for p in dots) for i in range(3)], [max(p[i] for p in dots) for i in range(3)]
    return [hi[i] - lo[i] for i in range(3)], [(hi[i] + lo[i]) / 2 for i in range(3)]


def rig_of(model, joints, ears, spots):
    parts = shape(model)
    points = {label: [p for dots in colors.values() for p in dots] for label, colors in parts.items()}
    at = {label: spot for label, (spot, _) in joints.items()}
    every = [p for dots in points.values() for p in dots]
    # deitado: a barriga no chão (um dedo afundada na grama), e cada par de patas vira para a frente até encostar nele também
    lie = min(p[1] for p in points["Corpo"]) + 0.06

    def paws(labels, deg):
        return min(turn_x(p, at[label], deg)[1] for label in labels for p in points[label]) - lie
    fold = [min(range(56, 105), key=lambda deg: abs(paws(labels, deg) + 0.03)) for labels in (("PataFE", "PataFD"), ("PataTE", "PataTD"))]
    # de barriga para cima: o corpo virado em volta do meio dele e a cabeça deitada para a frente; inclina até o traseiro e a cabeça encostarem juntos no
    # chão, e sobe até nada passar dele
    mid = at["Corpo"]
    back, crown = [], []
    for label, dots in points.items():
        head = label if label in HEADS else CHILD.get(label)
        if head or label == "Corpo":
            for p in dots:
                q = turn_x(p, at[head], -BELLY) if head else p
                (crown if head else back).append((2 * mid[0] - q[0], 2 * mid[1] - q[1], q[2]))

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
    crown = max(points["Cabeca"], key=lambda p: p[1])
    return dict(
        Long=size[2], Lie=lie, Fold=fold, Flip=-low - 0.05, Tip=tip, Box=size, Middle=middle, Head=max(head[0], head[1]), Teeth=spots["boca"], Crown=(at["Cabeca"][0], crown[1], at["Cabeca"][2] - 0.1),
        Joints=at, Ears={side: ([1.0 if a == axis else 0.0 for a in "XYZ"] + [deg]) for side, (axis, deg) in ears.items()}, Loose=loose, Simple=simple(parts),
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


def number(v):
    text = "%.3f" % (v + 0.0)
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text in ("-0", "") else text


def row(values):
    return "{ " + ", ".join(number(v) for v in values) + " }"


def write(rigs):
    lines = ['''--[[
	DogLook: as medidas dos cinco cachorros da casa (os modelos Cao<Kind> do art/blender/Caes.py). ESCRITO PELO art/blender/caes_juntas.py: não mexa à mão.
	Puro: só números, no quadro do modelo (a origem no chão, no meio das patas; o focinho para -Z; a esquerda dele em -X; studs e graus).
	  Rigs[nível]: Joints = onde cada rótulo gira · Ears = { eixo x, y, z, graus } para levantar · Loose = a peça solta (de quem ela é e o quanto o vento da
	  corrida a leva, em X, Y e Z) · Lie, Fold = o quanto o corpo desce para deitar e as patas da frente e de trás viram · Flip, Tip = o quanto sobe e se inclina de barriga para cima · Teeth = onde os dentes seguram ·
	  Crown = o alto da cabeça · Long = o comprimento · Box / Middle = a caixa dele
	  DogLook.Get(nome) -> peças simples (como as do MalaLook), para quando o modelo não está no jogo
]]
local DogLook = {}

DogLook.Jaw = 32 -- a boca toda aberta
DogLook.Lids = 64 -- os olhos abertos
DogLook.Belly = %d -- a cabeça de quem está de barriga para cima
''' % BELLY, "DogLook.Rigs = {"]
    for kind, r in zip(KINDS, rigs):
        lines.append("\t{")
        lines.append('\t\tKind = "%s", Long = %s, Lie = %s, Fold = %s, Flip = %s, Tip = %s, Head = %s, Box = %s, Middle = %s,' % (kind, number(r["Long"]), number(r["Lie"]), row(r["Fold"]), number(r["Flip"]), number(r["Tip"]), number(r["Head"]), row(r["Box"]), row(r["Middle"])))
        on, axis, deg = r["Loose"]
        lines.append('\t\tTeeth = %s, Crown = %s, Loose = { On = "%s", %s },' % (row(r["Teeth"]), row(r["Crown"]), on, ", ".join("%s = %s" % (a, number(deg if a == axis else 0)) for a in "XYZ")))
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
    models = {m.name: m for m in Caes.build()}
    return write([rig_of(models["Cao" + k], Caes.JUNTAS["Cao" + k], Caes.ORELHA["Cao" + k], Caes.PONTOS["Cao" + k]) for k in KINDS])


if __name__ == "__main__":
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text())
    print(os.path.normpath(OUT))
