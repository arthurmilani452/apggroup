"""
Leiaute do interior das 5 lojas (fase 3, Tasks 9 e 18): a fonte única para o gerador (shops.py: a versão em blocos, as
Hitboxes e os lugares dos itens) e para o Blender (avenida/art/blender/Interiores.py: os modelos Dentro<ShopId>). O balcão,
o piso, as paredes e o teto são outras âncoras no mesmo lugar (ROOM, no fim deste arquivo): Balcao, Piso, Salao e Vivo<ShopId>.

Task 18: medidas em studs da loja de verdade, a da Task 16c (88 x 72 e paredes de 18; o Quiosque, 88 x 54), com os três
ambientes (shops.py: o salão até d = 34, ou 25,5 no Quiosque; as vitrines até a divisória, PARTITION_D; a sala dos fundos
até a parede do fundo). A âncora do interior não tem escala. Em coordenadas da loja:
  u      centro em X, a partir do centro da loja (xc): x do mundo = xc + u, dos dois lados da avenida;
  d      centro na profundidade, a partir da frente da loja (a calçada) para o fundo: z do mundo = s·(EDGE + d);
  y      o fundo do item, acima do FLOOR_TOP (o topo do piso da loja);
  size   (su, sy, sd): largura em X, altura e profundidade;
  solid  colide (o gerador põe uma Hitbox do tamanho da caixa) ou é só visual (vitrines, quadros, luminárias...);
  face   para onde o item olha: "front" a calçada (−d), "back" o fundo (+d), "center" o meio da loja (os encostados numa
         parede do lado).

Onde fica cada coisa (os testes em avenida/tests/test_interiors.py conferem):
  - dentro das paredes (|u| até 42, ou 42,5 no Quiosque; d da parede da frente à do fundo) e do chão ao forro (17,95);
  - o balcão (Counter) e o caixa (Register) do gerador, como na Task 16c: ficam fora do leiaute (counter() dá as medidas);
  - nada que colide a menos de 1,5 do balcão, a menos de 2 de um posto de segurança, num corredor de 6 da porta até o
    balcão, na frente da porta dos fundos, em cima de um laser da Joalheria, nem no vão da divisória; e nada (nem enfeite)
    onde as folhas da porta da frente abrem (Task 19), nem nas câmeras dos Eletrônicos;
  - os itens Vitrine* ficam logo atrás das vitrines da frente (Window0 e Window1): o gerador abre o vão da parede atrás de
    cada vitrine, e quem passa na calçada vê o que tem para roubar;
  - o que é alto (passa de 12 de altura) fica longe das luminárias do forro da fachada (Task 17: o Fachadas.py tira a
    luminária que cairia em cima dele), menos onde a fachada enviada já não tem luminária: a fileira das vitrines dos
    Eletrônicos (os telões), o lustre e o cofre da Joalheria e a geladeira dos fundos do Posto.
O Blender desenha cada item dentro da caixa dele, no frame da âncora (origem em (xc, FLOOR_TOP, s·EDGE), giro 0 quando
s = +1 e 180 quando s = −1): x = s·u, z = d.

Itens das vitrines (spec A.10; a parte D faz o roubo): LOOT, 5 lugares por loja (6 na Joalheria), um para cada item da
lista fechada pelo dono (ITEMS), cada um em cima de um pedestal da raridade dele (Pedestal<Raridade>, com o vidro e o anel
de luz na cor da raridade); o Lendário na sala dos fundos. O gerador põe uma peça fantasma LootSpot em cada lugar, o item
em cima (Task 18b: a âncora LootItem do modelo "Item" + nome, avenida/art/blender/Itens.py) e escreve o módulo
Shared/LootSpots.luau (loot_luau), que a parte D lê.
"""

# o vidro dos modelos (peças Vidro_<RRGGBB>_Glass): a âncora pede essa transparência ao Swaps (Alpha_Vidro), senão o
# vidro do Roblox fica opaco e esconde as joias, as bebidas, as telas e os itens das vitrines
GLASS_ALPHA = {"Vidro": 0.55}

# O que fica dentro de uma loja só é desenhado com a câmera a até isto da porta dela (o atributo CullAt da âncora, ModelCull): do fundo da
# loja maior até a porta são 84 studs, e da rua, a esta distância, só se vê o vidro. Vale para toda sala nova (lojinha, vagão...), que não
# pode ter peça que se mexe (Pivot_<Rótulo>: essas nunca somem; ficam numa âncora só delas, leves)
CULL_AT = 150.0

# as raridades (spec A.10, parte D), da mais comum à mais rara, e a cor do brilho de cada uma (o anel de luz do pedestal)
RARITIES = ("Comum", "Raro", "Epico", "Lendario")
RARITY_COLOR = dict(Comum=(70, 225, 95), Raro=(60, 150, 255), Epico=(178, 84, 255), Lendario=(255, 192, 36))

# os pedestais dos itens: o item fica no meio do tampo (a altura top); o vidro vai do tampo até o alto da caixa. O do
# Lendário fica num tablado redondo, mais largo e mais alto (o item mais raro da loja aparece mais). case: a caixa de
# vidro (o Interiores.py desenha), largura (em X e em Z) e altura acima do tampo: o item da Task 18b cabe nela
PEDESTAL = dict(size=(4.4, 9.6, 4.4), top=4.0, case=(3.8, 5.2))
PEDESTAL_LENDARIO = dict(size=(6.8, 10.4, 6.8), top=4.4, case=(4.4, 5.0))

K = 4 / 3  # as lojas da Task 16c (S2): os itens desenhados na Task 9 ficam K vezes maiores nelas


def item(name, u, d, size, y=0.0, solid=True, face="front"):
    return {"name": name, "u": float(u), "d": float(d), "y": float(y), "size": tuple(float(v) for v in size),
            "solid": solid, "face": face}


def big(*size):
    """Um item da Task 9 na loja da Task 16c: K vezes maior."""
    return tuple(v * K for v in size)


