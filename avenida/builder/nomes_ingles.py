"""
O nome em inglês dos prédios que já estão no jogo com a letra 3D só em português (art/blender/NomesIngles.py): quatro lojinhas e o Museu do Sol.

A âncora NomeIngles é irmã da do prédio, nunca filha: a troca do prédio (Swaps) apagaria o que estivesse dentro dele. Ela leva
  Alpha_<Rótulo> = 1   sem a tela de alguém, vale o português; quem lê em inglês vê (Shared/SignRules, WorldSigns)
  Covers               "<Model irmão>:<rótulos>", a letra antiga que some para quem lê em inglês quando a nova chega
  NightGlow            as letras acendem à noite, como as do prédio
Sem o modelo (ID 0) nada disso acontece: o nome de sempre continua no prédio, para todos.
"""
import json
import os

from rbxlx import Inst
from swap import anchor

_MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "blender", "out", "models.json")
# prédio -> (o Model irmão, os rótulos da letra antiga). Na Sorveteria e na Brinquedos o resto do letreiro está fundido com a fachada: quem o
# tampa é a placa nova
COVERS = {
    "Padaria": ("Fachada", ("Letra",)), "Relojoaria": ("Fachada", ("Letra",)), "Sorveteria": ("Fachada", ("Letra", "Coco")),
    "Brinquedos": ("Fachada", ("Letra",)), "Museu": ("Shell", ("Letra",)),
}
# os triângulos da letra antiga (contados no FBX do prédio, test_ingles): quem lê em inglês vê a nova no lugar dela, nunca as duas
OLD = {"Padaria": 715, "Relojoaria": 670, "Sorveteria": 635, "Brinquedos": 512, "Museu": 1888}


def model_name(place):
    return f"Nome{place}En"


def replaced(model):
    """Os triângulos que somem da tela de quem vê o modelo `model` (0: não é um nome em inglês à parte)."""
    return next((n for place, n in OLD.items() if model_name(place) == model), 0)


def labels(model):
    """Os rótulos das peças do modelo (o models.json), sem a Pivot."""
    with open(_MODELS, encoding="utf-8") as f:
        row = next(r for r in json.load(f) if r["name"] == model)
    return sorted({p.split("_")[0] for p in row["parts"]} - {"Pivot"})


def build(parent, place, at, ry=0.0, tone=None):
    """Põe em `parent` (o Model do prédio) a âncora do nome em inglês, no mesmo ponto e giro da do prédio. tone: o NightTone dela."""
    if place not in COVERS:
        return None
    sign = Inst("Model", "NomeIngles")
    parent.add(sign)
    name = model_name(place)
    anchor(sign, name, *at, ry=ry, alphas={label: 1 for label in labels(name)})
    sibling, old = COVERS[place]
    sign.attributes.update(Covers=f"{sibling}:{','.join(old)}", NightGlow="LetraEn", NightSign=True)
    if tone is not None:
        sign.attributes["NightTone"] = tone
    return sign
