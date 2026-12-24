"""
Os letreiros gigantes das cinco lojas grandes, em cima do telhado: a âncora do modelo Letreiro<Loja> (art/blender/Letreiros.py)
por cima da placa em blocos de sempre (a tábua com o texto, que fica valendo enquanto o modelo não chega).

  Pastelaria    o pastel mordido, com o pombo assaltante puxando o queijo
  Quiosque      a prancha mordida e o tubarão que levou o guarda-sol
  Posto         a bomba antiga e o jegue assaltante bebendo da mangueira
  Eletronicos   o gato de luz pendurado no poste e o benjamim gigante
  Joalheria     o anel gigante e o papagaio madame com o colar de pérolas

Cada um tem um bicho que balança de leve (Sway) e as lâmpadas que correm (Blink); a pedra do anel gira devagar (Spin). Quem mexe é a
tela (StarterPlayerScripts/WorldLife), que deixa tudo parado e aceso com menos movimento. O nome vem numa malha por idioma: a tela
mostra a da pessoa (WorldSigns.localizeMesh) e o servidor já esconde a do inglês. À noite só as letras acendem (NightLights).
Aqui não há sorteio (common.RNG) e nada colide.
"""
from swap import anchor

# por loja: as peças que se mexem ({rótulo: (ponto, eixo)}, o "spin_axes" do models.json), o balanço em graus, as lâmpadas e o jeito
# delas, quanto da cor as letras acendem à noite (NightTone: letra clara acesa no tom cheio vira um borrão) e as peças por idioma
LETREIROS = dict(
    Pastelaria=dict(parts={"Pombo": ((-15.0, 14.6, -2.4), (0.0, 0.0, -1.0))}, sway="Pombo:4", blink="LampA,LampB,LampC", mode="corre", tone=1.0,
                    names=("Nome", "Contorno")),
    Quiosque=dict(parts={"Tubarao": ((-27.0, 2.0, -2.0), (0.0, 0.0, -1.0))}, sway="Tubarao:4", blink="Lampada", mode="corre", tone=0.5,
                  names=("Nome", "Contorno")),
    Posto=dict(parts={"Jegue": ((-30.6, 13.0, 2.8), (0.0, 0.0, -1.0))}, sway="Jegue:4", blink="LampA,LampB,LampC", mode="corre", tone=0.62,
               names=("Nome", "Contorno", "Fiado")),
    Eletronicos=dict(parts={"Gato": ((30.1, 24.6, -1.6), (0.0, 0.0, -1.0))}, sway="Gato:5", blink="LampA,LampB,LampC", mode="corre",
                     names=("Nome", "Contorno")),
    Joalheria=dict(parts={"Louro": ((21.4, 22.0, -1.0), (0.0, 0.0, -1.0)), "Pedra": ((-25.6, 25.0, -0.6), (0.0, 1.0, 0.0))},
                   sway="Louro:4", spin="Pedra:5", blink="LampA,LampB,LampC", mode="corre", tone=0.6, names=("Nome", "Contorno")),
)

LANGUAGES = ("Pt", "En")


def model_name(shop_id):
    return f"Letreiro{shop_id}"


def anchor_sign(placa, shop_id, x, y0, z, face):
    """Marca a placa em blocos (o Model `placa`) para virar o letreiro 3D da loja, com o pé em (x, y0, z), virado para a rua."""
    spec = LETREIROS[shop_id]
    ghost = anchor(placa, model_name(shop_id), x, y0, z, ry=face, parts=spec["parts"],
                   alphas={f"{label}En": 1 for label in spec["names"]})
    placa.attributes.update(Sway=spec["sway"], Blink=spec["blink"], BlinkMode=spec["mode"])
    if "spin" in spec:
        placa.attributes["Spin"] = spec["spin"]
    if "tone" in spec:  # (sem tone, o nome já traz o fio de neon dele: na Cidade Neon é sempre fim de tarde)
        placa.attributes.update(NightGlow=",".join(f"Nome{lang}" for lang in LANGUAGES), NightSign=True, NightTone=spec["tone"])
    for board in placa.children:
        for gui in board.children:
            if gui.cls == "SurfaceGui":
                gui.attributes["BlockOnly"] = True  # o modelo já traz o nome em letras 3D: a troca tira este
    return ghost