def _windows(left, right, wall, k=K):
    """A vitrine atrás de cada janela da frente, encostada na parede da frente (wall: a grossura dela): a da Task 9 (14 de
    largura, a base até o peitoril e o que se vê de fora até 8,4), k vezes maior, no meio do vão da parede (u ±19,5 no
    Quiosque, ±26 nas outras)."""
    w, h, d = 14.0 * k, 8.4 * k, 3.0 * k
    u = 19.5 if k == 1 else 26.0
    return [item(left, -u, wall + d / 2, (w, h, d), solid=False), item(right, u, wall + d / 2, (w, h, d), solid=False)]


def _table(u, d):
    """Mesa redonda com 2 banquinhos, um de cada lado (em u), e a luminária pendurada em cima."""
    lamp = big(2.4, 3.4, 2.4)
    return [item("Mesa", u, d, big(4.4, 3.9, 4.4)), item("Banquinho", u - 5.6, d, big(2.2, 2.4, 2.2)),
            item("Banquinho", u + 5.6, d, big(2.2, 2.4, 2.2)),
            item("Luminaria", u, d, lamp, y=17.9 - lamp[1], solid=False)]


def _side(name, u, d, size, y=0.0, solid=True):
    """Encostado numa parede do lado, olhando o meio da loja (size em u, altura, d)."""
    return item(name, u, d, size, y=y, solid=solid, face="center")


# ---- os itens das vitrines (Task 18b): a lista fechada pelo dono em 17/12 (spec A.10: "pode ser essa lista aí"), toda
# loja com um item de cada raridade. O modelo do Blender de cada um é "Item" + nome (avenida/art/blender/Itens.py), no
# frame da âncora LootItem: a Pivot no meio do tampo do pedestal (o ponto do LootSpot), a frente para −Z (a âncora gira
# como o interior: a frente olha a porta da loja). Cada item:
#   shop, rarity  a loja e a raridade;
#   size          (largura em X, altura, fundo em Z): a caixa do item, de pé no eixo do giro, ITEM_FLOAT acima do tampo: a
#                 versão em blocos (sem o modelo) e a medida do desenho; cabe na caixa de vidro do pedestal (case);
#   color         a cor da versão em blocos (material `material`);
#   front         a cor da peça que é a frente do item (a tela, o mostrador, os olhos), que fica para −Z; None se é redondo.
# O item flutua um pouco acima do tampo (acima do anel de luz) e gira devagar em volta do eixo Y que passa pela Pivot (o
# atributo Spin "Item:<ITEM_RPM>": todas as peças do modelo têm o rótulo Item; a Vida no mapa gira)
ITEM_FLOAT = 0.3
ITEM_RPM = 6.0
# a luz da vitrine (uma PointLight sem sombra): no alto da caixa de vidro, do lado da porta, para a frente do item não ficar
# escura embaixo da tampa do pedestal (dentro da loja só chega a luz ambiente e a dos pendentes)
ITEM_LIGHT = dict(color=(255, 244, 228), range=6.0, brightness=2.5)
ITEM_SPIN = {"Item": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))}


def _it(shop, rarity, size, color, material="SmoothPlastic", front=None):
    return dict(shop=shop, rarity=rarity, size=tuple(float(v) for v in size), color=color, material=material, front=front)


ITEMS = {
    "Coxinha": _it("Pastelaria", "Comum", (2.3, 2.85, 2.3), (236, 150, 56)),
    "PastelQueijo": _it("Pastelaria", "Comum", (3.1, 1.8, 1.3), (246, 196, 92)),
    "PastelGigante": _it("Pastelaria", "Raro", (3.2, 3.2, 1.3), (232, 160, 60)),
    "CaldoCana": _it("Pastelaria", "Epico", (2.9, 4.65, 2.6), (140, 214, 70)),
    "TachoOuro": _it("Pastelaria", "Lendario", (3.9, 4, 3.1), (255, 196, 58), "Metal"),
    "Coco": _it("Quiosque", "Comum", (2.2, 3.3, 2.3), (96, 182, 72)),
    "Chinelo": _it("Quiosque", "Comum", (1.4, 3.1, 1.1), (46, 120, 230), front=(255, 214, 60)),
    "Prancha": _it("Quiosque", "Raro", (1.8, 4.4, 0.8), (40, 206, 196)),
    "BoiaFlamingo": _it("Quiosque", "Epico", (3, 3.5, 3.1), (255, 120, 176)),
    "CocoDourado": _it("Quiosque", "Lendario", (3.4, 4.25, 2.6), (255, 196, 58), "Metal"),
    "Galao": _it("Posto", "Comum", (2, 2.95, 1.2), (226, 52, 46), front=(255, 214, 60)),
    "Pneu": _it("Posto", "Comum", (3.1, 3.1, 1), (44, 44, 52)),
    "PneuCromado": _it("Posto", "Raro", (3.2, 3.2, 1.1), (44, 44, 52)),
    "MotorTurbo": _it("Posto", "Epico", (3, 2.55, 1.7), (110, 116, 130), "Metal"),
    "GalaoDourado": _it("Posto", "Lendario", (3.2, 4.15, 1.5), (255, 196, 58), "Metal", front=(255, 236, 150)),
    "Fone": _it("Eletronicos", "Comum", (2.9, 2.6, 1.2), (255, 90, 170)),
    "Celular": _it("Eletronicos", "Comum", (1.7, 3.2, 0.4), (40, 42, 58), front=(60, 220, 255)),
    "Videogame": _it("Eletronicos", "Raro", (3, 1.7, 0.9), (60, 52, 92), front=(80, 220, 110)),
    "NotebookGamer": _it("Eletronicos", "Epico", (2.6, 1.8, 2.2), (34, 34, 46), front=(255, 70, 190)),
    "RoboOuro": _it("Eletronicos", "Lendario", (3.4, 4.15, 1.2), (255, 196, 58), "Metal", front=(70, 235, 255)),
    "AnelPrata": _it("Joalheria", "Comum", (2.3, 3.25, 1.1), (214, 220, 232), "Metal"),
    "ColarPerolas": _it("Joalheria", "Raro", (2.3, 3.5, 1.8), (110, 40, 150), "Fabric", front=(255, 120, 190)),
    "RelogioOuro": _it("Joalheria", "Raro", (1.6, 2.45, 2.5), (255, 196, 58), "Metal", front=(250, 250, 250)),
    "Coroa": _it("Joalheria", "Epico", (2.6, 1.95, 2.8), (255, 196, 58), "Metal"),
    "Cetro": _it("Joalheria", "Epico", (1.6, 4.65, 1.1), (255, 196, 58), "Metal"),
    "DiamanteGigante": _it("Joalheria", "Lendario", (3.7, 3.65, 3.7), (150, 236, 255), "Neon"),
}


