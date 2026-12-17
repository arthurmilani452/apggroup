#!/usr/bin/env python3
"""
Folha de fotos da prévia, no estilo do jogo (Task 36a): as fotos são as que vão para o dono, por isso a folha tem cara de
jogo e não de depuração.

    python3 avenida/tools/preview/sheet.py <pasta> <saida.jpg> [largura] [--rotulos "<imagem>=<texto>,..."]
        [--titulo "<texto>"] [--subtitulo "<texto>"] [--destaque] [--colunas <n>] [--nota "<título>|<linha>|..."] [--pdf]
    python3 avenida/tools/preview/sheet.py --album <saida.pdf> <folha.jpg> ... [--titulo "<texto>"] [--subtitulo "<texto>"]

- Fundo azul-marinho (#141A2E) em degradê, com um brilho suave das cores do jogo (amarelo #FFC83D, vermelho #E5484D,
  turquesa #2EE6D6); fontes Inter (Inter Display Black no título, Inter SemiBold nas legendas; DejaVu Sans Bold de reserva
  se não houver Inter, e erro se não houver nenhuma das duas).
- Cabeçalho com --titulo e --subtitulo; cada foto num cartão de cantos arredondados (18 px em 1800) com sombra, a legenda
  embaixo da foto (texto branco, número numa bolinha da cor do jogo); no rótulo, "Título|descrição" põe uma linha menor.
- --rotulos: só entram as imagens listadas, na ordem dada (a vírgula pode aparecer no texto; a imagem é o nome do arquivo
  sem o .png). Sem --rotulos, as da lista padrão (ORDER) que existirem, com o nome do arquivo de legenda.
- --destaque: a primeira foto ocupa duas colunas e duas linhas. --colunas: 3 por padrão. --nota: um cartão largo depois
  das fotos, com o título e uma linha por item. A última linha incompleta de fotos fica no meio.
- Rodapé "Avenida do Assalto · Fase 3" e a data. JPEG qualidade 93, 1800 px de largura por padrão; --pdf grava também
  <saida>.pdf (uma página, a mesma folha).
- --album: um PDF com uma capa (o título, o subtítulo e a lista das folhas, cada uma com a 1ª foto) e uma página por folha,
  na ordem dada. O título, o subtítulo e a caixa da 1ª foto de cada folha vêm do comentário que o sheet.py grava no JPEG.
"""
import datetime
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ORDER = ["spawn", "praca", "bases", "base_perto", "zona1", "calcada", "zona2", "praia", "zona3", "deserto", "zona4", "neon_rua",
         "zona5", "nobre", "obras", "aereo", "vulcao", "marcos", "topo_oeste", "casa1", "casa2", "casa3", "casa4", "portao", "cercas", "farm", "cofre", "bases_cima",
         "aberta", "portao_aberto"]

# as cores do jogo
AMARELO = (255, 200, 61)    # #FFC83D
VERMELHO = (229, 72, 77)    # #E5484D
TURQUESA = (46, 230, 214)   # #2EE6D6
MARINHO = (20, 26, 46)      # #141A2E
ACENTOS = [AMARELO, TURQUESA, VERMELHO]
BRANCO = (255, 255, 255)
CLARO = (204, 213, 240)     # subtítulo
APAGADO = (156, 168, 206)   # descrição e rodapé
CARTAO = (32, 41, 72)       # a legenda e a nota (um pouco mais claro que o fundo)
TOPO, BAIXO = (31, 40, 70), (14, 18, 34)  # o degradê do fundo, passando pelo MARINHO no meio

BASE = 1800        # as medidas abaixo são de uma folha de 1800 px (1x)
QUALIDADE = 93     # JPEG (>= 92)
DPI = 200          # o PDF: 1800 px viram 9 polegadas
RODAPE = "Avenida do Assalto · Fase 3"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro",
         "dezembro"]

