#!/usr/bin/env python3
"""
O mapa exportado (export.py) como quem joga em inglês vê, para fotografar com o render.mjs.

    python3 avenida/tools/preview/ingles.py /tmp/m.json /tmp/m_en.json

Faz o que a tela faz (StarterPlayerScripts/WorldSigns): a placa de texto com TextKey ganha a frase do Strings.en, a letra 3D de rótulo ...En
aparece e a ...Pt some, e o nome antigo do prédio some onde a âncora NomeIngles manda (Covers).
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared")


def english():
    """O Strings.en, pelo Lune."""
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    code = f'local s = require("@lune/serde") local all = require("{os.path.relpath(os.path.join(SHARED, "Strings"), HERE)}") print(s.encode("json", all.en))'
    script = os.path.join(HERE, "_ingles.luau")
    with open(script, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        out = subprocess.run([lune, "run", script], capture_output=True, text=True, check=True, cwd=HERE).stdout
    finally:
        os.remove(script)
    return json.loads(out)


def convert(data, words):
    for text in data["texts"]:
        text["text"] = words.get(text.get("key"), text["text"])
    for closed in (data.get("closed") or {}).values():
        for text in closed["texts"]:
            text["text"] = words.get(text.get("key"), text["text"])
    at = {s["model"]: s for s in data["swaps"]}
    for swap in data["swaps"]:
        alphas = swap["alphas"]
        for label in [k for k in alphas if k.endswith("En")]:
            del alphas[label]  # (transparência 0 escrita na lista tiraria o brilho da noite: main.js, dye)
            alphas[label[:-2] + "Pt"] = 1.0
        if swap.get("covers"):
            sibling, labels = swap["covers"].split(":")
            at[swap["model"].rsplit("/", 1)[0] + "/" + sibling]["alphas"].update({label: 1.0 for label in labels.split(",")})
    return data


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("uso: ingles.py <mapa.json> <mapa_em_ingles.json>")
    with open(sys.argv[1], encoding="utf-8") as f:
        mapa = json.load(f)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(convert(mapa, english()), f, separators=(",", ":"))