def item_light_at(rarity):
    """Onde fica a luz da vitrine do item, no frame da âncora LootItem (acima do tampo, para a frente −z): (y, z)."""
    cw, ch = pedestal_of(rarity)["case"]
    return ch - 0.6, -(cw / 2 - 0.45)


def item_spin_attribute():
    """O valor do atributo Spin da âncora de um item das vitrines ("Item:<rpm>")."""
    return f"Item:{ITEM_RPM:g}"


# ---- os lugares dos itens das vitrines: (slot, item, raridade, u, d), o item em cima do pedestal: um lugar para cada item
# de ITEMS, na ordem das raridades (o Lendário por último, um só, na sala dos fundos); os outros nas vitrines (Task 18b: a
# Pastelaria e o Quiosque ganham o pedestal do Épico, a Pastelaria atrás da cozinha e o Quiosque do lado do vão da
# divisória, longe do caminho dele)
def spot(slot, item_name, rarity, u, d):
    return {"slot": slot, "item": item_name, "rarity": rarity, "u": float(u), "d": float(d)}


LOOT = {
    "Pastelaria": [spot(1, "Coxinha", "Comum", -34, 42.5), spot(2, "PastelQueijo", "Comum", -21, 42.5),
                   spot(3, "PastelGigante", "Raro", -8, 45.5), spot(4, "CaldoCana", "Epico", 8, 48),
                   spot(5, "TachoOuro", "Lendario", -33, 63)],
    "Quiosque": [spot(1, "Coco", "Comum", -34, 31), spot(2, "Chinelo", "Comum", 2, 31), spot(3, "Prancha", "Raro", 24, 31),
                 spot(4, "BoiaFlamingo", "Epico", -26.5, 31), spot(5, "CocoDourado", "Lendario", -32, 45.5)],
    "Posto": [spot(1, "Galao", "Comum", -22, 41), spot(2, "Pneu", "Comum", -8, 45),
              spot(3, "PneuCromado", "Raro", 6, 45), spot(4, "MotorTurbo", "Epico", 20, 41),
              spot(5, "GalaoDourado", "Lendario", 8, 66.4)],
    "Eletronicos": [spot(1, "Fone", "Comum", -36, 40), spot(2, "Celular", "Comum", -24, 40.5),
                    spot(3, "Videogame", "Raro", 0, 40.5), spot(4, "NotebookGamer", "Epico", 30, 40),
                    spot(5, "RoboOuro", "Lendario", -33, 62)],
    "Joalheria": [spot(1, "AnelPrata", "Comum", -34, 43), spot(2, "ColarPerolas", "Raro", 34, 43),
                  spot(3, "RelogioOuro", "Raro", -17, 43), spot(4, "Cetro", "Epico", 17, 43),
                  spot(5, "Coroa", "Epico", 0, 43), spot(6, "DiamanteGigante", "Lendario", 8, 63)],
}


def pedestal_of(rarity):
    return PEDESTAL_LENDARIO if rarity == "Lendario" else PEDESTAL


# a tranca de gambiarra da vitrine do Lendário (art/blender/TravaLendario.py): quantas travas cada loja usa (o Config.Hacker.Shops) e os
# cantos do pedestal, na ordem das travas: as duas primeiras na frente
VAULT_LOCKS = dict(Pastelaria=2, Quiosque=2, Posto=3, Eletronicos=3, Joalheria=4)
VAULT_CORNERS = ((-1, -1), (1, -1), (1, 1), (-1, 1))


def spot_top(s):
    """A altura (acima do piso) onde o item fica: o tampo do pedestal."""
    return pedestal_of(s["rarity"])["top"]


def _pedestals(shop_id):
    """Os pedestais dos lugares de item e, em cima do Lendário, o holofote pendurado no teto."""
    out = [item(f"Pedestal{s['rarity']}", s["u"], s["d"], pedestal_of(s["rarity"])["size"]) for s in LOOT[shop_id]]
    for s in LOOT[shop_id]:
        if s["rarity"] == "Lendario":
            y = PEDESTAL_LENDARIO["size"][1] + 0.1
            out.append(item("Holofote", s["u"], s["d"], (5, 17.9 - y, 5), y=y, solid=False))
    return out


