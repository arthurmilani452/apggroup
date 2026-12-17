"""
Leiaute do interior das 5 lojas (fase 3, Task 9): a fonte única para o gerador (shops.py: a versão em blocos e as
Hitboxes) e para o Blender (avenida/art/blender/Interiores.py: os modelos Interior<ShopId>).

Medidas em studs da loja 1,5 vez maior da Task 6 (66 x 54, paredes de 14; ruling R-A11), onde o modelo do Blender foi
desenhado. A loja da Task 16c é shops.S2 vezes maior: até a Task 18 redesenhar o interior nela, o gerador põe cada item
vezes S2 (scaled) e a âncora tem Model3DScale = S2 (o Swaps aumenta o modelo em volta da origem da âncora, então o modelo
e as Hitboxes continuam juntos). Em coordenadas da loja:
  u      centro em X, a partir do centro da loja (xc): x do mundo = xc + u, dos dois lados da avenida;
  d      centro na profundidade, a partir da frente da loja (a calçada) para o fundo: z do mundo = s·(EDGE + d);
  y      o fundo do item, acima do FLOOR_TOP (o topo do piso da loja);
  size   (su, sy, sd): largura em X, altura e profundidade;
  solid  colide (o gerador põe uma Hitbox do tamanho da caixa) ou é só visual (vitrines, tapete, cardápio...).

Onde fica cada coisa (os testes em avenida/tests/test_interiors.py conferem):
  - paredes por dentro em |u| = 31,5 e d = 1,5 a 52,5; teto a 14 do piso;
  - o balcão (Counter) em u = ±10,5, d = 18,75 a 23,25, com o caixa (Register) em cima; o Balcao* de cada loja é o
    enfeite que embrulha o balcão de blocos (0,4 maior em volta, topo em 4,72, logo abaixo do caixa): não colide (quem
    colide é o Counter) e não tem bloco (o Counter é a versão em blocos dele);
  - nada que colide a menos de 1,5 do balcão, a menos de 2 de um posto de segurança, num corredor de 6 da porta até o
    balcão, na frente da porta dos fundos (u = 18) nem em cima de um laser da Joalheria (d = 21 / 28,5 / 36 / 43,5);
  - os itens Vitrine* ficam logo atrás das vitrines da frente (Window0 e Window1, u = ±19,5, de 11,25 a 27,75): o
    gerador abre o vão da parede atrás de cada vitrine, e quem passa na calçada vê o que tem para roubar.
O Blender desenha cada item dentro da caixa dele, no frame da âncora (origem em (xc, FLOOR_TOP, s·EDGE), giro 0 quando
s = +1 e 180 quando s = −1): x = s·u, z = d. A frente de um item olha a calçada (−z), a não ser os que ficam encostados
numa parede do lado, que olham o meio da loja.
"""

# o vidro dos modelos (peças Vidro_<RRGGBB>_Glass): a âncora pede essa transparência ao Swaps (Alpha_Vidro), senão o
# vidro do Roblox fica opaco e esconde as joias, as bebidas e as telas
GLASS_ALPHA = {"Vidro": 0.55}

# o enfeite do balcão (embrulha o Counter de blocos: u = ±10,5, d = 18,75 a 23,25, topo em 4,667): 0,4 maior de cada
# lado (o enfeite da frente cabe aí) e o tampo até 4,72, logo abaixo do caixa (4,744)
COUNTER_DRESS = dict(u=0.0, d=21.0, size=(21.8, 4.72, 5.3))
# a vitrine atrás de cada janela da frente: 14 de largura (dentro do vão de 12 a 27), base até 3,8 (o peitoril) e o
# que se vê de fora até 8,4 (o vão vai até 9,4)
WINDOW_D, WINDOW_SIZE = 3.1, (14.0, 8.4, 3.0)
WINDOW_U = 19.5


def item(name, u, d, size, y=0.0, solid=True):
    return {"name": name, "u": float(u), "d": float(d), "y": float(y), "size": tuple(float(v) for v in size), "solid": solid}


def _dress(name):
    return item(name, COUNTER_DRESS["u"], COUNTER_DRESS["d"], COUNTER_DRESS["size"], solid=False)


def _windows(left, right):
    return [item(left, -WINDOW_U, WINDOW_D, WINDOW_SIZE, solid=False), item(right, WINDOW_U, WINDOW_D, WINDOW_SIZE, solid=False)]


def _table(u, d):
    """Mesa redonda com 2 banquinhos, um de cada lado (em u)."""
    return [item("Mesa", u, d, (4.4, 3.9, 4.4)), item("Banquinho", u - 4.2, d, (2.2, 2.4, 2.2)),
            item("Banquinho", u + 4.2, d, (2.2, 2.4, 2.2)), item("Luminaria", u, d, (2.4, 3.4, 2.4), y=10.6, solid=False)]


