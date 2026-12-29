#!/usr/bin/env python3
"""
As fotos dos quatro painéis de líderes, com gente INVENTADA (nunca jogador de verdade): a tela é a do jogo (StarterPlayerScripts/RankingBoards rodando no
telas.luau, tirada pelo lideres.luau), desenhada aqui num navegador, e entra na cena da prévia no lugar da peça Screen.

    python3 avenida/tools/preview/lideres.py telas <pasta> [pt|en] [cheio|poucos|vazio|carregando] [segundos]   # só as quatro telas, em PNG
    python3 avenida/tools/preview/lideres.py cena <m.json> <saida.json> <pasta das telas> [pt|en]               # a cena da prévia com as telas e o boneco

Os retratos são carinhas desenhadas aqui. Não é o desenho do Roblox: a letra e a quebra de linha são uma aproximação.
"""
import base64
import html
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(AVENIDA)
FONTS = {"LuckiestGuy": os.path.join(AVENIDA, "art", "blender", "fontes", "LuckiestGuy-Regular.ttf")}
FREDOKA = os.environ.get("FREDOKA", "")  # a FredokaOne não está no repositório: aponte o arquivo dela, ou sai com a Sniglet, que é parecida
FONTS["FredokaOne"] = FREDOKA or os.path.join(AVENIDA, "art", "blender", "fontes", "Sniglet-ExtraBold.ttf")
W, H, SCALE = 930, 720, 2


def data_uri(path, kind):
    with open(path, "rb") as f:
        return f"data:{kind};base64," + base64.b64encode(f.read()).decode()


def mug(seed):
    """Uma carinha inventada, de desenho."""
    n = int(seed) * 7919 % 9973
    skin = ("#F2B98B", "#C98A5C", "#8A5A3C", "#FFD166", "#F6CBA5", "#7FC8F8")[n % 6]
    hair = ("#3A2A20", "#E2463C", "#2FA8E8", "#F3EEE2", "#7B4DDB", "#1F2233", "#FF8A2B")[n % 7]
    kind, happy = n % 4, n % 3
    top = {
        0: f'<path d="M22 46Q20 12 50 12T78 46Q66 30 50 32T22 46Z" fill="{hair}"/>',
        1: f'<path d="M18 40Q20 14 50 14T82 40L90 44Q92 50 84 49L20 46Z" fill="{hair}"/>',
        2: f'<circle cx="28" cy="26" r="13" fill="{hair}"/><circle cx="50" cy="19" r="15" fill="{hair}"/><circle cx="72" cy="26" r="13" fill="{hair}"/>',
        3: f'<path d="M20 44L26 12L40 26L50 8L60 26L74 12L80 44Q50 26 20 44Z" fill="{hair}"/>',
    }[kind]
    mouth = ('<path d="M38 66Q50 78 62 66Z" fill="#fff" stroke="#2b1d18" stroke-width="3"/>', '<path d="M38 68Q50 76 62 68" fill="none" stroke="#2b1d18" stroke-width="4"/>', '<rect x="40" y="67" width="20" height="4" rx="2" fill="#2b1d18"/>')[happy]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M10 100Q14 82 50 82T90 100Z" fill="{hair}"/><rect x="22" y="22" width="56" height="62" rx="24" fill="{skin}"/>'
            f'<ellipse cx="39" cy="50" rx="5" ry="7" fill="#1f1a24"/><ellipse cx="61" cy="50" rx="5" ry="7" fill="#1f1a24"/>{mouth}{top}</svg>')