LAYOUT = {
    # salão: mesas com luminária, a estufa nas vitrines, cartazes de preço pendurados atrás do balcão; vitrines: a cozinha
    # (chapa, fritadeira, bancada) atrás do balcão, a geladeira, o cardápio na divisória e os pastéis gigantes nos pedestais;
    # fundos: o tacho de ouro, farinha, botijões, caixas e a despensa
    "Pastelaria": [
        *_windows("VitrinePasteis", "VitrineSalgados", 2.0),
        *_table(-31, 12.5), *_table(-31, 25), *_table(31, 12.5), *_table(31, 25),
        item("Planta", -39.5, 4.5, (3, 5.5, 3)), item("Planta", 39.5, 4.5, (3, 5.5, 3)),
        _side("Quadro", -41.8, 18.75, (0.4, 5, 7), y=7.5, solid=False),
        _side("Quadro", 41.8, 18.75, (0.4, 5, 7), y=7.5, solid=False),
        item("Relogio", 0, 2.3, (3.4, 3.4, 0.6), y=13.2, solid=False, face="back"),
        item("CartazPreco", -9.5, 33.4, (8.5, 5.35, 0.6), y=12.6, solid=False),
        item("CartazPreco", 9.5, 33.4, (8.5, 5.35, 0.6), y=12.6, solid=False),
        item("Bancada", 6, 38.833, big(10, 4.6, 5)),
        item("Chapa", 21, 38.833, (12, 6.6, 6.667)),
        item("Fritadeira", 34.667, 38.833, big(10, 5.2, 5)),
        _side("GeladeiraRefri", 42 - 4.6 * K / 2, 48.5, big(4.6, 9.5, 6)),
        item("Cardapio", 12, 53.94 - 0.5 * K / 2, big(24, 5.5, 0.5), y=7 * K, solid=False),
        item("NeonPlaca", -32.5, 53.74, (8, 4, 0.4), y=8.5, solid=False),
        item("Planta", -39.5, 36.5, (3, 5.5, 3)),
        item("SacosFarinha", -8, 70 - 4 * K / 2, big(6, 3, 4)),
        item("Caixas", 4, 67.5, (6, 5, 5)),
        _side("Estante", 40.5, 62.5, (3, 9, 12)),
        item("Cartaz", -20, 69.85, (5, 6.5, 0.3), y=5.5, solid=False),
        item("Botijao", 12.5, 68.4, (2.4, 3.6, 2.4)), item("Botijao", 15.5, 68.4, (2.4, 3.6, 2.4)),
        item("Caixas", -20, 66.5, (6, 5, 5)), item("Caixas", 31, 59, (6, 5, 5)),
        *_pedestals("Pastelaria"),
    ],
    # salão: a cadeira do salva-vidas, pranchas na parede, carrinho de cocos, espreguiçadeiras e guarda-sol; vitrines: as
    # pranchas nos pedestais, óculos e a rede de pesca; fundos: o coco dourado, isopor, caixas e a estante de praia
    "Quiosque": [
        *_windows("VitrineCocos", "VitrinePranchas", 1.5, k=1),
        item("CadeiraSalvaVidas", -12, 15, (4.5, 11.6, 4.4)),
        *[_side("Prancha", -41.7, d, (1.6, 10, 3.2)) for d in (9, 13, 17)],
        item("Cocos", 26, 13, (7, 4.8, 5)),
        item("Espreguicadeira", 36.5, 13, (4.4, 3.6, 8.5)),
        item("GuardaSol", 30.5, 5.5, (6, 9, 6), solid=False),
        _side("PrateleiraChinelos", 41.7, 22, (1.6, 8, 8)),
        _side("Boia", -42.15, 22.5, (0.7, 4, 4), y=6, solid=False),
        item("Planta", -39.5, 4, (3, 5.5, 3)), item("Planta", 39.5, 4, (3, 5.5, 3)),
        _side("Quadro", 42.3, 9.5, (0.4, 5, 7), y=8.5, solid=False),
        item("Relogio", 0, 1.8, (3.4, 3.4, 0.6), y=13.2, solid=False, face="back"),
        item("Isopor", -28, 22, (5, 3.2, 3.6)),
        item("NeonPlaca", -33, 36.415, (8, 4, 0.4), y=8.5, solid=False),
        item("RedePesca", 22, 36.365, (12, 6, 0.5), y=7, solid=False),
        item("PrateleiraOculos", 13, 31, (3.4, 7, 3.4)),
        item("GeladeiraRefri", -5, 36.675 - 0.06 - 2.3, (6, 9.5, 4.6)),
        item("Quadro", 8, 36.415, (8, 5, 0.4), y=8, solid=False),
        item("Cartaz", 35, 36.465, (5, 6.5, 0.3), y=5, solid=False),
        _side("Estante", -41, 45, (3, 9, 12)),
        item("Isopor", 2, 50.2, (5, 3.2, 3.6)),
        item("Caixas", 30, 49.5, (6, 5, 5)),
        item("Caixas", -8, 50, (6, 5, 5)),
        item("Prancha", 36, 51.7, (3.2, 10, 1.6)),
        item("Quadro", -18, 52.25, (7, 5, 0.4), y=7, solid=False),
        item("Caixas", 10, 41, (6, 5, 5)),
        *_pedestals("Quiosque"),
    ],
    # salão: gôndolas de salgadinho, carrinhos de compras, freezer de sorvete e a máquina de café; vitrines: as geladeiras
    # cheias nas paredes, pneus, barris, o óleo na divisória e os pneus cromados nos pedestais; fundos: o galão dourado e o
    # estoque (a geladeira alta, caixas e a estante)
    "Posto": [
        *_windows("VitrineBebidas", "VitrineSalgadinhos", 2.0),
        _side("PrateleiraSalgadinho", -33, 19, big(3.6, 6.5, 9)),
        _side("PrateleiraSalgadinho", 33, 19, big(3.6, 6.5, 9)),
        item("CarrinhoCompras", -11.5, 8, (3.6, 4.4, 5.4)),
        item("CarrinhoCompras", 11.5, 8, (3.6, 4.4, 5.4)),
        item("FreezerSorvete", -24, 28, big(8, 3.6, 4)),
        _side("MaquinaCafe", -40, 10, (4, 7.5, 5)),
        item("Planta", 39.5, 4.5, (3, 5.5, 3)),
        item("Relogio", 0, 2.3, (3.4, 3.4, 0.6), y=13.2, solid=False, face="back"),
        _side("Cartaz", -41.85, 28, (0.3, 6.5, 5), y=6, solid=False),
        _side("Cartaz", 41.85, 28, (0.3, 6.5, 5), y=6, solid=False),
        _side("Geladeira", -(42 - 5 * K / 2), 41, big(5, 10.5, 8.5)),
        _side("Geladeira", 42 - 5 * K / 2, 41, big(5, 10.5, 8.5)),
        item("PrateleiraOleo", 18, 54.9, (14, 8, 3)),
        item("PilhaPneus", 34, 52.5, big(4.4, 5.6, 4.4)),
        item("PilhaPneus", -34, 52.5, big(4.4, 5.6, 4.4)),
        item("Barril", -2, 54, big(3, 4.2, 3)), item("Barril", 3.5, 54, big(3, 4.2, 3)),
        item("NeonPlaca", -32.5, 56.24, (8, 4, 0.4), y=8.5, solid=False),
        item("Geladeira", -24.5, 70 - 5 * K / 2, big(8.5, 10.5, 5)),
        item("Caixas", -36, 67.5, (6, 5, 5)),
        item("Caixas", 15.5, 67.5, (6, 5, 5)),
        _side("Estante", 40.5, 64, (3, 9, 12)),
        *_pedestals("Posto"),
    ],
    # salão: TVs nas paredes, celulares, videogame com a cadeira gamer, caixas de som e neon; vitrines: os telões
    # pendurados, notebooks, a parede de fones e as TVs na divisória, celulares e videogames nos pedestais; fundos: o
    # notebook de ouro, o rack de servidor, caixas e a estante
    "Eletronicos": [
        *_windows("VitrineTVs", "VitrineGames", 2.0),
        _side("PrateleiraTV", -40.2, 18, (3.6, 11.9, 15.6)),
        _side("PrateleiraTV", 40.2, 18, (3.6, 11.9, 15.6)),
        item("PrateleiraTV", 7.8, 49.64, (15.6, 11.9, 3.6)),
        _side("NeonParede", -41.6665, 18, (0.667, 1.067, 26), y=13.333, solid=False),
        _side("NeonParede", 41.6665, 18, (0.667, 1.067, 26), y=13.333, solid=False),
        item("ExpositorCelulares", -14, 12, big(8, 4.6, 4)),
        item("ExpositorVideogame", 14, 12, big(8, 5, 4)),
        item("CadeiraGamer", 14, 18.5, big(3.2, 4.6, 3.2)),
        _side("CaixaSom", -40, 30, big(3, 7, 3)),
        _side("CaixaSom", 40, 30, big(3, 7, 3)),
        item("MesaNotebooks", -28, 26, (10, 4.9, 5)),
        item("Planta", -39.5, 4.5, (3, 5.5, 3)), item("Planta", 39.5, 4.5, (3, 5.5, 3)),
        item("Relogio", 0, 2.3, (3.4, 3.4, 0.6), y=13.2, solid=False, face="back"),
        item("Telao", 0, 43, (12, 6, 1.2), y=11.9, solid=False),
        item("Telao", -24, 43, (12, 6, 1.2), y=11.9, solid=False),
        item("MesaNotebooks", 25, 48, (10, 4.9, 5)),
        item("PrateleiraFones", 31, 50.84, (10, 6, 1.2), y=5, solid=False),
        item("NeonPlaca", -32.5, 51.24, (8, 4, 0.4), y=8.5, solid=False),
        item("RackServidor", 36, 67.5, (6, 11, 4)),
        _side("Estante", -40.5, 66, (3, 9, 8)),
        item("Caixas", -10, 67, (6, 5, 5)),
        item("Caixas", 8, 67, (6, 5, 5)),
        item("Caixas", 26, 58.5, (6, 5, 5)), item("Caixas", -19, 67, (6, 5, 5)),
        item("Cartaz", 0, 52.71, (5, 6.5, 0.3), y=5, solid=False, face="back"),
        *_pedestals("Eletronicos"),
    ],
    # salão: tapete vermelho, colunas douradas, vitrines de joias nas paredes, pufes, almofadas de joia, o espelho e a
    # poltrona; vitrines: o lustre e a galeria dos pedestais (anéis, colares e a coroa no meio), a cortina de veludo;
    # fundos: o diamante, o cofre gigante, a estante de estojos e caixas
    "Joalheria": [
        *_windows("VitrineColares", "VitrineAneis", 2.0),
        item("TapeteVermelho", 0, 13, (10.667, 0.107, 20), solid=False),
        item("Coluna", -38, 26.25, (4.533, 17.867, 4.533)),  # a da Task 9 (3,4 x 13,4) vezes K, até o forro
        item("Coluna", 38, 26.25, (4.533, 17.867, 4.533)),
        _side("VitrineJoias", -(42 - 5 * K / 2), 15, big(5, 4.6, 12)),
        _side("VitrineJoias", 42 - 5 * K / 2, 15, big(5, 4.6, 12)),
        item("Pufe", -14, 11, big(4, 2, 4)), item("Pufe", 14, 11, big(4, 2, 4)),
        item("AlmofadaJoias", -21, 21, (6, 4.4, 4)), item("AlmofadaJoias", 21, 21, (6, 4.4, 4)),
        _side("Espelho", -41, 32, (1.6, 9, 5)),
        item("Poltrona", 37.5, 32, (4.6, 5, 4.6)),
        item("Planta", -39.5, 4.5, (3, 5.5, 3)), item("Planta", 39.5, 4.5, (3, 5.5, 3)),
        _side("Quadro", -41.8, 15, (0.4, 5, 7), y=8.5, solid=False),
        _side("Quadro", 41.8, 15, (0.4, 5, 7), y=8.5, solid=False),
        item("Relogio", 0, 2.3, (3.4, 3.4, 0.6), y=13.2, solid=False, face="back"),
        item("Lustre", 0, 44, big(8, 3.8, 8), y=12.85, solid=False),
        item("Cortina", 26, 53.64, (20, 14, 0.8), y=2, solid=False),
        item("Quadro", -32.5, 53.84, (7, 5, 0.4), y=7, solid=False),
        item("Planta", -39.5, 51, (3, 5.5, 3)),
        item("CofreGrande", -26, 70 - 6 * K / 2, big(10, 11.5, 6)),
        _side("Estante", 40.5, 63.5, (3, 9, 10)),
        item("Caixas", -8, 67, (6, 5, 5)), item("Caixas", 34, 61.6, (6, 5, 5)),
        item("NeonPlaca", 20, 55.36, (8, 4, 0.4), y=8.5, solid=False, face="back"),
        item("Quadro", -6, 69.8, (7, 5, 0.4), y=7.5, solid=False),
        *_pedestals("Joalheria"),
    ],
}


