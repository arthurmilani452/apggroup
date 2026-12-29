"""O tamanho e o centro dos modelos das armas de cada minério, da ficha dos modelos (out/models.json) para o Shared/ArmShapes.luau: é com eles que o
WeaponBuilder põe o modelo na mão, do tamanho e no lugar em que foi desenhado (o Roblox entrega o modelo sem a origem do desenho).

    python3 avenida/art/blender/arm_shapes.py            depois de assar as armas (build_all.py)
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "src", "ReplicatedStorage", "Shared", "ArmShapes.luau")


def rows():
    with open(os.path.join(HERE, "out", "models.json"), encoding="utf-8") as f:
        for row in sorted(json.load(f), key=lambda r: r["name"]):
            if re.match(r"^Arma[A-Z][A-Za-z]+[1-8]$", row["name"]):
                yield row["name"], [row["longest"]] + row["center"]


def main():
    with open(OUT, encoding="utf-8") as f:
        head = f.read().split("return {")[0]
    body = "".join("\t%s = { %s },\n" % (name, ", ".join("%g" % round(v, 3) for v in row)) for name, row in rows())
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "return {\n" + body + "} :: { [string]: { number } }\n")
    print("ArmShapes.luau: %d modelos" % body.count("\n"))


if __name__ == "__main__":
    main()