def node_html(n, faces, clip=False):
    c = n["class"]
    if n.get("visible") is False:
        if n.get("name") == "Face":
            faces.pop(0)
        for k in n.get("children", []):
            skip(k, faces)
        return ""
    style, extra = [], ""
    pos, size = n.get("pos", [0, 0, 0, 0]), n.get("size", [0, 0, 0, 0])
    if c == "SurfaceGui":
        pos, size = [0, 0, 0, 0], [1, 0, 1, 0]
    ax, ay = n.get("anchor", [0, 0])
    style.append(f"left:calc({pos[0] * 100}% + {pos[1]}px);top:calc({pos[2] * 100}% + {pos[3]}px);width:calc({size[0] * 100}% + {size[1]}px);height:calc({size[2] * 100}% + {size[3]}px)")
    turn = n.get("rot", 0) if c != "UIGradient" else 0
    style.append(f"transform:translate({-ax * 100}%,{-ay * 100}%) rotate({turn}deg);z-index:{n.get('z', 1)}")
    bg = n.get("bg") if n.get("bgT", 1) < 1 else None
    stroke = level = 0
    for k in n.get("children", []):
        if k["class"] == "UICorner":
            r = k["r"]
            style.append(f"border-radius:{'50%' if r[0] >= 0.5 else (f'{r[0] * 100}%' if r[0] else str(r[1]) + 'px')}")
        elif k["class"] == "UIStroke" and k.get("w", 0) > 0:
            if c == "TextLabel":
                stroke = k["w"]
                extra += f"-webkit-text-stroke:{stroke * 2}px #{k['color']};paint-order:stroke fill;"
            else:
                style.append(f"box-shadow:0 0 0 {k['w']}px #{k['color']}")
        elif k["class"] == "UIPadding":
            level = k.get("level", 0)
    grad = next((k for k in n.get("children", []) if k["class"] == "UIGradient"), None)
    if bg:
        op = 1 - n.get("bgT", 0)
        rgb = [int(bg[i:i + 2], 16) for i in (0, 2, 4)]
        if grad:
            stops = []
            for t, col in grad["colors"]:
                g = [int(col[i:i + 2], 16) * v // 255 for i, v in zip((0, 2, 4), rgb)]
                stops.append(f"rgba({g[0]},{g[1]},{g[2]},{op}) {t * 100}%")
            style.append(f"background:linear-gradient({grad.get('rot', 0) + 90}deg,{','.join(stops)})")
        else:
            style.append(f"background:rgba({rgb[0]},{rgb[1]},{rgb[2]},{op})")
    inner = ""
    if c == "TextLabel" and n.get("text"):
        align = {"Left": "flex-start", "Right": "flex-end"}.get(n.get("ax"), "center")
        inner = (f'<div class="t" data-level="{level}" style="justify-content:{align};text-align:{str(n.get("ax", "Center")).lower()};color:#{n["color"]};font-family:{n["font"]};{extra}"><span>{html.escape(n["text"])}</span></div>')
    if c == "ImageLabel":
        if n.get("name") == "Face":
            who = faces.pop(0)
            if who:
                inner = f'<img src="data:image/svg+xml;base64,{base64.b64encode(mug(who).encode()).decode()}" style="width:100%;height:100%;border-radius:inherit">'
        elif n.get("image"):
            path = os.path.join(AVENIDA, "art", "icons", n["image"] + ".png")
            if os.path.exists(path):
                uri = data_uri(path, "image/png")
                tint = n.get("imageC", "ffffff")
                inner = f'<img src="{uri}" style="width:100%;height:100%;object-fit:contain">'
                if tint != "ffffff":
                    inner = f'<div style="width:100%;height:100%;isolation:isolate;position:relative"><img src="{uri}" style="width:100%;height:100%;object-fit:contain"><div style="position:absolute;inset:0;background:#{tint};mix-blend-mode:multiply;-webkit-mask:url({uri}) center/contain no-repeat"></div></div>'
    kids = "".join(node_html(k, faces) for k in n.get("children", []) if not k["class"].startswith("UI"))
    return f'<div class="n" style="{";".join(style)}">{inner}{kids}</div>'


def skip(n, faces):
    if n.get("name") == "Face":
        faces.pop(0)
    for k in n.get("children", []):
        skip(k, faces)


FIT = """
for (const box of document.querySelectorAll('.t')) {
  const w = box.parentElement.offsetWidth, h = box.parentElement.offsetHeight, span = box.firstChild, text = span.textContent, face = getComputedStyle(box).fontFamily;
  const ctx = document.createElement('canvas').getContext('2d');
  const fits = (s) => { ctx.font = s + 'px ' + face; const m = ctx.measureText('A'), line = m.fontBoundingBoxAscent + m.fontBoundingBoxDescent; let rows = 1, x = 0;
    for (const word of text.split(' ')) { const long = ctx.measureText(word).width; if (long > w) return false; const gap = ctx.measureText(' ').width; if (x && x + gap + long > w) { rows += 1; x = long; } else x += (x ? gap : 0) + long; }
    return rows * line <= h ? line : false; };
  let lo = 1, hi = 100; for (let i = 0; i < 12; i++) { const mid = (lo + hi) / 2; if (fits(mid)) lo = mid; else hi = mid; }
  box.style.fontSize = lo + 'px'; box.style.lineHeight = fits(lo) + 'px'; box.style.paddingTop = (box.dataset.level * h) + 'px'; box.style.marginBottom = (-box.dataset.level * h) + 'px';
}
"""


def page(tree, faces):
    fonts = "".join(f'@font-face{{font-family:{k};src:url({data_uri(v, "font/ttf")})}}' for k, v in FONTS.items())
    return (f'<html><meta charset="utf-8"><style>{fonts}*{{box-sizing:border-box;margin:0}}body{{width:{W}px;height:{H}px;position:relative;overflow:hidden;background:#000}}'
            '.n{position:absolute}.t{position:absolute;inset:0;display:flex;align-items:center}</style>'
            f'<body>{node_html(tree, faces)}<script>document.fonts.ready.then(()=>{{{FIT};document.title="ok"}})</script></body></html>')


def screens(folder, lang="pt", mode="cheio", when=None):
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, "tela.json")
    lune = os.path.expanduser("~/.local/bin/lune")
    subprocess.run([lune, "run", "avenida/tools/preview/lideres", os.path.abspath(out), lang, mode] + ([str(when)] if when else []), cwd=ROOT, check=True)
    with open(out, encoding="utf-8") as f:
        data = json.load(f)
    shots = []
    for name, tree in data.items():
        if name.startswith("Board_"):
            path = os.path.join(folder, name + ".html")
            with open(path, "w", encoding="utf-8") as f:
                f.write(page(tree["tree"], tree["faces"]))
            shots.append((path, os.path.join(folder, name + ".png")))
    js = os.path.join(folder, "foto.cjs")
    with open(js, "w", encoding="utf-8") as f:
        f.write("const{chromium}=require(process.argv[2]);(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:%d,height:%d},deviceScaleFactor:%d});"
                "for(const[a,c]of JSON.parse(process.argv[3])){await p.goto('file://'+a);await p.waitForFunction(()=>document.title==='ok');await p.screenshot({path:c})}await b.close()})()" % (W, H, SCALE))
    where = subprocess.run(["node", "-e", "console.log(require.resolve('playwright'))"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["node", js, where, json.dumps([[os.path.abspath(a), os.path.abspath(c)] for a, c in shots])], check=True)
    return [c for _, c in shots]


def scene(source, target, folder, lang="pt"):
    """A cena da prévia com as quatro telas (as figuras de `folder`) e o boneco do primeiro lugar em cima do painel dos ricos."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import ranking
    with open(source, encoding="utf-8") as f:
        data = json.load(f)
    data["texts"] = [t for t in data["texts"] if t.get("key") != "RANKING_LOADING"]
    w, h, y, z = ranking.SCREEN
    for name, (x, bz, ry) in ranking.places().items():
        r = math.radians(ry)
        front, right = (-math.sin(r), -math.cos(r)), (-math.cos(r), math.sin(r))
        d = -z + 0.1 + 0.02
        data["texts"].append(dict(c=[x + front[0] * d, ranking.FLOOR + y, bz + front[1] * d], u=[right[0], 0, right[1]], v=[0, 1, 0], w=w, h=h, text="", color=0, key=None, layer=1,
                                  img=data_uri(os.path.join(folder, name + ".png"), "image/png")))
        if name == "Board_Now":
            doll(data, x, bz, r, ranking.FLOOR + ranking.STATUE_Y)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(data, f)


def doll(data, x, z, r, foot):
    """O primeiro lugar, posado: um boneco simples com a coroa do modelo, na altura do Config.Ranking.Statue."""
    k, c, s = 7 / 5.2, math.cos(r), math.sin(r)
    tint = lambda t: (t[0] << 16) + (t[1] << 8) + t[2]  # noqa: E731

    def piece(form, dx, dy, dz, sx, sy, sz, color, up=False):
        m = [0.0, -c, s, 1.0, 0.0, 0.0, 0.0, s, c] if up else [c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c]
        dx, dy, dz = dx * k, dy * k, dz * k
        data["parts"].append([form, x + dx * c + dz * s, foot + dy, z - dx * s + dz * c, *m, sx * k, sy * k, sz * k, tint(color), "SmoothPlastic", 0.0, 0])

    skin, shirt, pants, shoe, gold = (224, 172, 128), (58, 110, 230), (44, 48, 78), (245, 245, 250), (255, 200, 61)
    piece(2, 0, 0.15, 0, 0.3, 2.6, 2.6, gold, up=True)
    for side in (-1, 1):
        piece(1, side * 0.52, 0.62, -0.08, 0.95, 0.44, 1.15, shoe)
        piece(1, side * 0.52, 1.62, 0, 0.92, 1.6, 0.95, pants)
        piece(1, side * 1.48, 3.75, 0, 0.88, 1.05, 0.92, shirt)
        piece(1, side * 1.48, 2.85, 0, 0.8, 0.8, 0.84, skin)
        piece(0, side * 0.24, 5.02, -0.56, 0.17, 0.17, 0.17, (30, 30, 40))
    piece(1, 0, 3.35, 0, 2.0, 1.9, 1.0, shirt)
    piece(2, 0, 4.92, 0, 1.2, 1.2, 1.2, skin, up=True)
    data["swaps"].append(dict(name="Coroa", model="Workspace/Map/Ranking/Statue/Crown", pos=[x, foot + 5.4 * k, z], yaw=math.degrees(r), scale=1.15 * k, colors={}, alphas={}))


if __name__ == "__main__":
    if sys.argv[1] == "telas":
        print("\n".join(screens(sys.argv[2], *sys.argv[3:5], *([float(sys.argv[5])] if len(sys.argv) > 5 else []))))
    else:
        scene(*sys.argv[2:])