LAYOUT = {
    "Pastelaria": [
        _dress("Balcao"),
        *_windows("VitrinePasteis", "VitrineSalgados"),
        item("Fritadeira", -16, 31, (10, 5.2, 5)),
        item("Bancada", 16, 31, (10, 4.6, 5)),
        item("Cardapio", 0, 52.2, (24, 5.5, 0.5), y=7, solid=False),
        item("GeladeiraRefri", -27.5, 46, (6, 9.5, 4.6)),
        item("SacosFarinha", -27, 36, (6, 3, 4)),
        *_table(-22, 11), *_table(-10, 11), *_table(22, 11),
    ],
    "Quiosque": [
        _dress("BalcaoPalha"),
        *_windows("VitrineCocos", "VitrinePranchas"),
        item("CadeiraSalvaVidas", -12, 15, (4.5, 11.6, 4.4)),  # onde ficava a de blocos (u -12, d 12,75 a 17,25)
        item("Cocos", 20, 12, (7, 4.8, 5)),
        *[item("Prancha", -30.3, d, (1.6, 10, 3.2)) for d in (27, 31, 35)],
        item("Boia", -12, 52.1, (4, 4, 0.7), y=6, solid=False),
        item("Isopor", 24, 30, (5, 3.2, 3.6)),
        item("PrateleiraChinelos", 30.6, 24, (1.6, 8, 8)),
        item("Espreguicadeira", 22, 42, (4.4, 3.6, 8.5)),
    ],
    "Posto": [
        _dress("BalcaoCaixa"),
        *_windows("VitrineBebidas", "VitrineSalgadinhos"),
        item("Geladeira", -24, 49.5, (8.5, 10.5, 5)),
        item("Geladeira", -15, 49.5, (8.5, 10.5, 5)),
        item("PrateleiraSalgadinho", -25, 12, (3.6, 6.5, 9)),
        item("PrateleiraSalgadinho", 25, 12, (3.6, 6.5, 9)),
        item("FreezerSorvete", -20, 32, (8, 3.6, 4)),
        item("PilhaPneus", 27, 30, (4.4, 5.6, 4.4)),
        item("Barril", 27.5, 37, (3, 4.2, 3)),
        item("Barril", 23.8, 37, (3, 4.2, 3)),
    ],
    "Eletronicos": [
        _dress("BalcaoVidro"),
        *_windows("VitrineTVs", "VitrineGames"),
        *[item("PrateleiraTV", u, 35, (13, 10, 3)) for u in (-22, 0, 22)],
        item("ExpositorCelulares", -10, 10, (8, 4.6, 4)),
        item("ExpositorVideogame", 10, 10, (8, 5, 4)),
        item("CadeiraGamer", 10, 15, (3.2, 4.6, 3.2)),
        item("CaixaSom", -29.5, 24, (3, 7, 3)),
        item("CaixaSom", 29.5, 24, (3, 7, 3)),
        item("NeonParede", -31.2, 30, (0.5, 0.8, 34), y=10, solid=False),
        item("NeonParede", 31.2, 30, (0.5, 0.8, 34), y=10, solid=False),
    ],
    "Joalheria": [
        _dress("BalcaoMarmore"),
        *_windows("VitrineColares", "VitrineAneis"),
        item("Coluna", -28.5, 18, (3.4, 14, 3.4)),
        item("Coluna", 28.5, 18, (3.4, 14, 3.4)),
        item("TapeteVermelho", 0, 9.95, (8, 0.08, 16.5), solid=False),
        item("VitrineJoias", -27.5, 32, (5, 4.6, 12)),
        item("VitrineJoias", 27.5, 32, (5, 4.6, 12)),
        item("CofreGrande", -16, 49, (10, 11.5, 6)),
        item("PedestalDiamante", 6, 48, (5, 6, 5)),
        item("Lustre", 0, 32, (8, 3.8, 8), y=10, solid=False),
        item("Pufe", -11, 11, (4, 2, 4)),
        item("Pufe", 11, 11, (4, 2, 4)),
    ],
}


def scaled(it, k):
    """O item k vezes maior em volta da origem da âncora: centro (u, d), fundo y e tamanho vezes k (a mesma conta que o
    Swaps faz com o modelo de Model3DScale = k)."""
    return item(it["name"], it["u"] * k, it["d"] * k, tuple(v * k for v in it["size"]), y=it["y"] * k, solid=it["solid"])


def box(it):
    """(u0, u1, y0, y1, d0, d1) da caixa do item, em coordenadas da loja."""
    su, sy, sd = it["size"]
    return it["u"] - su / 2, it["u"] + su / 2, it["y"], it["y"] + sy, it["d"] - sd / 2, it["d"] + sd / 2


def wraps_counter(it):
    """O item embrulha o balcão de blocos (o enfeite Balcao*): a versão em blocos dele é o próprio Counter."""
    c = COUNTER_DRESS
    return (it["name"].startswith("Balcao") and (it["u"], it["d"]) == (c["u"], c["d"])
            and it["size"] == tuple(float(v) for v in c["size"]))
