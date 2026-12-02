# Uso: pip install numpy pillow && python .github/scripts/art.py assets
"""Arte pontilhada (1 bit, Bayer) do perfil: toro girando + janela de terminal,
e um Mandelbrot para a seção "Sobre mim". Gera GIFs para tema escuro e claro."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

INK = {"dark": (230, 237, 243), "light": (31, 35, 40)}


def bayer(n):
    m = np.array([[0]])
    while m.shape[0] < n:
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return (m + 0.5) / m.size


B8 = bayer(8)


def dither(lum):
    h, w = lum.shape
    t = np.tile(B8, (h // 8 + 1, w // 8 + 1))[:h, :w]
    return lum > t


def to_gif(frames, path, scale, ink, duration):
    """frames: lista de arrays bool (logical px). 1 = tinta, fundo transparente."""
    pal = [0, 0, 0, *ink] + [0, 0, 0] * 254
    imgs = []
    for f in frames:
        im = Image.fromarray(f.astype(np.uint8), "P")
        im.putpalette(pal)
        im = im.resize((f.shape[1] * scale, f.shape[0] * scale), Image.NEAREST)
        imgs.append(im)
    imgs[0].save(path, save_all=True, append_images=imgs[1:], loop=0,
                 duration=duration, transparency=0, disposal=2, optimize=False)


# ---------------------------------------------------------------- cabeçalho
W, H = 480, 150  # px lógicos (x2 na imagem final)


GLYPHS = {  # fonte de pixel 3x5
    "A": "010101111101101", "C": "011100100100011", "E": "111100110100111",
    "H": "101101111101101", "I": "111010010010111", "L": "100100100100111",
    "N": "110101101101101", "O": "010101101101010", "R": "110101110101101",
    "T": "111010010010010", "@": "010101111100011", ":": "000010000010000",
    "~": "000011110000000", " ": "000000000000000", "/": "001001010100100",
}


def pixel_text(arr, x, y, text):
    for ch in text:
        g = GLYPHS[ch]
        for k, bit in enumerate(g):
            if bit == "1":
                arr[y + k // 3, x + k % 3] = True
        x += 4
    return x


WX0, WY0, WX1, WY1 = 150, 12, 330, 138


def window_mask():
    """Janela de terminal em pixel, centralizada: moldura dupla, barra e botões."""
    im = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = WX0, WY0, WX1, WY1
    d.rectangle([x0, y0, x1, y1], outline=1)
    d.line([x0, y0 + 10, x1, y0 + 10], fill=1)
    for i, bx in enumerate((x1 - 22, x1 - 15, x1 - 8)):
        d.rectangle([bx, y0 + 3, bx + 4, y0 + 7], outline=1, fill=1 if i == 2 else 0)
    arr = np.array(im, dtype=bool)
    end = pixel_text(arr, x0 + 5, y0 + 3, "HITALO@CONTREINA:~")
    # sombra pontilhada da janela (deslocada 4px), dá profundidade sem exagero
    sh = np.zeros_like(arr)
    sh[y0 + 4:y1 + 5, x1 + 1:x1 + 5] = True
    sh[y1 + 1:y1 + 5, x0 + 4:x1 + 5] = True
    chk = (np.indices(arr.shape).sum(0) % 2 == 0)
    return arr | (sh & chk), (end + 2, y0 + 3)


def torus_frame(a, b, cx, cy, R=1.0, r=0.42, size=44.0):
    """Toro sombreado (z-buffer) projetado no canvas lógico; devolve lum e máscara."""
    th = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    ph = np.linspace(0, 2 * np.pi, 520, endpoint=False)
    T, P = np.meshgrid(th, ph)
    ct, st, cp, sp = np.cos(T), np.sin(T), np.cos(P), np.sin(P)
    # ponto e normal no toro
    x = (R + r * ct) * cp; y = (R + r * ct) * sp; z = r * st
    nx, ny, nz = ct * cp, ct * sp, st
    ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)

    def rot(x, y, z):
        y, z = y * ca - z * sa, y * sa + z * ca      # eixo X
        x, y = x * cb - y * sb, x * sb + y * cb      # eixo Z
        return x, y, z

    x, y, z = rot(x, y, z); nx, ny, nz = rot(nx, ny, nz)
    K = 4.2
    zc = z + K
    px = (cx + size * x * K / zc * 1.0).astype(int)
    py = (cy - size * y * K / zc * 1.0).astype(int)
    L = np.array([-0.45, 0.55, -0.70]); L /= np.linalg.norm(L)
    lum = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1) ** 1.7
    lum = 0.03 + 0.97 * lum
    zbuf = np.full((H, W), np.inf); out = np.zeros((H, W))
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    px, py, zc, lum = px[ok], py[ok], zc[ok], lum[ok]
    order = np.argsort(-zc)  # do fundo para a frente: o último ganha
    px, py, lum = px[order], py[order], lum[order]
    zbuf[py, px] = 0
    out[py, px] = lum
    return out, zbuf == 0


def header(theme):
    win, cursor = window_mask()
    rng = np.random.default_rng(7)
    stars = []
    while len(stars) < 46:  # estrelas só fora da janela, espelhadas nos dois lados
        x, y = int(rng.integers(4, 140)), int(rng.integers(4, H - 4))
        stars.append((x, y, int(rng.integers(0, 72)), rng.random() < 0.18))
    frames = []
    n = 72
    for i in range(n):
        t = i / n
        a = 2 * np.pi * t + 0.9
        b = 2 * np.pi * t * 2 + 0.3
        lum, covered = torus_frame(a, b, cx=240, cy=76, size=36.0)
        f = dither(lum) & covered
        # janela fica atrás do toro
        f |= win & ~covered
        for x, y, ph, big in stars:
            for xx in (x, W - 1 - x):
                on = ((i + ph + xx) % 72) > 8  # pisca de vez em quando
                if on:
                    f[y, xx] = True
                    if big:
                        f[y - 1, xx] = f[y + 1, xx] = f[y, xx - 1] = f[y, xx + 1] = True
        # cursor piscando
        if (i // 12) % 2 == 0:
            cx, cy = cursor
            blk = np.zeros_like(f); blk[cy:cy + 5, cx:cx + 3] = True
            f |= blk & ~covered
        frames.append(f)
    to_gif(frames, OUT / f"header-{theme}.gif", 2, INK[theme], 55)


# ---------------------------------------------------------------- Mandelbrot
def mandel(theme):
    S = 150
    frames = []
    n = 48
    for i in range(n):
        # respiração suave: zoom vai e volta (loop sem emenda)
        span = 3.0 / (1 + 0.6 * (1 - np.cos(2 * np.pi * i / n)) / 2)
        xs = np.linspace(-0.6 - span / 2, -0.6 + span / 2, S)
        ys = np.linspace(-span / 2, span / 2, S)
        X, Y = np.meshgrid(xs, ys)
        C = X + 1j * Y
        Z = np.zeros_like(C); it = np.zeros(C.shape)
        alive = np.ones(C.shape, bool)
        for k in range(80):
            Z[alive] = Z[alive] ** 2 + C[alive]
            esc = alive & (np.abs(Z) > 2)
            it[esc] = k - np.log2(np.log2(np.abs(Z[esc]) + 1e-9) + 1e-9)
            alive &= ~esc
        lum = np.where(alive, 0.0, np.clip(it / 22, 0, 1) ** 0.75)
        # vinheta circular para o recorte ficar redondo e suave
        yy, xx = np.mgrid[0:S, 0:S]
        rr = np.hypot(xx - S / 2, yy - S / 2) / (S / 2)
        lum *= np.clip((1.0 - rr) / 0.18, 0, 1)
        frames.append(dither(lum))
    to_gif(frames, OUT / f"mandelbrot-{theme}.gif", 2, INK[theme], 70)


for th in ("dark", "light"):
    header(th)
    mandel(th)
print(sorted((p.name, p.stat().st_size // 1024) for p in OUT.glob("*.gif")))