def box(it):
    """(u0, u1, y0, y1, d0, d1) da caixa do item, em coordenadas da loja."""
    su, sy, sd = it["size"]
    return it["u"] - su / 2, it["u"] + su / 2, it["y"], it["y"] + sy, it["d"] - sd / 2, it["d"] + sd / 2


# ---- o balcão, o piso, as paredes e o teto de cada loja (o dono, 24/12: "bem mais feitas"). No ponto e no giro da âncora do interior, uma
# âncora por modelo, para cada um mudar sozinho:
#   Dentro<ShopId>  o LAYOUT de cima: as vitrines, os pedestais e os móveis (Interiores.py);
#   Balcao<ShopId>  o balcão que é a cara da loja (a frente do caminhão, a barraca de feira...). Quem colide é o Counter de sempre, que ficou
#                   invisível: o modelo pode ter roda, vão e canto redondo. Na frente ele passa do Counter no máximo COUNTER_FRONT (é ali que fica o
#                   boneco na cena do caixa); dos lados e atrás, até COUNTER_AROUND, e o que é grosso ali colide (COUNTER_BOXES);
#   Piso<ShopId>    o desenho do piso, da parede da frente à divisória, em relevo baixo (até FLOOR_RELIEF: o pé não tropeça);
#   Salao<ShopId>   o que veste as paredes e o teto. Abaixo de WALK só sai até WALL_REACH da parede; nada bate nas luminárias do forro;
#   Vivo<ShopId>    a peça que se mexe, uma por loja no máximo (LIVE). Sem CullAt (quem tem Pivot_ nunca some), então é leve.
# Os desenhos: avenida/art/blender/Salao<ShopId>.py, um arquivo por loja com os três (ou quatro) modelos.
ROOM_LIMITS = dict(Balcao=3200, Piso=1200, Salao=3500, Vivo=900)  # triângulos no jogo, por modelo
COUNTER_FRONT, COUNTER_AROUND = 0.6, 2.5
FLOOR_RELIEF = 0.14
WALK, WALL_REACH = 9.0, 1.3


