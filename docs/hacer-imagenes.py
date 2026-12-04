"""Arma las imagenes del README: las capturas reales dentro de un Kindle 4 dibujado, sobre papel.
Uso: python docs/hacer-imagenes.py  (desde la raiz del repo; lee docs/img/*.png)"""
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter

IMG = pathlib.Path(__file__).parent / "img"
sys.path.insert(0, str(IMG.parent.parent / "monitor"))
import dibujo  # noqa: E402  (las fuentes del monitor)

PAPEL = (244, 242, 237)
S = 2  # se dibuja al doble y se achica


def kindle(captura, url="192.168.0.10:8765"):
    """Un Kindle 4 grafito con la pantalla de 600x800: barra del navegador arriba y la captura abajo."""
    W, H = 760 * S, 1150 * S
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(k)
    d.rounded_rectangle((0, 0, W - 1, H - 1), 46 * S, fill=(92, 94, 98))
    d.rounded_rectangle((6 * S, 6 * S, W - 7 * S, H - 7 * S), 42 * S, fill=(112, 114, 119))
    # pantalla
    x0, y0 = 80 * S, 90 * S
    d.rectangle((x0 - 4 * S, y0 - 4 * S, x0 + 600 * S + 4 * S, y0 + 800 * S + 4 * S), fill=(70, 72, 76))
    pantalla = Image.new("RGB", (600, 800), (236, 234, 228))
    pd = ImageDraw.Draw(pantalla)
    pd.rectangle((0, 0, 600, 120), fill=(236, 234, 228))  # barra del navegador experimental
    pd.rounded_rectangle((18, 66, 582, 104), 6, outline=(60, 60, 60), width=2, fill=(250, 249, 245))
    pd.text((30, 85), "http://" + url + "/", font=dibujo.TXT(18), fill=(40, 40, 40), anchor="lm")
    pd.text((18, 34), "Kindle", font=dibujo.ETQ(16), fill=(60, 60, 60), anchor="lm")
    cap = Image.open(captura).convert("L").convert("RGB")
    # el blanco del PNG pasa a "papel" para que parezca tinta electronica
    cap = Image.eval(cap, lambda v: int(v * 0.925 + 12))
    pantalla.paste(cap.resize((600, 680)), (0, 120))
    k.paste(pantalla.resize((600 * S, 800 * S), Image.LANCZOS), (x0, y0))
    # teclas: atras, teclado, pad de 5 direcciones, menu, inicio
    cy = y0 + 800 * S + 125 * S
    cx = W // 2
    d.ellipse((cx - 62 * S, cy - 62 * S, cx + 62 * S, cy + 62 * S), fill=(80, 82, 86))
    d.ellipse((cx - 30 * S, cy - 30 * S, cx + 30 * S, cy + 30 * S), fill=(122, 124, 129))
    for dx in (-250, -150, 150, 250):
        d.rounded_rectangle((cx + (dx - 38) * S, cy - 10 * S, cx + (dx + 38) * S, cy + 10 * S), 8 * S,
                            fill=(84, 86, 90))
    return k.resize((760, 1150), Image.LANCZOS)


def sombra(base, k, x, y, r=46):
    a = k.split()[3]
    m = 2 * r  # margen para que el desenfoque no se corte en el borde
    s = Image.new("RGBA", (k.width + 2 * m, k.height + 2 * m), (40, 36, 30, 0))
    s.paste(Image.new("RGBA", k.size, (40, 36, 30, 255)), (m, m), a.point(lambda v: int(v * 0.30)))
    s = s.filter(ImageFilter.GaussianBlur(r))
    base.alpha_composite(s, (x - m + 8, y - m + 30))
    base.alpha_composite(k, (x, y))


def hero():
    """Los tres estados, lado a lado: claro, oscuro y PC apagada."""
    caps = ["pantalla-clara.png", "pantalla-oscura.png", "gato.png"]
    ks = [kindle(IMG / c) for c in caps]
    w, h = 760, 1150
    pad, gap = 110, 90
    base = Image.new("RGBA", (pad * 2 + w * 3 + gap * 2, h + pad * 2), PAPEL + (255,))
    for i, k in enumerate(ks):
        sombra(base, k, pad + i * (w + gap), pad)
    base = base.convert("RGB").resize((base.width // 2, base.height // 2), Image.LANCZOS)
    base.save(IMG / "hero.png", optimize=True)


def caminos():
    """Camino A (navegador, con barra) y camino B (liberado, pantalla completa), mismo servidor."""
    a = kindle(IMG / "pantalla-clara.png")
    # B: la captura a 800 ocupa toda la pantalla, sin barra
    b = kindle(IMG / "pantalla-clara.png")
    cap = Image.open(IMG / "pantalla-800.png").convert("L").convert("RGB")
    cap = Image.eval(cap, lambda v: int(v * 0.925 + 12))
    b.paste(cap, (80, 90))
    w, h = 760, 1150
    pad, gap = 110, 260
    base = Image.new("RGBA", (pad * 2 + w * 2 + gap, h + pad * 2 + 90), PAPEL + (255,))
    sombra(base, a, pad, pad)
    sombra(base, b, pad + w + gap, pad)
    d = ImageDraw.Draw(base)
    for x, t in ((pad + w // 2, "A"), (pad + w + gap + w // 2, "B")):
        d.ellipse((x - 42, h + pad + 30, x + 42, h + pad + 114), fill=(30, 30, 30))
        d.text((x, h + pad + 72), t, font=dibujo.NUM(56), fill=PAPEL, anchor="mm")
    base = base.convert("RGB").resize((base.width // 2, base.height // 2), Image.LANCZOS)
    base.save(IMG / "caminos.png", optimize=True)


if __name__ == "__main__":
    hero()
    if (IMG / "pantalla-800.png").exists():
        caminos()
    print("listo")
