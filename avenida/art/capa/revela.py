"""
A revelação das fotos da capa: o Cycles grava a luz inteira (sem cortar nada) e daqui sai o PNG, com o clarão macio em volta do que está
aceso, a curva que segura o claro sem virar mancha branca (a cor fica) e um acerto leve de cor. A luz crua fica guardada em
CAPA_TMP/cruas/<nome>.npy, então dá para mudar a revelação sem renderizar de novo:

    python3 revela.py CAPA_TMP/cruas/capa_fuga_pt.npy saida.png exposicao=1.1 sat=1.1
"""
import os
import sys

import numpy as np
from PIL import Image

TMP = os.environ.setdefault("CAPA_TMP", "/tmp")
CRUAS = os.path.join(TMP, "cruas")
LUMA = np.array((0.2126, 0.7152, 0.0722), np.float32)


# ---------------------------------------------------------------------------------------------------------------------
# da luz para o PNG
# ---------------------------------------------------------------------------------------------------------------------

def _encolhe(a):
    """Metade do tamanho, com a média de 2 x 2 e um borrão curto."""
    h, w = a.shape[:2]
    a = a[:h - h % 2, :w - w % 2]
    a = (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
    for eixo in (0, 1):
        p = np.pad(a, [(1, 1) if e == eixo else (0, 0) for e in range(3)], mode="edge")
        n = p.shape[eixo]
        a = 0.25 * np.take(p, range(0, n - 2), eixo) + 0.5 * np.take(p, range(1, n - 1), eixo) + 0.25 * np.take(p, range(2, n), eixo)
    return a


def _estica(a, tam):
    return np.stack([np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize(tam, Image.BICUBIC)) for k in range(3)], axis=-1)


def clarao(a, corte=0.95, macio=0.5, pesos=(0.30, 0.26, 0.20, 0.14, 0.10)):
    """A luz que passa do corte, espalhada em vários tamanhos: a lente de uma câmera, não um brilho colado."""
    pico = a.max(axis=-1, keepdims=True)
    passa = np.clip((pico - corte + macio) / (2 * macio), 0, 1) ** 2 * macio + np.maximum(0, pico - corte - macio)
    q = np.minimum(a, 12.0) * np.minimum(1.0, passa / np.maximum(pico, 1e-5))
    soma, tam = np.zeros_like(a), (a.shape[1], a.shape[0])
    for p in pesos:
        q = _encolhe(q)
        soma += p * _estica(q, tam)
        if min(q.shape[:2]) < 8:
            break
    return np.maximum(soma, 0)


def curva(a, ombro=0.62, desbota=0.10, pe=0.03):
    """O claro sobe até quase 1 sem estourar e sem perder a cor (a ideia da curva neutra da Khronos, com o ombro mais comprido)."""
    x = a.min(axis=-1, keepdims=True)
    a = a - np.where(x < 2 * pe, x - x * x / (4 * pe), pe)
    pico = a.max(axis=-1, keepdims=True)
    d = 1 - ombro
    novo = np.where(pico < ombro, pico, 1 - d * d / np.maximum(pico + d - ombro, 1e-6))
    b = a * novo / np.maximum(pico, 1e-6)
    g = 1 - 1 / (desbota * (pico - novo) + 1)
    return b * (1 - g) + novo * g


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-8) ** (1 / 2.4) - 0.055)


def revela(a, caminho=None, exposicao=0.94, brilho=0.9, corte=1.1, sat=1.14, contraste=1.18, meio=0.42, vinheta=0.16, sombra=(1.0, 1.0, 1.0),
           luz=(1.0, 1.0, 1.0), tamanho=None, nitidez=0.35, centro=(0.5, 0.5), grao=0.004):
    """a: a luz (altura, largura, 3). exposicao: o quanto de luz; brilho: o clarão; sat, contraste (em volta do cinza `meio`): o acerto de cor; vinheta: o
    escuro dos cantos; sombra e luz: a cor puxada nas partes escuras e nas claras; tamanho: reduz no fim (a foto foi feita maior)."""
    a = np.maximum(np.nan_to_num(a[..., :3].astype(np.float32)), 0) * exposicao
    if brilho:
        a = a + brilho * clarao(a, corte)
    if tamanho and tamanho != (a.shape[1], a.shape[0]):
        a = np.maximum(np.stack([np.asarray(Image.fromarray(np.minimum(a[..., k], 6.0)).resize(tamanho, Image.LANCZOS)) for k in range(3)], axis=-1), 0)
    h, w = a.shape[:2]
    if vinheta:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.hypot((x / w - centro[0]) * 2, (y / h - centro[1]) * 2 * 0.9) / 1.35
        a = a * (1 - vinheta * np.clip(r - 0.35, 0, 1)[..., None] ** 1.6 * 1.6)
    b = srgb(curva(a))
    # acerto de cor já no papel: contraste em S (as pontas ficam no lugar) e saturação
    t = b.max(axis=-1, keepdims=True) * 0.5 + (b @ np.array((0.299, 0.587, 0.114), np.float32))[..., None] * 0.5
    s = np.where(t < meio, meio * (np.maximum(t, 1e-5) / meio) ** contraste, 1 - (1 - meio) * (np.maximum(1 - t, 1e-5) / (1 - meio)) ** contraste)
    b = b * s / np.maximum(t, 1e-5)
    y = (b @ np.array((0.299, 0.587, 0.114), np.float32))[..., None]
    b = y + (b - y) * sat
    k = np.clip(y, 0, 1)
    b = b * (np.array(sombra, np.float32) * (1 - k) + np.array(luz, np.float32) * k)
    if nitidez:
        p = np.pad(b, ((1, 1), (1, 1), (0, 0)), mode="edge")
        media = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
        b = b + np.clip(b - media, -0.06, 0.06) * nitidez
    if grao:  # um grão de filme: tira a cara de plástico e o degrau do céu
        rng = np.random.default_rng(7)
        b = b + rng.normal(0, grao, (h, w, 1)).astype(np.float32)
    im = Image.fromarray((np.clip(b, 0, 1) * 255 + 0.5).astype(np.uint8))
    if caminho:
        os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
        im.save(caminho, optimize=True)
    return im


