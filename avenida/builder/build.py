#!/usr/bin/env python3
"""
Monta o arquivo do jogo AVENIDA DO ASSALTO (avenida/place/AvenidaDoAssalto.rbxlx) sem abrir o Studio:
serviços, iluminação (GDD 13.2), o mapa e todos os scripts de avenida/src.

    python3 avenida/builder/build.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common  # noqa: E402
import enxuga  # noqa: E402
import interiors  # noqa: E402
import ruas  # noqa: E402
import shops  # noqa: E402
import small_shops  # noqa: E402
import world  # noqa: E402
from common import ROOT  # noqa: E402
from rbxlx import Color, Content, Inst, Int, Token, scripts_from_dir, write_place  # noqa: E402

OUT = os.path.join(ROOT, "place", "AvenidaDoAssalto.rbxlx")
ASSET_IDS = os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "AssetIds.luau")
# gerado daqui (interiors.LOOT): os lugares dos itens das vitrines, que a parte D lê
LOOT_SPOTS = os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "LootSpots.luau")
SMALL_LOOT_SPOTS = os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "SmallLootSpots.luau")


def read_asset_ids(path=ASSET_IDS):
    """{nome: "rbxassetid://id"} do Shared/AssetIds.luau (as imagens enviadas ao Roblox)."""
    with open(path, encoding="utf-8") as f:
        return {k: f"rbxassetid://{v}" for k, v in re.findall(r'(\w+) = "rbxassetid://(\d+)"', f.read())}


SKY_FACES = dict(ft="SkyboxFt", bk="SkyboxBk", lf="SkyboxLf", rt="SkyboxRt", up="SkyboxUp", dn="SkyboxDn")


def sky_inst(ids):
    """O céu de desenho (Task 29, art/ceu/make.py): o Sky do Lighting com as 6 imagens do dia (ceu_ft ... ceu_dn do AssetIds). A tarde
    e a noite entram na tela do jogador (ZoneLight, pela hora do DayCycle), porque o Sky do Roblox não escurece sozinho. Sem as 6
    IDs não há Sky: o céu padrão do Roblox fica. O sol do Roblox continua (CelestialBodiesShown); de noite, mais estrelas e a
    lua do jogo, maior (a noite mais viva, ruas.SKY; sem a imagem enviada, a lua do Roblox)."""
    if not all(f"ceu_{f}" in ids for f in SKY_FACES):
        return None
    faces = {prop: Content(ids[f"ceu_{f}"]) for f, prop in SKY_FACES.items()}
    own = dict(MoonTextureId=Content(ids[ruas.SKY["image"]]), MoonAngularSize=ruas.SKY["moon"]) if ids.get(ruas.SKY["image"]) else {}
    return Inst("Sky", "Sky", CelestialBodiesShown=True, StarCount=Int(ruas.SKY["stars"]), **own, **faces)


# as imagens da tela de carregamento (src/ReplicatedFirst/LoadingView): ela roda antes de o Shared/AssetIds chegar no aparelho, então o lugar
# leva uma cópia só destas, tirada do próprio AssetIds: a foto do letreiro em duas metades (sem e com neve) e as letras acesas, em cada língua
# (art/capa/entrada.py). Nome sem ID fica de fora, e a tela usa o nome em texto.
LOADING_IMAGES = tuple(f"entrada_{lang}_{part}" for lang in ("pt", "en") for part in ("normal_1", "normal_2", "neve_1", "neve_2", "letras"))
LOADING_SOUND = "som_golpe_letra"  # o clique de luz de cada letra (art/sons/golpes.py), que também só existe depois de enviado

def loading_images(ids):
    """O ModuleScript LoadingImages do ReplicatedFirst: { nome = "rbxassetid://id" } das LOADING_IMAGES e do LOADING_SOUND que têm ID."""
    lines = [f'\t{name} = "{ids[name]}",' for name in (*LOADING_IMAGES, LOADING_SOUND) if name in ids]
    source = "-- Gerado por builder/build.py a partir do Shared/AssetIds: as imagens da tela de carregamento\nreturn {\n" + "\n".join(lines) + "\n}\n"
    return Inst("ModuleScript", "LoadingImages", Source=source)


def build(out_path=None, whole=False):
    """Monta o lugar em out_path (sem ele, o lugar de verdade, OUT). O lugar de verdade também reescreve antes os módulos
    gerados (o Shared/LootSpots.luau), para levar a versão nova; o pytest, que monta em outro arquivo, não mexe em src.
    whole: com a versão em blocos de tudo, também do que ninguém alcança e da miudeza (enxuga.py)."""
    common.reset()
    src = os.path.join(ROOT, "src")
    if out_path is None and interiors.write_loot_spots(LOOT_SPOTS, shops.loot_spots()):
        print(f"wrote {os.path.relpath(LOOT_SPOTS)}")
    if out_path is None and interiors.write_module(SMALL_LOOT_SPOTS, small_shops.loot_luau()):
        print(f"wrote {os.path.relpath(SMALL_LOOT_SPOTS)}")

    def scripts(*parts):
        path = os.path.join(src, *parts)
        return scripts_from_dir(path) if os.path.isdir(path) else []

    sky = sky_inst(read_asset_ids())
    lighting = Inst(
        "Lighting", "Lighting",
        Technology=Token(4),  # Future
        Brightness=3.0,
        ClockTime=14.5,
        GlobalShadows=True,
        Ambient=Color.rgb(110, 120, 145),
        OutdoorAmbient=Color.rgb(150, 160, 190),
        ShadowSoftness=0.5,
        children=[
            Inst("Atmosphere", "Atmosphere", Density=0.32, Offset=0.0, Glare=0.3, Haze=1.0, Color=Color.rgb(215, 222, 235), Decay=Color.rgb(110, 115, 135)),
            Inst("ColorCorrectionEffect", "ColorCorrection", Contrast=0.2, Saturation=0.25, Brightness=0.02, TintColor=Color.rgb(248, 244, 255)),
            Inst("BloomEffect", "Bloom", Intensity=0.8, Size=40, Threshold=1.6),
            Inst("SunRaysEffect", "SunRays", Intensity=0.05, Spread=0.6),
            *([sky] if sky else []),
        ],
    )

    # o chão de terreno é montado pelo servidor (TerrainBuilder, pelo Config.Terrain); aqui só as nuvens.
    # A grama animada fica desligada já no arquivo: o cliente usa o valor do arquivo, e ela furava o chão em xadrez.
    # As nuvens de 3D ficam finas (Cover 0,15, Density 0,3): as nuvens fofas são as do céu de desenho (art/ceu), e as duas na mesma
    # intensidade dobrariam a nuvem. Um fio de nuvem que anda e muda de lugar com a câmera só dá profundidade ao céu pintado.
    terrain = Inst("Terrain", "Terrain", Decoration=False, children=[Inst("Clouds", "Clouds", Cover=0.15, Density=0.3)])
    roots = world.build_world(read_asset_ids())
    if not whole:
        enxuga.lean(roots)
    workspace = Inst("Workspace", "Workspace", StreamingEnabled=False, children=[*roots, terrain])

    shared = Inst("Folder", "Shared", children=scripts("ReplicatedStorage", "Shared"))
    replicated = Inst("ReplicatedStorage", "ReplicatedStorage", children=[shared, Inst("Folder", "Models3D"), Inst("Folder", "VFX")])
    sss = Inst("ServerScriptService", "ServerScriptService", children=scripts("ServerScriptService"))
    starter_player = Inst(
        "StarterPlayer", "StarterPlayer",
        CharacterWalkSpeed=24.0,  # a da esteira no nível 0 (Config.Treadmill.Base), até o servidor escrever a de cada um
        EnableMouseLockOption=True,
        children=[Inst("StarterPlayerScripts", "StarterPlayerScripts", children=scripts("StarterPlayer", "StarterPlayerScripts"))],
    )
    first = Inst("ReplicatedFirst", "ReplicatedFirst", children=[*scripts("ReplicatedFirst"), loading_images(read_asset_ids())])
    players = Inst("Players", "Players", CharacterAutoLoads=False)
    chat = Inst("TextChatService", "TextChatService", ChatVersion=Token(1))

    out = out_path or OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)
    count = write_place(out, [lighting, first, replicated, sss, Inst("SoundService", "SoundService"), starter_player, players, chat, workspace])
    print(f"wrote {os.path.relpath(out)}: {count} instances")
    return out


if __name__ == "__main__":
    build()