FONTES = {
    "title": ["InterDisplay-Black.otf", "InterDisplay-ExtraBold.otf"],
    "badge": ["InterDisplay-ExtraBold.otf", "InterDisplay-Black.otf"],
    "label": ["Inter-SemiBold.otf"],
    "sub": ["Inter-Medium.otf", "Inter-SemiBold.otf"],
}
RESERVA = "DejaVuSans-Bold.ttf"


def find_fonts():
    """O arquivo de cada papel: Inter; sem Inter, DejaVu Sans Bold; sem nenhuma, erro (a folha sem acento não serve)."""
    out = {}
    for role, names in FONTES.items():
        for name in names + [RESERVA]:
            try:
                out[role] = ImageFont.truetype(name, 12).path
                break
            except OSError:
                continue
        else:
            raise RuntimeError("faltam as fontes da folha: Inter (pacote fonts-inter) e a reserva DejaVu Sans Bold")
    return out


def data_pt(day):
    return f"{day.day} de {MESES[day.month - 1]} de {day.year}"


def parse_rotulos(text):
    """"a=texto,b=outro texto": a vírgula só separa quando vem logo antes de um "<nome>=" (o texto pode ter vírgula)."""
    return dict(item.split("=", 1) for item in re.split(r",\s*(?=[\w.\-]+=)", text) if item)


# ---------------------------------------------------------------- desenho


class _Pen:
    """As fontes num tamanho já na escala da folha (s = largura / 1800)."""

    def __init__(self, fonts, s):
        self.fonts, self.s, self.cache = fonts, s, {}

    def __call__(self, role, size):
        key = (role, size)
        if key not in self.cache:
            self.cache[key] = ImageFont.truetype(self.fonts[role], max(8, round(size * self.s)))
        return self.cache[key]


def _px(v, s):
    return max(1, round(v * s))


def _wrap(font, text, width, max_lines):
    """Quebra o texto em linhas de até width px (no máximo max_lines; a última ganha "…" se sobrar texto)."""
    lines, cur = [], ""
    words = text.split()
    for i, word in enumerate(words):
        test = f"{cur} {word}".strip()
        if font.getlength(test) <= width or not cur:
            cur = test
            continue
        lines.append(cur)
        cur = word
        if len(lines) == max_lines:
            rest = " ".join(words[i:])
            last = lines[-1]
            while last and font.getlength(last + "…") > width:
                last = last[:-1].rstrip()
            lines[-1] = last + "…" if rest else last
            return lines
    if cur:
        lines.append(cur)
    return lines


def _wrap_even(font, text, width, max_lines):
    """Como _wrap, mas com as linhas do mesmo tamanho (sem uma palavra sozinha na última): a menor largura que ainda dá o
    mesmo número de linhas."""
    lines = _wrap(font, text, width, max_lines)
    if len(lines) < 2 or lines[-1].endswith("…"):
        return lines
    lo, hi = width / len(lines), width
    while hi - lo > 2:
        mid = (lo + hi) / 2
        if len(_wrap(font, text, mid, len(lines) + 1)) > len(lines):
            lo = mid
        else:
            hi = mid
    return _wrap(font, text, hi, max_lines)


def _line_h(font):
    return round(font.size * 1.28)


def _background(w, h, s, glow=0.10):
    """Degradê vertical azul-marinho com dois brilhos bem suaves (turquesa à esquerda, vermelho à direita) e um grão fino
    (o JPEG não faz degraus)."""
    t = np.linspace(0, 1, h)[:, None, None]
    top, mid, bot = (np.array(c, dtype=np.float32) for c in (TOPO, MARINHO, BAIXO))
    grad = np.where(t < 0.5, top + (mid - top) * (t / 0.5), mid + (bot - mid) * ((t - 0.5) / 0.5))
    img = np.broadcast_to(grad, (h, w, 3)).astype(np.float32).copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for cx, cy, r, cor, k in ((0.0, 0.0, 900, TURQUESA, glow), (w, 0.0, 1000, VERMELHO, glow * 0.7)):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (r * s)
        a = (np.clip(1 - d, 0, 1) ** 2)[..., None] * k
        img = img * (1 - a) + np.array(cor, dtype=np.float32) * a
    img += np.random.default_rng(36).uniform(-1.2, 1.2, (h, w, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def _rounded_mask(size, radius, corners=(True, True, True, True), ss=4):
    w, h = size
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius * ss, fill=255, corners=corners)
    return m.resize((w, h), Image.LANCZOS)


def _blob(img, box, cor, radius=None, ss=4):
    """Uma forma de borda lisa colada na cor: elipse (sem radius) ou retângulo arredondado."""
    x0, y0, x1, y1 = (round(v) for v in box)
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    m = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(m)
    if radius is None:
        d.ellipse((0, 0, w * ss - 1, h * ss - 1), fill=255)
    else:
        d.rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius * ss, fill=255)
    img.paste(Image.new("RGB", (w, h), cor), (x0, y0), m.resize((w, h), Image.LANCZOS))