def counter(shop_id):
    """O balcão de blocos (shops._fvbox) em coordenadas da loja: u de -u a u, d de d0 a d1, o topo dele e a base do caixa (register)."""
    if shop_id == "Quiosque":
        return dict(u=10.5, d0=18.75, d1=23.25, top=4.6667, register=4.7444)
    return dict(u=14.0, d0=25.0, d1=31.0, top=6.2222, register=6.3259)


def _both(*boxes):
    """As caixas (u0, u1, y0, y1, d0, d1) e as mesmas do outro lado do balcão."""
    return [*boxes, *((-b[1], -b[0], *b[2:]) for b in boxes)]


# a porta da sala das câmeras (o modelo PortaReforco), na parede do fundo das lojas que chamam reforço, bem em frente à BackDoor: por ela o segurança entra e sai
# na tela (StaffDoor e GuardLife). hinge = a dobradiça da folha no frame do modelo (PortaReforco.py: DOBRADICA). Os blocos são a reserva: (rótulo, x, y, z,
# largura, altura, fundura, cor, material), no mesmo frame, com a frente em -Z. lamp = a luminária em cima dela, numa peça fantasma: atrás das caixas do
# estoque nenhuma luz da loja chega
STAFF_DOOR = dict(
    shops=("Eletronicos",), hinge=(2.3, 0.0, -0.34), lamp=dict(at=(0.0, 8.6, -2.6), color=(255, 206, 150), range=17, brightness=1.5),
    blocks=[
        ("BatenteE", 2.7, 4.0, -0.3, 0.8, 8.0, 0.6, (91, 102, 153), "Metal"), ("BatenteD", -2.7, 4.0, -0.3, 0.8, 8.0, 0.6, (91, 102, 153), "Metal"),
        ("BatenteT", 0.0, 7.55, -0.3, 4.6, 0.9, 0.6, (91, 102, 153), "Metal"), ("Fundo", 0.0, 3.55, -0.06, 4.6, 7.1, 0.05, (12, 15, 30), "SmoothPlastic"),
        ("Folha", 0.0, 3.6, -0.34, 4.5, 6.9, 0.3, (255, 182, 46), "SmoothPlastic"), ("Luz", 0.0, 8.35, -0.34, 0.9, 0.7, 0.9, (255, 59, 78), "SmoothPlastic"),
    ],
)

# o que colide em volta do Counter (u0, u1, y0, y1, d0, d1). Atrás, os lugares do atendente que aparece com o alarme ficam vazios
# (CrowdRules.Spots: 1,5 atrás do balcão, a 5,6, 8,2 e 10,8 do meio); na Joalheria a tampa aberta do porta-joias ocupa os dois do meio, e a caixa dela
# manda o atendente para o de 10,8, senão ele apareceria dentro do espelho
COUNTER_BOXES = dict(
    Pastelaria=_both((14.0, 16.4, 0.0, 6.2, 25.6, 31.0)),
    Quiosque=_both((10.5, 12.4, 0.0, 4.6, 19.0, 23.2)),
    Posto=_both((14.0, 15.6, 0.0, 6.0, 25.0, 31.0), (12.7, 15.6, 0.0, 14.0, 31.0, 33.5)),  # as rodas e as portas da cabine
    Eletronicos=_both((14.0, 16.4, 0.0, 6.2, 25.4, 31.0)),
    Joalheria=[*_both((14.0, 15.4, 0.0, 6.2, 25.0, 31.0)), (-9.65, 9.65, 6.0, 15.0, 31.2, 33.3)],
)


