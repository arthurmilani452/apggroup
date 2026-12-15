#!/usr/bin/env python3
"""
Monta o arquivo do jogo AVENIDA DO ASSALTO (avenida/place/AvenidaDoAssalto.rbxlx) sem abrir o Studio:
serviços, iluminação (GDD 13.2), o mapa e todos os scripts de avenida/src.

    python3 avenida/builder/build.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import CYL, ROOT, part  # noqa: E402
from rbxlx import CF, Color, Inst, Int, Token, scripts_from_dir, write_place  # noqa: E402

OUT = os.path.join(ROOT, "place", "AvenidaDoAssalto.rbxlx")


def build_plaza():
    """Praça provisória: um disco de raio 45 (as próximas tarefas trocam por praça, terrenos e avenida)."""
    plaza = Inst("Model", "Plaza")
    # cilindro deitado: o eixo do cilindro é o X, então gira 90 graus em Z (tamanho = espessura, diâmetro, diâmetro)
    plaza.add(part("Floor", (2, 90, 90), CF.angles(0, -1, 0, 0, 0, math.radians(90)), (150, 150, 158), "Concrete", shape=CYL))
    plaza.add(part("SpawnLocation", (12, 1, 12), CF(0, 0.5, 0), (255, 200, 60), "Neon", cls="SpawnLocation", Neutral=True, Duration=Int(0)))
    return plaza


def build(out_path=None):
    src = os.path.join(ROOT, "src")

    def scripts(*parts):
        path = os.path.join(src, *parts)
        return scripts_from_dir(path) if os.path.isdir(path) else []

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
        ],
    )

    terrain = Inst("Terrain", "Terrain", children=[Inst("Clouds", "Clouds", Cover=0.5)])
    workspace = Inst("Workspace", "Workspace", StreamingEnabled=False, children=[build_plaza(), terrain])

    shared = Inst("Folder", "Shared", children=scripts("ReplicatedStorage", "Shared"))
    replicated = Inst("ReplicatedStorage", "ReplicatedStorage", children=[shared, Inst("Folder", "Models3D"), Inst("Folder", "VFX")])
    sss = Inst("ServerScriptService", "ServerScriptService", children=scripts("ServerScriptService"))
    starter_player = Inst(
        "StarterPlayer", "StarterPlayer",
        CharacterWalkSpeed=16.0,
        EnableMouseLockOption=True,
        children=[Inst("StarterPlayerScripts", "StarterPlayerScripts", children=scripts("StarterPlayer", "StarterPlayerScripts"))],
    )
    players = Inst("Players", "Players", CharacterAutoLoads=False)
    chat = Inst("TextChatService", "TextChatService", ChatVersion=Token(1))

    out = out_path or OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)
    count = write_place(out, [lighting, replicated, sss, Inst("SoundService", "SoundService"), starter_player, players, chat, workspace])
    print(f"wrote {os.path.relpath(out)}: {count} instances")
    return out


if __name__ == "__main__":
    build()
