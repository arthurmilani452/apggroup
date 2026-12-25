#!/usr/bin/env python3
"""
A rua nova posada para a foto (art/blender/RuaNova.py): um trecho da avenida com calçada, meio-fio, quina, rampa, faixa, boca de lobo, bueiro, remendo,
lombada e uma travessa, no asfalto e nas cores de cada zona. Nada aqui vai para o jogo: é só para olhar as peças juntas, com as medidas de encaixe do
cabeçalho do RuaNova.py e as cores (PALETTE) que o mapa deve pintar.

    python3 avenida/tools/preview/rua.py <mapa.json do export.py> <pasta>        um rua_<zona>.json por zona
    node avenida/tools/preview/render.mjs <pasta>/rua_bairro.json <fotos> "cam:-16,5.2,31:14,0,14:1:60"

O mapa.json só empresta a luz (lighting e zones). A avenida corre no X e a travessa sai para o +Z em x = 20.
"""
import json
import os
import sys

WHITE = 0xFFFFFF
ROAD, WALK, CURB, EDGE, BACK, SIDE = 0.12, 0.30, 24.45, 23.0, 34.95, 20.0
# por zona: o número da luz, a calçada (imagem, tinta, ladrilho), o quadriculado do chão, a cor do meio do asfalto, o que a âncora pinta no meio-fio e o
# sol da esquina (Calcada, Raio)
PALETTE = {
    "bairro": (1, ("calcada_caquinho", WHITE, (8, 8)), "bairro", "70727C",
               {"Pedra": "FAF8F2", "Sarjeta": "AEB0BA", "Racha": "8E90A0", "Agua": "71828F", "Brilho": "E6F1F8"}, ("ECE0CA", "C4523A")),
    "praia": (2, ("calcadao_ondas", WHITE, (10, 5.05)), "praia", "938F8A",
              {"Pedra": "FAF2DE", "Sarjeta": "D6C8AC", "Racha": "B4A688", "Agua": "F0D6A0", "Brilho": "FCEBC2"}, ("F2EEE4", "4A4A52")),
    "deserto": (3, ("ladrilho_calcada", 0xE4B683, (5, 5)), "deserto", "846E60",
                {"Pedra": "E6B884", "Sarjeta": "B8906C", "Racha": "7E5638", "Agua": "ECBE82", "Brilho": "F8DAA8"}, ("EAC294", "B4744A")),
    "neon": (4, ("ladrilho_calcada", 0xD0C8E8, (5, 5)), "neon", "6E6B93",
             {"Pedra": "A79CD0", "Sarjeta": "7A74A8", "Friso": "46E0FF", "Agua": "3E3A66", "Brilho": "9CEBFF"}, ("C6BEDE", "8E6CD4")),
    "nobre": (5, ("calcada_nobre", WHITE, (5, 5.05)), "nobre", "7C7C87",
              {"Pedra": "E4DCD6", "Sarjeta": "B4ACAC", "Filete": "FFC440", "Agua": "76767F", "Brilho": "F4F1EC"}, ("EAE4DC", "B8863C")),
    "financeiro": (6, ("ladrilho_calcada", 0xC4BCB0, (5, 5)), "financeiro", "6D7284",
                   {"Pedra": "757C94", "Sarjeta": "A0A6BA", "Racha": "444A5E", "Agua": "5A6278", "Brilho": "DCE6F4"}, ("CCC4B8", "6E6A70")),
}
WEAR = {"bairro", "deserto"}  # onde a faixa de pedestre é a gasta
TAR = {"Remendo": 0.79, "Rolo": 0.89, "Piche": 0.5, "Trinca": 0.57}  # o remendo e a trinca: a cor do meio do asfalto da zona, vezes isto
PROPS = {  # o poste, a planta e as casas do cenário
    "bairro": ("PosteBairro", "ArvoreRedonda", ["CasinhaBairro1", "CasinhaBairro2", "CasinhaBairro3"]),
    "praia": ("PostePraia", "Coqueiro", ["QuiosquePraia", "CasinhaBairro2", "QuiosquePraia"]),
    "deserto": ("PosteDeserto", "Cacto", ["CasaVila1", "CasaVila2", "CasaVila1"]),
    "neon": ("PosteRua", None, ["PredioNeon1", "PredioNeon2", "PredioNeon1"]),
    "nobre": ("PosteNobre", "TopiariaBola", ["Mansao", "Mansao", "Mansao"]),
    "financeiro": ("PosteRua", None, ["PredioFinanceiro1", "PredioFinanceiro2", "PredioFinanceiro1"]),
}
H = lambda text: int(text, 16)  # noqa: E731