# ---------------------------------------------------------------------------------------------------------------------
# da cena para a luz
# ---------------------------------------------------------------------------------------------------------------------

def render(tamanho, amostras=128, nucleos=2, vazio=False, recorte=None, limiar=0.02, semente=0, passes=()):
    """Renderiza a cena no Cycles e devolve a luz (altura, largura, 4) sem curva nenhuma. recorte: (x0, y0, x1, y1) de 0 a 1, só esse pedaço (y de baixo
    para cima); passes: nomes de camadas a mais ('mascara' = Material Index) não usados aqui."""
    import addon_utils
    import bpy

    addon_utils.enable("cycles", default_set=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device, c.samples, c.seed = "CPU", amostras, semente
    c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = True, limiar, min(24, amostras)
    c.use_denoising, c.denoiser, c.denoising_input_passes, c.denoising_prefilter = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL", "ACCURATE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 6, 3, 3, 4, 24
    c.sample_clamp_indirect, c.sample_clamp_direct = 4, 0
    c.caustics_reflective = c.caustics_refractive = False
    c.use_light_tree = True
    c.blur_glossy = 0.5
    r = s.render
    r.threads_mode, r.threads = "FIXED", nucleos
    r.resolution_x, r.resolution_y, r.resolution_percentage = *tamanho, 100
    r.film_transparent = vazio
    r.use_persistent_data = True
    r.use_border = r.use_crop_to_border = recorte is not None
    if recorte is not None:
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = recorte
    f = r.image_settings
    f.file_format, f.color_mode, f.color_depth, f.exr_codec = "OPEN_EXR", "RGBA", "16", "ZIP"
    os.makedirs(CRUAS, exist_ok=True)
    exr = os.path.join(CRUAS, f"_{os.getpid()}.exr")
    r.filepath = exr
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(exr, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    os.remove(exr)
    return a.reshape(h, w, 4)[::-1]


def lugar(tamanho, recorte):
    """O pedaço em pixels que o render() faz deste recorte: (x0, y0, x1, y1), o y de cima para baixo. O Blender corta a fração, não arredonda."""
    w, h = tamanho
    x0, y0, x1, y1 = (int(np.float32(q) * np.float32(t)) for q, t in zip(recorte, (w, h, w, h)))
    return x0, h - y1, x1, h - y0


def cose(base, parte, recorte, macio=24):
    """Põe na luz crua `base` o pedaço refeito, no pixel certo e com a beirada macia (menos onde ele encosta na beira da foto)."""
    h, w = base.shape[:2]
    x0, y0, x1, y1 = lugar((w, h), recorte)

    def rampa(n, comeco, fim):
        x, r = np.arange(n) + 0.5, np.ones(n)
        r = np.minimum(r, np.clip(x / macio, 0, 1)) if comeco else r
        r = np.minimum(r, np.clip((n - x) / macio, 0, 1)) if fim else r
        return r * r * (3 - 2 * r)

    m = (rampa(y1 - y0, y0 > 0, y1 < h)[:, None] * rampa(x1 - x0, x0 > 0, x1 < w)[None])[..., None].astype(np.float32)
    a = base.copy()
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + parte * m
    return a


def guarda(a, nome):
    os.makedirs(CRUAS, exist_ok=True)
    p = os.path.join(CRUAS, nome + ".npy")
    np.save(p, np.minimum(a, 60000).astype(np.float16))
    return p


def foto(caminho, tamanho, amostras=128, nucleos=2, vazio=False, recorte=None, limiar=0.02, **rev):
    a = render(tamanho, amostras, nucleos, vazio, recorte, limiar)
    guarda(a[..., :3] if not vazio else a, os.path.splitext(os.path.basename(caminho))[0])
    revela(a, caminho, **rev)
    return a


if __name__ == "__main__":
    extras = {k: eval(v, {}, {}) for k, v in (x.split("=", 1) for x in sys.argv[3:])}  # noqa: S307
    revela(np.load(sys.argv[1]).astype(np.float32), sys.argv[2], **extras)