def block(name, u, y, d, size, color, mat="SmoothPlastic"):
    """Um bloco da versão em blocos: u e d no meio, y embaixo, como os itens do leiaute."""
    return dict(name=name, u=float(u), y=float(y), d=float(d), size=tuple(float(v) for v in size), color=color, mat=mat)


# a versão em blocos (sem os modelos): poucos, a mesma ideia de longe. O balcão ainda leva a cópia do Counter (shops._counter)
ROOM_BLOCKS = dict(
    Pastelaria=dict(
        Balcao=[block("Toldo", 0, 14.0, 28, (30, 0.8, 6.4), (232, 62, 54)), block("Roda", -9.4, 0, 24.7, (5, 5, 0.5), (150, 92, 52), "Wood"),
                block("Roda", 9.4, 0, 24.7, (5, 5, 0.5), (150, 92, 52), "Wood")],
        Piso=[block("Ladrilho", 0, 0.05, 28, (83.8, 0.05, 51.8), (250, 206, 92))],
        Salao=[block("Azulejo", -41.8, 0.1, 28, (0.3, 6.6, 51.6), (250, 246, 232)), block("Azulejo", 41.8, 0.1, 28, (0.3, 6.6, 51.6), (250, 246, 232)),
               block("Varal", 0, 15.8, 18, (83.6, 0.2, 0.2), (255, 214, 130), "Neon")],
        Vivo=[block("Volante", -12.75, 6.55, 25.2, (3, 3, 0.4), (255, 200, 60))],
    ),
    Quiosque=dict(
        Balcao=[block("Bambu", 0, 0.4, 18.5, (21, 3.6, 0.4), (214, 182, 104), "Wood")],
        Piso=[block("Areia", 0, 0.05, 19, (84.6, 0.05, 34.8), (244, 220, 160), "Sand")],
        Salao=[block("Viga", 0, 16.4, 13, (84.6, 0.8, 0.8), (150, 104, 60), "Wood")],
        Vivo=[block("Leque", 0, 15.2, 13, (9, 0.2, 1.6), (96, 172, 84))],
    ),
    Posto=dict(
        Balcao=[block("Grade", 0, 2.7, 24.9, (12.4, 2.9, 0.4), (70, 74, 88), "Metal"), block("Farol", -10.1, 3.0, 24.9, (2.4, 2.4, 0.4), (255, 232, 176), "Neon"),
                block("Farol", 10.1, 3.0, 24.9, (2.4, 2.4, 0.4), (255, 232, 176), "Neon"), block("Cabine", 0, 13.4, 32.2, (28.4, 1.4, 2.6), (232, 84, 52))],
        Piso=[block("Concreto", 0, 0.05, 29.2, (83.8, 0.05, 54.1), (188, 190, 188), "Concrete")],
        Salao=[block("Telha", -41.8, 0.1, 29.2, (0.3, 6.6, 54), (70, 152, 116), "Metal"), block("Telha", 41.8, 0.1, 29.2, (0.3, 6.6, 54), (70, 152, 116), "Metal"),
               block("Trelica", 0, 16.0, 18, (83.6, 1.2, 0.5), (250, 190, 64), "Metal")],
        Vivo=[block("Pombo", 9.0, 6.3, 27.4, (1.8, 2.4, 1.8), (146, 158, 184))],
    ),
    Eletronicos=dict(
        Balcao=[block("Punho", -15.2, 0, 28, (2.4, 6, 5), (206, 198, 234)), block("Punho", 15.2, 0, 28, (2.4, 6, 5), (206, 198, 234))],
        Piso=[block("Placas", 0, 0.05, 26.7, (83.8, 0.05, 49.2), (62, 56, 92))],
        Salao=[block("Sanca", 0, 16.3, 28, (30, 0.4, 0.4), (66, 206, 220), "Neon")],
    ),
    Joalheria=dict(
        Balcao=[block("Tampa", 0, 6.3, 32.4, (19.2, 8, 0.6), (176, 58, 92), "Fabric"), block("Fecho", 0, 2.6, 24.8, (2.6, 2.2, 0.4), (255, 200, 61), "Metal")],
        Piso=[block("Marmore", 0, 0.05, 28, (83.8, 0.05, 51.8), (244, 240, 234), "Marble")],
        Salao=[block("Friso", 0, 15.8, 53.8, (60, 0.8, 0.4), (255, 200, 61), "Metal")],
        Vivo=[block("Bailarina", -10.4, 6.3, 29, (1.6, 3.4, 1.6), (150, 160, 184))],
    ),
)

# a peça viva de cada loja: {rótulo: (ponto, eixo)} no frame do modelo e os atributos que a Vida no mapa lê (WorldLife: Spin = "rótulo:rpm",
# Sway = "rótulo:graus"). Só o balanço e o giro lento: nada de girar sem parar na cara de quem joga
LIVE = dict(
    Pastelaria=dict(parts={"Volante": ((-12.75, 8.05, 25.2), (0.0, 0.0, 1.0))}, moves=dict(Spin="Volante:5")),
    Quiosque=dict(parts={"Leque": ((0.0, 15.4, 13.0), (0.0, 1.0, 0.0))}, moves=dict(Spin="Leque:8")),
    Posto=dict(parts={"Cabeca": ((9.0, 7.9, 27.4), (0.0, 0.0, 1.0))}, moves=dict(Sway="Cabeca:7")),
    Joalheria=dict(parts={"Bailarina": ((-10.4, 6.5, 29.0), (0.0, 1.0, 0.0))}, moves=dict(Spin="Bailarina:3")),
)

# a frase do para-choque do caminhão: a tábua fica colada na frente do para-choque do modelo, que a troca deixa invisível (só a frase aparece)
BUMPER = dict(key="POSTO_PARACHOQUE", text="SE ESTOU DEVAGAR, É O MALOTE", u=0.0, y=0.75, d=24.45, size=(23.0, 1.3, 0.1), color=(246, 244, 236),
              ink=(196, 44, 40))