def _shadows(img, boxes, radius, s):
    """A sombra macia de todos os cartões de uma vez (deslocada para baixo)."""
    mask = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(mask)
    off = _px(10, s)
    for x0, y0, x1, y1 in boxes:
        d.rounded_rectangle((x0 + _px(2, s), y0 + off, x1 - _px(2, s), y1 + off), radius, fill=170)
    mask = mask.filter(ImageFilter.GaussianBlur(_px(14, s)))
    return Image.composite(Image.new("RGB", img.size, (4, 6, 14)), img, mask)


def _cover(im, size):
    """Redimensiona cobrindo a caixa inteira e corta o que sobra no meio (sem esticar)."""
    w, h = size
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def _card(img, box, cap_h, picture, radius):
    """Um cartão: a foto em cima (cantos de cima arredondados) e a faixa da legenda embaixo."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    img.paste(Image.new("RGB", (w, h), CARTAO), (x0, y0), _rounded_mask((w, h), radius))
    ph = h - cap_h
    img.paste(_cover(picture, (w, ph)), (x0, y0), _rounded_mask((w, ph), radius, (True, True, False, False)))
    return [x0, y0, x1, y0 + ph], [x0, y0 + ph, x1, y1]


def _badge(img, pen, cx, cy, n, cor, s):
    r = _px(20, s)
    _blob(img, (cx - r, cy - r, cx + r, cy + r), cor)
    font = pen("badge", 22 if n < 10 else 19)
    ImageDraw.Draw(img).text((cx, cy + _px(1, s)), str(n), font=font, fill=BRANCO if cor == VERMELHO else MARINHO, anchor="mm")


def _tribar(img, x, y, s, w=46, h=9, gap=8):
    for i, cor in enumerate((AMARELO, VERMELHO, TURQUESA)):
        x0 = x + i * _px(w + gap, s)
        _blob(img, (x0, y, x0 + _px(w, s), y + _px(h, s)), cor, _px(h, s) / 2)


def _text_block(draw, x, y, lines, font, fill):
    """Escreve as linhas a partir de (x, y) e devolve a caixa do que foi escrito."""
    lh = _line_h(font)
    box = None
    for i, line in enumerate(lines):
        b = draw.textbbox((x, y + i * lh), line, font=font)
        draw.text((x, y + i * lh), line, font=font, fill=fill)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return [int(v) for v in box] if box else None


def _header(img, pen, s, width, margin, title, subtitle):
    """Título e subtítulo; devolve (y onde as fotos começam, caixa do título, caixa do subtítulo)."""
    if not title and not subtitle:
        return margin, None, None
    y = _px(54, s)
    _tribar(img, margin, y, s)
    draw = ImageDraw.Draw(img)
    y += _px(30, s)
    inner = width - 2 * margin
    title_box = subtitle_box = None
    if title:
        f = pen("title", 64)
        lines = _wrap(f, title, inner, 2)
        title_box = _text_block(draw, margin, y, lines, f, BRANCO)
        y += _line_h(f) * len(lines) + _px(10, s)
    if subtitle:
        f = pen("sub", 30)
        lines = _wrap(f, subtitle, inner, 3)
        subtitle_box = _text_block(draw, margin + _px(2, s), y, lines, f, CLARO)
        y += _line_h(f) * len(lines)
    return y + _px(42, s), title_box, subtitle_box


def _footer(img, pen, s, width, margin, y, date, brand=RODAPE):
    draw = ImageDraw.Draw(img)
    draw.line((margin, y, width - margin, y), fill=(58, 68, 104), width=_px(2, s))
    f = pen("label", 22)
    ty = y + _px(22, s)
    for i, cor in enumerate(ACENTOS):  # três bolinhas das cores do jogo antes do nome
        cx = margin + _px(6 + i * 18, s)
        r = _px(5, s)
        _blob(img, (cx - r, ty + f.size // 2 - r + _px(2, s), cx + r, ty + f.size // 2 + r + _px(2, s)), cor)
    left = margin + _px(62, s)
    draw.text((left, ty), brand, font=f, fill=APAGADO)
    when = data_pt(date)
    draw.text((width - margin, ty), when, font=f, fill=APAGADO, anchor="ra")
    bottom = ty + _line_h(f)
    return [margin, y, width - margin, bottom], [brand, when], bottom


def _grid(n, cols, hero):
    """(linha, coluna, linhas, colunas) de cada foto; o destaque ocupa 2 x 2 no canto de cima, à esquerda."""
    cells, used = [], set()
    if hero and n and cols >= 2:
        cells.append((0, 0, 2, 2))
        used = {(0, 0), (0, 1), (1, 0), (1, 1)}
    r = c = 0
    while len(cells) < n:
        if (r, c) not in used:
            cells.append((r, c, 1, 1))
        c += 1
        if c == cols:
            r, c = r + 1, 0
    return cells


def _caption_layout(pen, s, text, width):
    """As linhas do rótulo e da descrição ("Título|descrição") numa legenda de largura width."""
    title, _, desc = text.partition("|")
    room = width - _px(20 + 40 + 16 + 20, s)  # margem, bolinha, espaço, margem
    lines = _wrap_even(pen("label", 27), title.strip(), room, 3)
    dlines = _wrap_even(pen("sub", 22), desc.strip(), room, 4) if desc.strip() else []
    return lines, dlines


def _caption_h(pen, s, lines, dlines):
    h = _line_h(pen("label", 27)) * len(lines)
    if dlines:
        h += _px(6, s) + _line_h(pen("sub", 22)) * len(dlines)
    return h


def _draw_caption(img, draw, pen, s, box, lines, dlines, n, cor):
    x0, y0, x1, y1 = box
    block = _caption_h(pen, s, lines, dlines)
    y = y0 + (y1 - y0 - block) // 2
    f = pen("label", 27)
    _badge(img, pen, x0 + _px(20 + 20, s), y + _line_h(f) // 2, n, cor, s)
    tx = x0 + _px(20 + 40 + 16, s)
    _text_block(draw, tx, y, lines, f, BRANCO)
    if dlines:
        _text_block(draw, tx, y + _line_h(f) * len(lines) + _px(6, s), dlines, pen("sub", 22), APAGADO)


def _note_layout(pen, s, note, width):
    title, *items = [p.strip() for p in note.split("|")]
    room = width - _px(2 * 36 + 28, s)
    lines = [_wrap(pen("sub", 26), item, room, 4) for item in items if item]
    h = _px(32, s) + _line_h(pen("title", 34)) + _px(10, s)
    h += sum(_line_h(pen("sub", 26)) * len(ls) + _px(8, s) for ls in lines) + _px(26, s)
    return title, lines, h


def _draw_note(img, draw, pen, s, box, title, lines, radius):
    x0, y0, x1, y1 = box
    img.paste(Image.new("RGB", (x1 - x0, y1 - y0), CARTAO), (x0, y0), _rounded_mask((x1 - x0, y1 - y0), radius))
    _blob(img, (x0, y0 + radius, x0 + _px(6, s), y1 - radius), AMARELO, _px(3, s))
    y = y0 + _px(32, s)
    ft = pen("title", 34)
    draw.text((x0 + _px(36, s), y), title, font=ft, fill=AMARELO)
    y += _line_h(ft) + _px(10, s)
    f = pen("sub", 26)
    for i, ls in enumerate(lines):
        r = _px(6, s)
        cy = y + _line_h(f) // 2 + _px(1, s)
        cx = x0 + _px(36 + 6, s)
        _blob(img, (cx - r, cy - r, cx + r, cy + r), ACENTOS[i % 3])
        _text_block(draw, x0 + _px(36 + 28, s), y, ls, f, BRANCO)
        y += _line_h(f) * len(ls) + _px(8, s)


def sheet(folder, out, width=BASE, cols=3, labels=None, title=None, subtitle=None, hero=False, pdf=False, note=None,
          date=None):
    """Monta a folha e grava out (JPEG) e, com pdf, <out>.pdf. Devolve onde ficou cada coisa (para os testes e o álbum)."""
    order = list(labels) if labels else ORDER
    names = [n for n in order if os.path.exists(os.path.join(folder, f"{n}.png"))]
    texts = {n: (labels or {}).get(n, n) for n in names}
    date = date or datetime.date.today()
    s = width / BASE
    fonts = find_fonts()
    pen = _Pen(fonts, s)
    margin, gap, radius = _px(56, s), _px(32, s), _px(18, s)
    cw = (width - 2 * margin - gap * (cols - 1)) // cols
    ih = cw * 9 // 16
    cells = _grid(len(names), cols, hero)

    # a legenda tem a mesma altura em todos os cartões (a maior)
    caps = {}
    for (r, c, nr, nc), name in zip(cells, names):
        caps[name] = _caption_layout(pen, s, texts[name], cw * nc + gap * (nc - 1))
    cap_h = max([_caption_h(pen, s, *v) for v in caps.values()] or [0]) + _px(2 * 18, s)
    note_parts = _note_layout(pen, s, note, width - 2 * margin) if note else None

    # altura: mede o cabeçalho num rascunho
    top, _, _ = _header(Image.new("RGB", (width, 400)), pen, s, width, margin, title, subtitle)
    rows = max([r + nr for r, c, nr, nc in cells] or [0])
    pitch = ih + cap_h + gap
    grid_bottom = top + rows * pitch - gap if rows else top
    y = grid_bottom + (gap + note_parts[2] if note else 0)
    f = pen("label", 22)
    height = y + _px(44, s) + _px(22, s) + _line_h(f) + _px(46, s)

    img = _background(width, height, s)
    draw = ImageDraw.Draw(img)
    top, title_box, subtitle_box = _header(img, pen, s, width, margin, title, subtitle)

    # onde fica cada cartão (a última linha incompleta, sem o destaque, vai para o meio)
    boxes = []
    last = rows - 1
    in_last = [cell for cell in cells if cell[0] == last]
    shift = 0
    if in_last and all(nr == 1 and nc == 1 for _, _, nr, nc in in_last) and not any(
            r <= last < r + nr for r, c, nr, nc in cells if nr > 1):
        shift = (cols - len(in_last)) * (cw + gap) // 2
    for r, c, nr, nc in cells:
        x0 = margin + c * (cw + gap) + (shift if r == last else 0)
        y0 = top + r * pitch
        boxes.append((x0, y0, x0 + cw * nc + gap * (nc - 1), y0 + pitch * nr - gap))
    note_box = None
    if note:
        note_box = [margin, grid_bottom + gap, width - margin, grid_bottom + gap + note_parts[2]]
    img = _shadows(img, boxes + ([note_box] if note_box else []), radius, s)
    draw = ImageDraw.Draw(img)

    cards = []
    for k, (name, box) in enumerate(zip(names, boxes)):
        with Image.open(os.path.join(folder, f"{name}.png")) as im:
            picture = im.convert("RGB")
        pic_box, cap_box = _card(img, box, cap_h, picture, radius)
        _draw_caption(img, draw, pen, s, cap_box, *caps[name], k + 1, ACENTOS[k % 3])
        cards.append({"name": name, "image": pic_box, "caption": cap_box, "lines": caps[name][0]})
    if note:
        _draw_note(img, draw, pen, s, note_box, note_parts[0], note_parts[1], radius)
    footer_box, footer, _ = _footer(img, pen, s, width, margin, y + _px(44, s), date)

    info = {"titulo": title or os.path.splitext(os.path.basename(out))[0], "subtitulo": subtitle or "",
            "capa": cards[0]["image"] if cards else None}
    img.save(out, "JPEG", quality=QUALIDADE, optimize=True, comment=json.dumps(info))
    pdf_path = None
    if pdf:
        pdf_path = os.path.splitext(out)[0] + ".pdf"
        img.save(pdf_path, "PDF", resolution=DPI, quality=QUALIDADE, title=info["titulo"], author="Avenida do Assalto")
    print(f"{out}: {len(names)} imagens, {img.size[0]} x {img.size[1]}" + (f" (+ {pdf_path})" if pdf_path else ""))
    return {"size": img.size, "fonts": fonts, "radius": radius, "gap": gap, "title_box": title_box,
            "subtitle_box": subtitle_box, "cards": cards, "note_box": note_box, "footer_box": footer_box,
            "footer": footer, "pdf": pdf_path}


# ---------------------------------------------------------------- álbum


def sheet_info(path):
    """O título, o subtítulo e a caixa da 1ª foto que o sheet() gravou no comentário do JPEG."""
    with Image.open(path) as im:
        raw = im.info.get("comment")
    try:
        info = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    except (TypeError, ValueError, AttributeError):
        info = {}
    base = os.path.splitext(os.path.basename(path))[0]
    return {"titulo": info.get("titulo") or base, "subtitulo": info.get("subtitulo") or "", "capa": info.get("capa")}


def _cover_page(sheets, width, title, subtitle, date):
    s = width / BASE
    pen = _Pen(find_fonts(), s)
    margin = _px(90, s)
    infos = [sheet_info(p) for p in sheets]
    tw, th = _px(400, s), _px(225, s)
    row = th + _px(46, s)
    head = _px(640, s) if subtitle else _px(560, s)
    height = head + len(infos) * row + _px(220, s)
    img = _background(width, height, s, glow=0.22)
    draw = ImageDraw.Draw(img)

    y = _px(110, s)
    _tribar(img, margin, y, s, w=70, h=12, gap=10)
    y += _px(56, s)
    kicker = "ÁLBUM DE FOTOS"
    fk = pen("badge", 24)
    kw = fk.getlength(kicker) + _px(44, s)
    _blob(img, (margin, y, margin + kw, y + _px(48, s)), AMARELO, _px(24, s))
    draw.text((margin + kw / 2, y + _px(25, s)), kicker, font=fk, fill=MARINHO, anchor="mm")
    y += _px(78, s)
    ft = pen("title", 124)
    lines = _wrap(ft, title, width - 2 * margin, 2)
    _text_block(draw, margin - _px(4, s), y, lines, ft, BRANCO)
    y += _line_h(ft) * len(lines) + _px(8, s)
    if subtitle:
        fs = pen("sub", 44)
        _text_block(draw, margin, y, _wrap(fs, subtitle, width - 2 * margin, 2), fs, TURQUESA)
        y += _line_h(fs) + _px(14, s)
    fd = pen("label", 28)
    draw.text((margin, y), data_pt(date), font=fd, fill=APAGADO)
    y = head - _px(70, s)
    fh = pen("badge", 30)
    draw.text((margin, y), "Nesta edição", font=fh, fill=AMARELO)
    y += _px(64, s)

    # a lista: a 1ª foto de cada folha, o número, o título e o subtítulo
    boxes = [(margin, y + i * row, margin + tw, y + i * row + th) for i in range(len(infos))]
    img = _shadows(img, boxes, _px(18, s), s)
    draw = ImageDraw.Draw(img)
    for i, (path, info, box) in enumerate(zip(sheets, infos, boxes)):
        with Image.open(path) as im:
            pic = im.convert("RGB").crop(tuple(info["capa"])) if info["capa"] else im.convert("RGB")
        img.paste(_cover(pic, (tw, th)), box[:2], _rounded_mask((tw, th), _px(18, s)))
        x = box[2] + _px(44, s)
        fn = pen("title", 58)
        draw.text((x, box[1] + _px(6, s)), f"{i + 1:02d}", font=fn, fill=ACENTOS[i % 3])
        x2 = x + _px(110, s)
        f1 = pen("title", 44)
        room = width - margin - x2
        t1 = _wrap(f1, info["titulo"], room, 1)
        _text_block(draw, x2, box[1] + _px(4, s), t1, f1, BRANCO)
        f2 = pen("sub", 26)
        _text_block(draw, x2, box[1] + _px(4, s) + _line_h(f1) + _px(6, s), _wrap(f2, info["subtitulo"], room, 3), f2, CLARO)
        fp = pen("label", 22)
        draw.text((x2, box[3] - _line_h(fp) + _px(4, s)), f"página {i + 2}", font=fp, fill=APAGADO)
    _footer(img, pen, s, width, margin, height - _px(130, s), date)
    return img, [info["titulo"] for info in infos]


def album(out, sheets, title="Avenida do Assalto", subtitle=None, date=None):
    """PDF com a capa e uma página por folha (a mesma imagem do JPEG), na ordem dada."""
    date = date or datetime.date.today()
    pages = []
    for path in sheets:
        with Image.open(path) as im:
            pages.append(im.convert("RGB"))
    width = pages[0].width if pages else BASE
    cover, entries = _cover_page(sheets, width, title, subtitle, date)
    cover.save(out, "PDF", resolution=DPI * width / BASE, quality=QUALIDADE, save_all=True, append_images=pages,
               title=f"{title}: álbum de fotos", author="Avenida do Assalto")
    print(f"{out}: capa + {len(pages)} folhas")
    return {"entries": entries, "pages": 1 + len(pages)}


# ---------------------------------------------------------------- linha de comando


def _take(argv, flag, has_value=True):
    if flag not in argv:
        return argv, None
    i = argv.index(flag)
    if not has_value:
        return argv[:i] + argv[i + 1:], True
    if i + 1 >= len(argv):
        sys.exit(f"{flag} pede um valor")
    return argv[:i] + argv[i + 2:], argv[i + 1]


def main(argv):
    argv, title = _take(argv, "--titulo")
    argv, subtitle = _take(argv, "--subtitulo")
    argv, album_out = _take(argv, "--album")
    if album_out:
        if not argv:
            sys.exit("uso: sheet.py --album <saida.pdf> <folha.jpg> ... [--titulo <texto>] [--subtitulo <texto>]")
        album(album_out, argv, title=title or "Avenida do Assalto", subtitle=subtitle)
        return
    argv, rotulos = _take(argv, "--rotulos")
    argv, note = _take(argv, "--nota")
    argv, cols = _take(argv, "--colunas")
    argv, hero = _take(argv, "--destaque", has_value=False)
    argv, pdf = _take(argv, "--pdf", has_value=False)
    if len(argv) < 2:
        sys.exit("uso: sheet.py <pasta> <saida.jpg> [largura] [--rotulos <imagem>=<texto>,...] [--titulo <texto>] "
                 "[--subtitulo <texto>] [--destaque] [--colunas <n>] [--nota <título>|<linha>|...] [--pdf]")
    sheet(argv[0], argv[1], int(argv[2]) if len(argv) > 2 else BASE, cols=int(cols) if cols else 3,
          labels=parse_rotulos(rotulos) if rotulos else None, title=title, subtitle=subtitle, hero=bool(hero),
          pdf=bool(pdf), note=note)


if __name__ == "__main__":
    main(sys.argv[1:])
