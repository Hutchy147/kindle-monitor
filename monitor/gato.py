"""Gatito durmiendo para cuando la PC esta apagada: cuadros que la pagina del Kindle guarda al cargar
(como data: URI, sin red) y pasa en bucle mientras el server no responde."""
import base64
import io
import math

from PIL import Image, ImageDraw

import dibujo

S = 2  # se dibuja al doble y se achica: bordes suaves


def cuadro(i, n, w, h):
    W, H = w * S, h * S
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    resp = math.sin(2 * math.pi * i / n)  # respiracion: -1..1
    cx, cy = W // 2, int(H * 0.54)
    tinta, gris, lw = 0, 200, 7 * S

    # almohadon
    d.ellipse((cx - 250 * S, cy + 70 * S, cx + 250 * S, cy + 150 * S), fill=230)

    # cola que rodea el cuerpo por delante
    d.arc((cx - 200 * S, cy - 40 * S, cx + 190 * S, cy + 125 * S), 15, 160, fill=tinta, width=lw * 3)

    # cuerpo enroscado: sube y baja con la respiracion
    alto = (95 + 6 * resp) * S
    d.ellipse((cx - 175 * S, cy + 95 * S - 2 * alto, cx + 175 * S, cy + 105 * S), fill=gris, outline=tinta, width=lw)
    # rayas del lomo
    top = cy + 95 * S - 2 * alto
    for k, dx in enumerate((-70, -10, 50)):
        x = cx + dx * S
        d.arc((x - 40 * S, top + 10 * S, x + 40 * S, top + 90 * S), 200, 300, fill=120, width=4 * S)

    # cabeza apoyada a la izquierda
    hx, hy, r = cx - 150 * S, cy + 30 * S + int(3 * resp * S), 78 * S
    for sx in (-1, 1):  # orejas
        ox = hx + sx * 42 * S
        d.polygon([(ox - 32 * S, hy - 50 * S), (ox + 32 * S, hy - 50 * S), (ox + sx * 22 * S, hy - 112 * S)],
                  fill=gris, outline=tinta, width=lw)
        d.polygon([(ox - 14 * S, hy - 58 * S), (ox + 14 * S, hy - 58 * S), (ox + sx * 14 * S, hy - 92 * S)],
                  fill=150)
    d.ellipse((hx - r, hy - r, hx + r, hy + int(r * 0.85)), fill=gris, outline=tinta, width=lw)
    # ojos cerrados, nariz, bigotes
    for sx in (-1, 1):
        ex = hx + sx * 32 * S
        d.arc((ex - 20 * S, hy - 8 * S, ex + 20 * S, hy + 22 * S), 20, 160, fill=tinta, width=5 * S)
        for dy in (-6, 6):
            d.line((hx + sx * 40 * S, hy + 34 * S + dy * S, hx + sx * 105 * S, hy + 28 * S + dy * 2 * S),
                   fill=tinta, width=3 * S)
    d.polygon([(hx - 9 * S, hy + 26 * S), (hx + 9 * S, hy + 26 * S), (hx, hy + 36 * S)], fill=tinta)
    # patita delante de la cara
    d.ellipse((hx + 20 * S, cy + 82 * S, hx + 100 * S, cy + 112 * S), fill=gris, outline=tinta, width=5 * S)

    # zetas que suben y se van
    for k in range(3):
        f = ((i / n) + k / 3) % 1
        tam = int((26 + 30 * f) * S)
        zx = hx + int((70 + 120 * f + 25 * k) * S)
        zy = hy - int((165 + 170 * f) * S)
        g = int(255 * f ** 1.5)  # se desvanece al subir
        d.text((zx, zy), "z", font=dibujo.NUM(tam), fill=g, anchor="mm")

    d.text((W // 2, H - 95 * S), "PC dormida", font=dibujo.NUM(40 * S), fill=tinta, anchor="mm")
    d.text((W // 2, H - 50 * S), "ESPERANDO QUE SE PRENDA", font=dibujo.ETQ(18 * S), fill=110, anchor="mm")
    return img.resize((w, h), Image.LANCZOS)


def cuadros(w, h, n=6):
    """Lista de data: URI PNG en los 16 grises del Kindle."""
    out = []
    for i in range(n):
        im = cuadro(i, n, w, h).quantize(palette=dibujo.GRISES, dither=Image.Dither.NONE)
        b = io.BytesIO()
        im.save(b, "PNG", optimize=True)
        out.append("data:image/png;base64," + base64.b64encode(b.getvalue()).decode())
    return out


if __name__ == "__main__":  # vista previa: hoja con los cuadros
    import sys
    n = 6
    hoja = Image.new("L", (600 * 3, 680 * 2), 255)
    for i in range(n):
        hoja.paste(cuadro(i, n, 600, 680), ((i % 3) * 600, (i // 3) * 680))
    hoja.save(sys.argv[1] if len(sys.argv) > 1 else "gato.png")
    print(sum(len(c) for c in cuadros(600, 680, n)) // 1024, "KB en data URI")