# a luz de cada loja (o dono, duas vezes: lugar iluminado demais). A casca é a Fachada<ShopId>, que já está no ar: o desenho dela não muda, só a cor que
# a âncora manda pintar depois da troca (Color_<Rótulo>).
#   shell    as calhas do forro mais fracas e mais quentes, e a parede e o teto de dentro um tom mais escuros;
#   inside   o que acende nos móveis (Dentro<ShopId>): a geladeira brilha um pouco, sempre menos que o balcão;
#   pendant  a cor da lâmpada em cima do caixa (a luz que ela faz continua a mesma);
#   beams    a luz que o balcão joga no chão: uma mancha por farol (u, d), com a imagem da poça de luz dos postes
MOOD = dict(
    Pastelaria=dict(
        shell={"Lampada_FFDEA0": (150, 104, 56), "Teto": (164, 138, 104), "Forro": (222, 184, 118)},
        inside={"Back_FFD68C": (140, 96, 48), "Light": (92, 108, 114), "Panel_FAFAFA": (112, 104, 92)},
        pendant=(214, 160, 92),
    ),
    Quiosque=dict(
        shell={"Lampada_FFDEA0": (150, 104, 56), "Forro": (236, 202, 156), "Teto": (196, 164, 122)},
        inside={"Light": (92, 108, 114), "Panel_FAFAFA": (112, 104, 92)},
        pendant=(214, 160, 92),
    ),
    Posto=dict(
        shell={"Luminaria": (146, 112, 72), "Teto": (150, 142, 130), "Forro": (216, 194, 156)},
        inside={"Light": (92, 116, 124), "Panel_96DCFF": (74, 118, 138)},
        pendant=(196, 146, 88),
        beams=dict(at=((-12.7, 18.9), (12.7, 18.9)), size=(9.0, 10.4), y=0.21, color=(255, 214, 150), alpha=0.58),
    ),
)

# a luz da frente do balcão, uma só por loja e sem sombra: (u, y, d) na frente dele, a cor, o alcance e a força. A loja com None fica só com a luz de
# cima do caixa.
# (com a luz do teto, o chão de nenhuma loja passa de 1,5: a conta do test_interiors.py; elas recebiam de 1,9 a 2,1 e saíam brancas)
COUNTER_LIGHT = dict(
    Pastelaria=None,
    Quiosque=dict(at=(0.0, 11.0, 9.5), color=(255, 214, 164), range=26.0, brightness=0.8),
    Posto=dict(at=(0.0, 7.5, 19.0), color=(255, 206, 140), range=20.0, brightness=0.5),
    Eletronicos=dict(at=(0.0, 12.0, 13.5), color=(255, 248, 240), range=26.0, brightness=0.7),
    Joalheria=dict(at=(0.0, 12.0, 13.5), color=(255, 214, 150), range=28.0, brightness=0.65),
)


def mood(shop_id, key):
    """A parte `key` da luz da loja (MOOD), ou None: a loja fica como a fachada e os móveis a desenharam."""
    return MOOD.get(shop_id, {}).get(key)


def max_triangles():
    """{modelo: o máximo de triângulos dele} de todas as âncoras do interior."""
    out = {f"Dentro{sid}": 12000 for sid in LAYOUT}
    for sid in LAYOUT:
        out.update({kind + sid: n for kind, n in ROOM_LIMITS.items() if kind != "Vivo" or sid in LIVE})
    return out


def spot_row(r):
    """A linha de um lugar de item num módulo gerado."""
    x, y, z = r["Position"]
    return (f'\t{{ ShopId = "{r["ShopId"]}", Slot = {r["Slot"]}, Rarity = "{r["Rarity"]}", Item = "{r["Item"]}", '
            f'Position = {{ X = {x:.3f}, Y = {y:.3f}, Z = {z:.3f} }} }},')


def loot_luau(spots):
    """O texto do módulo Shared/LootSpots.luau (gerado pelo build.py): a lista dos lugares de item, cada um { ShopId, Slot,
    Rarity, Item, Position } (spots: shops.loot_spots(), já com a posição no mundo)."""
    lines = [
        "--!strict",
        "-- GERADO pelo avenida/builder/build.py da tabela LOOT do avenida/builder/interiors.py: não edite aqui (mude a tabela",
        "-- e rode o build.py; o pytest confere que este arquivo é igual à tabela).",
        "--",
        "-- Os lugares dos itens das vitrines das lojas (fase 3, Tasks 18 e 18b; o roubo é a parte D): 5 por loja (6 na",
        "-- Joalheria), um para cada item da lista do dono, cada um em cima de um pedestal com vidro e o anel de luz na cor da",
        "-- raridade; o Lendário fica na sala dos fundos. Na loja, a pasta LootSpots tem uma peça fantasma LootSpot em cada",
        "-- lugar, com os mesmos atributos (ShopId, Slot, Rarity, Item), e a pasta LootItems tem o item de cada lugar (o Model",
        "-- LootItem, com os mesmos atributos: a âncora do modelo \"Item\" .. Item, que gira devagar).",
        "export type Rarity = \"Comum\" | \"Raro\" | \"Epico\" | \"Lendario\"",
        "export type Spot = {",
        "\tShopId: string, -- a loja (o Model em Workspace.Shops)",
        "\tSlot: number, -- 1 a N dentro da loja",
        "\tRarity: Rarity,",
        "\tItem: string, -- o item da spec A.10; o modelo do Blender dele é \"Item\" .. Item (Task 18b)",
        "\tPosition: { X: number, Y: number, Z: number }, -- no mundo: o meio do tampo do pedestal, onde o item fica",
        "}",
        "",
        "local LootSpots: { Spot } = {",
    ]
    lines += [spot_row(r) for r in spots]
    lines += ["}", "", "return LootSpots", ""]
    return "\n".join(lines)


def write_loot_spots(path, spots):
    """Escreve o LootSpots.luau."""
    return write_module(path, loot_luau(spots))


def write_module(path, text):
    """Escreve um módulo gerado (só quando muda, para não mexer no arquivo à toa); devolve se escreveu."""
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    except FileNotFoundError:
        pass
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True