def darker(text, k):
    return "".join(f"{round(int(text[i:i + 2], 16) * k):02X}" for i in (0, 2, 4))


def box(x, y, z, sx, sy, sz, color, material="SmoothPlastic", clear=0):
    return [1, x, y, z, 1, 0, 0, 0, 1, 0, 0, 0, 1, sx, sy, sz, color, material, clear, 1]


def scene(zone, world):
    number, walk, key, mean, paint, sun = PALETTE[zone]
    parts, textures, swaps = [], [], []
    extra = {"neon": "Neon", "nobre": "Nobre"}.get(zone, "")

    def slab(x0, x1, z0, z1, top, color, image, tint, tile, along="x"):
        """Um retângulo de chão com a imagem repetindo: along diz para que lado corre o U."""
        parts.append(box((x0 + x1) / 2, top - 0.3, (z0 + z1) / 2, x1 - x0, 0.6, z1 - z0, color))
        u, v, w, h = ([1, 0, 0], [0, 0, -1], x1 - x0, z1 - z0) if along == "x" else ([0, 0, 1], [1, 0, 0], z1 - z0, x1 - x0)
        textures.append({"image": image, "c": [(x0 + x1) / 2, top, (z0 + z1) / 2], "u": u, "v": v, "w": w, "h": h, "tile": list(tile), "color": tint})

    def put(name, x, y, z, yaw=0, scale=1, colors=None, alphas=None):
        swaps.append({"name": name, "model": f"Cena/{len(swaps)}", "pos": [x, y, z], "yaw": yaw, "scale": scale, "colors": colors or {}, "alphas": alphas or {}})

    # o asfalto e a calçada: só retângulos (o resto da esquina vem na peça da quina)
    road, tile = f"asfalto_{zone}", (16, 16)
    slab(-150, 150, -EDGE, EDGE, ROAD, H(mean), road, WHITE, tile)
    slab(SIDE - 7, SIDE + 7, EDGE, 90, ROAD, H(mean), road, WHITE, tile, "z")
    for x0, x1, z0, z1 in ((-150, 150, -BACK, -24.9), (-150, SIDE - 14.45, 24.9, BACK), (SIDE + 14.45, 150, 24.9, BACK), (SIDE - 14.45, SIDE - 8.9, 30.45, BACK),
                           (SIDE + 8.9, SIDE + 14.45, 30.45, BACK), (SIDE - 12.9, SIDE - 8.9, BACK, 90), (SIDE + 8.9, SIDE + 12.9, BACK, 90)):
        slab(x0, x1, z0, z1, WALK, H(sun[0]), walk[0], walk[1], walk[2])
    checker = [{"key": key, "x": [-150, 150], "z": [-90, -BACK], "top": 0, "depth": 0.12, "tile": [16, 16]},
               {"key": key, "x": [-150, SIDE - 12.9], "z": [BACK, 90], "top": 0, "depth": 0.12, "tile": [16, 16]},
               {"key": key, "x": [SIDE + 12.9, 150], "z": [BACK, 90], "top": 0, "depth": 0.12, "tile": [16, 16]}]

    # o meio-fio: a frente (-Z do modelo) para a pista
    curb = dict(paint)
    corner = dict(paint, Asfalto=mean, Calcada=sun[0], Raio=sun[1])

    def run(start, step, z, yaw, pieces, along="x"):
        """Uma carreira de peças a partir de `start`, no sentido de `step` (+1 ou -1)."""
        at = start
        for name, size in pieces:
            c = at + step * size / 2
            put(name, *((c, 0, z) if along == "x" else (z, 0, c)), yaw, 1, curb)
            at += step * size
    long, short = (f"RuaMeioFio{extra}", 20), (f"RuaMeioFioCurto{extra}", 5)
    run(SIDE - 14.45, -1, CURB, 0, [short, ("RuaBocaLobo", 5), ("RuaRampa", 6)] + [long] * 7)
    run(SIDE + 14.45, 1, CURB, 0, [long] * 6)
    run(-10.45, -1, -CURB, 180, [long] * 7)
    run(-10.45, 1, -CURB, 180, [("RuaRampa", 6), short] + [long] * 8)
    run(30.45, 1, SIDE - 8.45, -90, [long] * 3, "z")
    run(30.45, 1, SIDE + 8.45, 90, [long] * 3, "z")
    put(f"RuaMeioFioQuina{extra}", SIDE - 14.45, 0, 30.45, 0, 1, corner)
    put(f"RuaMeioFioQuina{extra}", SIDE + 14.45, 0, 30.45, 90, 1, corner)

    # a tinta e o que mora no asfalto
    tar = {label: darker(mean, k) for label, k in TAR.items()}
    worn = "Gasta" if zone in WEAR else ""
    for name, x, z, yaw in (("RuaFaixa", -7.45, 0, 0), ("RuaFaixaRua", SIDE, 37.5, 90)):
        put(name + worn, x, ROAD, z, yaw, 1, {"Gasto": darker(mean, 0.87)} if worn else None)
    for x, z, yaw in ((-17.6, CURB, 0), (-64, CURB, 0), (52, CURB, 0), (14, -CURB, 180), (-50, -CURB, 180), (SIDE + 8.45, 56, 90)):
        put("RuaAgua", x, 0, z, yaw, 1, curb)  # a água, só em alguns trechos
    put("RuaLombada", -72, ROAD, 0)
    put("RuaBueiro", -24, ROAD, 9, 20)
    put("RuaBueiro", 44, ROAD, -10, -35)
    put("RuaRemendo1", -31, ROAD, 15, 4, 1, tar)
    put("RuaRemendo2", 6, ROAD, 14, -20, 1, tar)
    put("RuaRemendo3", 27, ROAD, -6, 8, 1, tar)
    put("RuaTrinca1", -20, ROAD, 17.5, 12, 1, tar)
    put("RuaTrinca2", 3, ROAD, 6, 0, 1, tar)
    put("RuaTrinca3", -36, ROAD, 20.4, 5, 1, tar)
    put("RuaSeta", -22, ROAD, -12, -90)
    put("RuaDevagar", -40, ROAD, 12, 90, 1, None, {"NomeEn": 1})
    put("RuaDevagar", -58, ROAD, -12, -90, 1, None, {"NomePt": 1})
    for x in range(-140, 141, 10):
        if abs(x + 7.45) > 7 and abs(x + 72) > 3:
            put("RuaTachao", x, ROAD, 0)
            for z in (-0.6, 0.6):
                parts.append(box(x + 5 if x != -80 else x + 3, ROAD + 0.02, z, 8.6 if abs(x + 5 + 7.45) > 8 and abs(x + 5 + 72) > 4 else 0.01, 0.06, 0.34, 0xFFCB2E))

    # o cenário de sempre em volta, para dar a escala
    lamp, tree, houses = PROPS[zone]
    for x in (-60, -20, 45, 85):
        put(lamp, x, WALK, 27.2 if x != 45 else 27.2, 0)
        put(lamp, x + 8, WALK, -27.2, 180)
    for x in (-44, 60):
        put("Banco", x, WALK, 31.5, 0)
    put("Hidrante", -14.5, WALK, 27.0, 0)
    put("PlacaRua", SIDE - 12.5, WALK, 28.6, 0)
    put("CarroHatch", 62, ROAD, -17, -90, 1.45, {"Body": "FF8C42"})
    put("CarroHatch", SIDE + 3.4, ROAD, 60, 180, 1.45, {"Body": "78C85A"})
    if tree:
        for x, z in ((-32, 40), (4, 44), (42, 42), (78, 41), (-70, -41), (-4, -42), (48, -41)):
            put(tree, x, 0, z, (x * 37) % 360, 1.25 if tree != "Cacto" else 1.0)
    for i, x in enumerate((-54, -22, 62, 96)):
        if zone != "financeiro" or x > 90:  # ali o prédio alto faria sombra na rua toda
            put(houses[i % 3], x, 0, 58, 180)
    for i, x in enumerate((-60, -28, 4, 36, 68)):
        put(houses[(i + 1) % 3], x, 0, -58, 0)
    return {"parts": parts, "lights": [], "texts": [], "lighting": world["lighting"], "zones": world["zones"], "checker": checker, "textures": textures, "swaps": swaps}


def main(argv):
    world = json.load(open(argv[0], encoding="utf-8"))
    os.makedirs(argv[1], exist_ok=True)
    for zone in argv[2:] or PALETTE:
        path = os.path.join(argv[1], f"rua_{zone}.json")
        json.dump(scene(zone, world), open(path, "w", encoding="utf-8"), ensure_ascii=False)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1:])
