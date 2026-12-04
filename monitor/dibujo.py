"""Dibujo de la pantalla del Kindle 4: PNG en grises, 600x680 (lo que entra bajo la barra del navegador).

Estilo: IBM Carbon adaptado a tinta electronica y a un gabinete oscuro: fondo negro, numeros blancos,
esquinas rectas, IBM Plex (Sans para numeros, Mono para etiquetas). Lo que se calienta se invierte a blanco.
Abajo, el panel "ahora": el juego abierto o la musica que suena.
"""
import io
import pathlib
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

FUENTES = pathlib.Path(__file__).with_name("fuentes")
OSCURO = {"fondo": 0, "tinta": 255, "tinta2": 170, "linea": 85, "relleno": 68}
CLARO = {"fondo": 255, "tinta": 0, "tinta2": 68, "linea": 170, "relleno": 204}
BASE, ALERTA = OSCURO, CLARO  # las cambia pantalla() segun cfg["tema"]
GRISES = Image.new("P", (1, 1))
GRISES.putpalette([v for i in range(16) for v in (i * 17,) * 3])  # los 16 grises del Kindle 4
RADIO = 10  # esquinas de las casillas
_cache = {}


def _fuente(archivo, tam, respaldo):
    clave = (archivo, tam)
    if clave not in _cache:
        try:
            _cache[clave] = ImageFont.truetype(str(FUENTES / archivo), tam)
        except OSError:
            _cache[clave] = ImageFont.truetype(respaldo, tam)
    return _cache[clave]


def NUM(t):
    return _fuente("IBMPlexSans-SemiBold.ttf", t, "arialbd.ttf")


def TXT(t):
    return _fuente("IBMPlexSans-Regular.ttf", t, "arial.ttf")


def ETQ(t):
    return _fuente("IBMPlexMono-SemiBold.ttf", t, "consolab.ttf")


def espaciado(d, x, y, texto, fuente, tinta, track=2, alinear="l"):
    """Texto con letras separadas (etiquetas en mono). y es la linea de base."""
    ancho = sum(d.textlength(c, font=fuente) for c in texto) + track * max(len(texto) - 1, 0)
    x = x - ancho if alinear == "r" else x - ancho / 2 if alinear == "m" else x
    for c in texto:
        d.text((x, y), c, font=fuente, fill=tinta, anchor="ls")
        x += d.textlength(c, font=fuente) + track
    return ancho


def corto(nombre):
    if not nombre:
        return ""
    for x in ("NVIDIA GeForce ", "AMD Radeon ", "AMD ", "Intel(R) Core(TM) ", "Intel ", "(R)", "(TM)",
              " with Radeon Graphics", " Processor"):
        nombre = nombre.replace(x, "")
    nombre = re.sub(r"\s+\d+-Core\b", "", nombre)  # "Ryzen 7 7800X3D 8-Core" -> "Ryzen 7 7800X3D"
    return nombre.strip().upper()


def recortar(d, texto, fuente, ancho_max, track=0):
    """Corta con «…» hasta que entre; track es la separacion extra de espaciado() entre letras."""
    def mide(t):
        return d.textlength(t, font=fuente) + track * max(len(t) - 1, 0)

    if mide(texto) <= ancho_max:
        return texto
    while texto and mide(texto + "…") > ancho_max:
        texto = texto[:-1]
    return texto.rstrip() + "…"


def temperatura(d, cx, base, valor, tam, tinta):
    """Numero grande con el signo de grado chico, arriba a la derecha, todo centrado en cx."""
    s = "—" if valor is None else f"{valor:.0f}"
    fn, fg = NUM(tam), NUM(int(tam * 0.42))
    w1 = d.textlength(s, font=fn)
    w2 = d.textlength("°", font=fg) if valor is not None else 0
    x = cx - (w1 + w2 + 4) / 2
    d.text((x, base), s, font=fn, fill=tinta, anchor="ls")
    if valor is not None:
        tope = d.textbbox((x, base), s, font=fn, anchor="ls")[1]
        d.text((x + w1 + 4, tope - fg.getbbox("°", anchor="ls")[1]), "°", font=fg, fill=tinta, anchor="ls")


def recuadro(d, caja, titulo, nombre, temp, uso, maximo, caliente):
    x0, y0, x1, y1 = caja
    hot = temp is not None and temp >= caliente
    c = ALERTA if hot else BASE
    d.rounded_rectangle(caja, radius=RADIO, fill=c["fondo"], outline=c["tinta"] if hot else BASE["linea"], width=2)
    p = 16
    # titulo y modelo
    espaciado(d, x0 + p, y0 + 34, titulo, ETQ(22), c["tinta"], track=3)
    w_tit = d.textlength(titulo, font=ETQ(22)) + 3 * len(titulo)
    modelo = recortar(d, corto(nombre), ETQ(14), x1 - x0 - 2 * p - w_tit - 16, track=1)
    espaciado(d, x1 - p, y0 + 32, modelo, ETQ(14), c["tinta2"], track=1, alinear="r")
    # temperatura, lo mas grande que entre
    ancho = x1 - x0
    tam = 200 if ancho < 400 else 220
    s = "—" if temp is None else f"{temp:.0f}"
    while tam > 90 and d.textlength(s, font=NUM(tam)) * 1.18 > ancho - 2 * p:  # 1.18: lugar para el °
        tam -= 6
    temperatura(d, (x0 + x1) / 2, y0 + 212, temp, tam, c["tinta"])
    # maxima del dia y limite
    ly = y0 + 252
    d.line([x0 + p, ly - 22, x1 - p, ly - 22], fill=c["linea"] if not hot else c["tinta2"], width=1)
    espaciado(d, x0 + p, ly, "MÁX HOY " + ("—" if maximo is None else f"{maximo:.0f}°"), ETQ(13), c["tinta2"], track=1)
    espaciado(d, x1 - p, ly, f"LÍMITE {caliente}°", ETQ(13), c["tinta2"], track=1, alinear="r")
    # barra de uso
    by = y1 - 30
    espaciado(d, x0 + p, by + 13, "USO", ETQ(15), c["tinta2"], track=2)
    d.text((x1 - p, by + 15), "—" if uso is None else f"{uso:.0f}%", font=NUM(24), fill=c["tinta"], anchor="rs")
    bx0, bx1 = x0 + p + 46, x1 - p - 80
    d.rectangle([bx0, by, bx1, by + 12], outline=c["tinta"], width=2)
    if uso is not None:
        d.rectangle([bx0, by, bx0 + (bx1 - bx0) * min(uso, 100) / 100, by + 12], fill=c["tinta"])


def renglones(d, texto, fuente, ancho, maximo=2):
    """Parte el texto en hasta `maximo` renglones que entren en `ancho`; el ultimo se corta con …"""
    palabras, lineas = texto.split(), []
    while palabras and len(lineas) < maximo:
        linea = palabras.pop(0)
        while palabras and d.textlength(linea + " " + palabras[0], font=fuente) <= ancho:
            linea += " " + palabras.pop(0)
        lineas.append(linea)
    if palabras:
        lineas[-1] = lineas[-1] + " " + " ".join(palabras)
    lineas[-1] = recortar(d, lineas[-1], fuente, ancho)
    return [recortar(d, l, fuente, ancho) for l in lineas]


def icono_nota(d, x, y, t, tinta):
    """Corchea de unos t px de alto, con la esquina de arriba a la izquierda en x,y."""
    d.ellipse([x, y + t * 0.68, x + t * 0.42, y + t], fill=tinta)
    d.rectangle([x + t * 0.34, y + t * 0.08, x + t * 0.42, y + t * 0.86], fill=tinta)
    d.polygon([(x + t * 0.34, y + t * 0.08), (x + t * 0.8, y + t * 0.26), (x + t * 0.8, y + t * 0.42),
               (x + t * 0.42, y + t * 0.26)], fill=tinta)


def icono_joystick(d, x, y, t, tinta, fondo):
    """Joystick de t px de ancho."""
    h = t * 0.62
    d.rounded_rectangle([x, y + h * 0.1, x + t, y + h * 0.8], radius=int(h * 0.32), fill=tinta)
    d.ellipse([x, y + h * 0.35, x + t * 0.36, y + h], fill=tinta)
    d.ellipse([x + t * 0.64, y + h * 0.35, x + t, y + h], fill=tinta)
    cx, cy, b = x + t * 0.26, y + h * 0.45, t * 0.05  # cruceta
    d.rectangle([cx - b * 3, cy - b, cx + b * 3, cy + b], fill=fondo)
    d.rectangle([cx - b, cy - b * 3, cx + b, cy + b * 3], fill=fondo)
    for dx, dy in ((0.70, 0.36), (0.80, 0.52)):  # botones
        bx, by = x + t * dx, y + h * dy
        d.ellipse([bx - b * 1.3, by - b * 1.3, bx + b * 1.3, by + b * 1.3], fill=fondo)


def silueta(ruta, max_w, max_h):
    """El logo del juego como mascara para pintarlo en blanco puro (su forma, sin colores)."""
    try:
        im = Image.open(ruta).convert("RGBA")
    except OSError:
        return None
    a = im.getchannel("A")
    if a.getextrema()[0] == 255:  # sin transparencia: usar la luminancia
        a = im.convert("L")
    else:
        # las partes oscuras dentro del logo (texto sobre una cinta, contornos) quedan caladas:
        # se multiplica la opacidad por la luminancia estirada, o por su inversa si el logo es oscuro
        lum = im.convert("L")
        hist = lum.histogram(mask=a.point(lambda v: 255 if v > 128 else 0))
        total = sum(hist) or 1
        claro = sum(hist[128:]) / total >= 0.5
        estirar = (lambda v: min(255, max(0, (v - 50) * 255 // 90))) if claro else \
                  (lambda v: min(255, max(0, (205 - v) * 255 // 90)))
        a = ImageChops.multiply(a, lum.point(estirar))
    caja = a.getbbox()
    if not caja:
        return None
    a = a.crop(caja)
    a.thumbnail((max_w, max_h), Image.LANCZOS)
    return a


_medidas = {}


def medir_juego(juego):
    """Luz de la portada original: brillo medio (0-255) y fraccion de negros profundos (< 40)."""
    ruta = juego.get("portada")
    if ruta not in _medidas:
        try:
            im = Image.open(ruta).convert("L")
            im.thumbnail((300, 300))
            h = im.histogram()
            _medidas[ruta] = {"media": round(ImageStat.Stat(im).mean[0]), "negros": round(sum(h[:40]) / sum(h), 2)}
        except (OSError, AttributeError, TypeError, ZeroDivisionError):
            _medidas[ruta] = None
    return _medidas[ruta]


def legibilidad(juego):
    """Que tan bien se lee el logo del juego en cada tema, dibujado como en el modo juego.
    contraste: diferencia media entre la tinta y la foto detras de los trazos (0-1).
    finos: parte del logo hecha de trazos finos; en negro sobre blanco se ven mas debiles (irradiacion)."""
    clave = ("leg", juego.get("logo"), juego.get("portada"))
    if clave in _medidas:
        return _medidas[clave]
    r = None
    logo = silueta(juego["logo"], 540, 150) if juego.get("logo") else None
    if logo and juego.get("portada"):
        y = 440 - 20 - logo.height
        trazo = logo.point(lambda v: 255 if v >= 128 else 0)
        abierto = logo.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
        finos = ImageChops.multiply(ImageChops.subtract(logo, abierto), logo.point(lambda v: 255 if v >= 110 else 0))
        r = {"finos": round(sum(i * n for i, n in enumerate(finos.histogram())) /
                            max(1, sum(i * n for i, n in enumerate(logo.histogram()))), 3)}
        for tema, (fondo, tinta) in (("oscuro", (0, 255)), ("claro", (255, 0))):
            im = foto(juego["portada"], 600, 440, 0.7, 190, fondo=fondo)
            if im is None:
                r = None
                break
            zona = im.crop((30, y, 30 + logo.width, y + logo.height))
            dif = ImageChops.difference(zona, Image.new("L", zona.size, tinta))
            r[tema] = round(ImageStat.Stat(dif, mask=trazo).mean[0] / 255, 3)
    _medidas[clave] = r
    return r


def tema_juego(juego, cfg):
    """Tema para un juego: el que fije config.json ("juegos": {"<appid o titulo>": "claro"}) o el automatico.
    Automatico (estudio de 24 juegos, 12/2026), el tema donde mejor se lee el logo:
      puntaje = (contraste en claro - contraste en oscuro) - 1.6 * trazos finos + 0.15 * clima de la portada
    clima: +1 si la portada es luminosa y casi sin negros profundos (FIFA, House Flipper), -1 si es sombria.
    Los trazos finos pesan porque negro sobre blanco se ve mas debil (Witcher 3: "WILD HUNT" hueco -> oscuro).
    Se mide una vez por juego."""
    fijo = cfg.get("juegos", {})
    for k in (str(juego.get("appid") or ""), juego.get("titulo") or ""):
        if k in fijo:
            return fijo[k]
    r = medir_juego(juego)
    if not r:
        return "oscuro"
    clima = 1 if r["media"] >= 110 and r["negros"] <= 0.16 else -1
    leg = legibilidad(juego)
    if not leg:  # sin logo: decide la portada
        return "claro" if clima > 0 else "oscuro"
    puntaje = (leg["claro"] - leg["oscuro"]) - 1.6 * leg["finos"] + 0.15 * clima
    return "claro" if puntaje > 0 else "oscuro"


def tramar(im):
    """Lleva una foto en grises a los 16 niveles del Kindle con tramado: degradados sin escalones."""
    return im.convert("RGB").quantize(palette=GRISES, dither=Image.Dither.FLOYDSTEINBERG).convert("L")


def foto(ruta, w, h, brillo, fundido=0, centro_y=0.35, fondo=None):
    """Foto recortada para llenar w x h, en grises, con contraste y nitidez para tinta electronica.
    brillo < 1 la apaga hacia el fondo del tema (para leer encima); fundido = px finales que se funden al fondo."""
    try:
        im = Image.open(ruta).convert("L")
    except OSError:
        return None
    esc = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
    izq, arr = (im.width - w) // 2, int((im.height - h) * centro_y)  # un poco hacia arriba: ahi suele estar la accion
    im = im.crop((izq, arr, izq + w, arr + h))
    im = ImageOps.autocontrast(im, cutoff=1).filter(ImageFilter.UnsharpMask(radius=1.2, percent=80, threshold=2))
    f = BASE["fondo"] if fondo is None else fondo
    im = im.point(lambda v: round(f + (v - f) * brillo))
    if fundido:
        # curva suave (no lineal): la foto se va apagando y llega al fondo sin un borde marcado
        rampa = Image.new("L", (1, fundido))
        rampa.putdata([round(255 * (t / (fundido - 1)) ** 1.6) for t in range(fundido)])
        im.paste(f, (0, h - fundido, w, h), mask=rampa.resize((w, fundido)))
    return tramar(im)


def portada(img, ruta, caja, brillo=0.38, fundido=0):
    x0, y0, x1, y1 = (int(v) for v in caja)
    im = foto(ruta, x1 - x0, y1 - y0, brillo, fundido)
    if im is None:
        return False
    img.paste(im, (x0, y0))
    return True


def caratula(img, d, ruta, x, y, t):
    """Tapa del disco, cuadrada de t px, con un filete fino. Devuelve False si no hay imagen."""
    im = foto(ruta, t, t, 1, centro_y=0.5) if ruta else None
    if im is None:
        return False
    img.paste(im, (x, y))
    d.rectangle([x, y, x + t - 1, y + t - 1], outline=BASE["linea"], width=1)
    return True


def logo_con_sombra(img, logo, x, y):
    """Pinta el logo en la tinta del tema con un halo difuso del color del fondo: se lee sobre cualquier foto."""
    if BASE is CLARO:
        # tinta negra sobre papel se ve mas fina que blanca sobre negro: los trazos a media opacidad
        # (letras chicas en gris, como "WILD HUNT") se refuerzan; lo grueso y los calados quedan como estan
        abierto = logo.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))  # solo lo grueso
        finos = ImageChops.subtract(logo, abierto)  # trazos de menos de ~5 px: letras chicas, filetes
        finos = ImageChops.multiply(finos, logo.point(lambda v: 255 if v >= 110 else 0))  # no los bordes de calados
        logo = ImageChops.add(logo, finos.point(lambda v: round(v * 1.6)))
    pad = 18
    halo = Image.new("L", (logo.width + 2 * pad, logo.height + 2 * pad), 0)
    halo.paste(logo, (pad, pad))
    halo = halo.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, v * 2))
    img.paste(BASE["fondo"], (x - pad, y - pad, x - pad + halo.width, y - pad + halo.height), mask=halo)
    img.paste(BASE["tinta"], (x, y, x + logo.width, y + logo.height), mask=logo)


def panel_ahora(img, d, caja, actividad, estilo="logo"):
    """Abajo de la pantalla normal: la musica (tapa grande) o el juego, si no se usa el modo juego."""
    x0, y0, x1, y1 = caja
    c = BASE
    juego, musica = (actividad or {}).get("juego"), (actividad or {}).get("musica")
    d.line([x0, y0, x1, y0], fill=c["linea"], width=1)
    t = min(184, y1 - y0 - 24)  # lado de la tapa
    ty = y0 + (y1 - y0 - t) // 2 + 2
    tx = x0 + 2 + t + 24
    ancho = x1 - tx
    if not juego and not musica:
        icono_nota(d, x0 + (x1 - x0) / 2 - 40, ty + 10, 100, c["linea"])
        espaciado(d, x0 + (x1 - x0) / 2, ty + t - 8, "NADA SONANDO", ETQ(18), c["linea"], track=3, alinear="m")
        return
    if juego:
        logo = silueta(juego["logo"], t, t) if juego.get("logo") else None
        if logo:
            img.paste(c["tinta"], (x0 + 2, ty + (t - logo.height) // 2, x0 + 2 + logo.width,
                                   ty + (t - logo.height) // 2 + logo.height), mask=logo)
        else:
            icono_joystick(d, x0 + 10, ty + 40, t - 20, c["tinta"], c["fondo"])
        mins = juego.get("minutos") or 0
        etq = "JUGANDO" + (f" · {mins // 60} H {mins % 60:02d} MIN" if mins >= 60 else f" · {mins} MIN" if mins else "")
        titulo, sub = juego["titulo"], (f"{musica['titulo']} — {musica['artista']}".rstrip(" —") if musica else "")
    else:
        if not caratula(img, d, musica.get("tapa"), x0 + 2, ty, t):
            d.rounded_rectangle([x0 + 2, ty, x0 + 2 + t, ty + t], radius=RADIO, outline=c["linea"], width=2)
            icono_nota(d, x0 + 2 + t * 0.28, ty + t * 0.2, t * 0.6, c["linea"])
        etq = "ESCUCHANDO" + (f" · {musica['app'].upper()}" if musica.get("app") else "")
        titulo, sub = musica["titulo"], musica.get("artista", "")
    # textos centrados en vertical respecto de la tapa
    lineas = renglones(d, titulo, NUM(38), ancho, 2)
    alto = 26 + 46 * len(lineas) + (34 if sub else 0)
    y = ty + (t - alto) // 2 + 14
    espaciado(d, tx, y, recortar(d, etq, ETQ(15), ancho, track=2), ETQ(15), c["tinta2"], track=2)
    for i, l in enumerate(lineas):
        d.text((tx, y + 48 + 46 * i), l, font=NUM(38), fill=c["tinta"], anchor="ls")
    if sub:
        d.text((tx, y + 48 + 46 * (len(lineas) - 1) + 40), recortar(d, sub, TXT(24), ancho), font=TXT(24),
               fill=c["tinta2"], anchor="ls")


def mini_temp(d, caja, titulo, nombre, temp, uso, caliente):
    """Casilla chica de temperatura para el modo juego; se invierte a blanco si pasa el limite."""
    x0, y0, x1, y1 = caja
    hot = temp is not None and temp >= caliente
    c = ALERTA if hot else BASE
    d.rounded_rectangle(caja, radius=RADIO, fill=c["fondo"], outline=c["tinta"] if hot else BASE["linea"], width=2)
    p = 14
    espaciado(d, x0 + p, y0 + 30, titulo, ETQ(20), c["tinta"], track=3)
    w_tit = d.textlength(titulo, font=ETQ(20)) + 3 * len(titulo)
    modelo = recortar(d, corto(nombre), ETQ(13), x1 - x0 - 2 * p - w_tit - 12, track=1)
    espaciado(d, x1 - p, y0 + 29, modelo, ETQ(13), c["tinta2"], track=1, alinear="r")
    temperatura(d, (x0 + x1) / 2, y0 + 118, temp, 84, c["tinta"])
    by = y1 - 28
    espaciado(d, x0 + p, by + 12, "USO", ETQ(13), c["tinta2"], track=2)
    d.text((x1 - p, by + 14), "—" if uso is None else f"{uso:.0f}%", font=NUM(22), fill=c["tinta"], anchor="rs")
    bx0, bx1 = x0 + p + 40, x1 - p - 66
    d.rectangle([bx0, by, bx1, by + 11], outline=c["tinta"], width=2)
    if uso is not None:
        d.rectangle([bx0, by, bx0 + (bx1 - bx0) * min(uso, 100) / 100, by + 11], fill=c["tinta"])


def pantalla_juego(img, d, m, cfg):
    """Modo juego: el juego ocupa la pantalla y las temperaturas quedan chicas abajo."""
    W, H = img.size
    juego, musica = m["ahora"]["juego"], m["ahora"].get("musica")
    alto_img = 400 if musica else 440
    # imagen del juego que se funde a negro hacia abajo
    if juego.get("portada"):
        portada(img, juego["portada"], (0, 0, W, alto_img), brillo=0.7, fundido=190)
    # logo en blanco sobre la parte baja de la imagen, o el nombre si no hay logo
    logo = silueta(juego["logo"], W - 60, 150) if juego.get("logo") else None
    if logo:
        logo_con_sombra(img, logo, 30, alto_img - 20 - logo.height)
    else:
        if not juego.get("portada"):
            icono_joystick(d, 30, 120, 150, BASE["tinta"], BASE["fondo"])
        d.text((30, alto_img - 30), recortar(d, juego["titulo"], NUM(56), W - 60), font=NUM(56),
               fill=BASE["tinta"], anchor="ls")
    # tiempo jugando y musica
    mins = juego.get("minutos") or 0
    tiempo = f"{mins // 60} H {mins % 60:02d} MIN" if mins >= 60 else f"{mins} MIN"
    espaciado(d, 30, alto_img + 30, recortar(d, f"JUGANDO · {tiempo}", ETQ(18), W - 60, track=3), ETQ(18),
              BASE["tinta2"], track=3)
    if musica:
        tx = 66
        if caratula(img, d, musica.get("tapa"), 30, alto_img + 42, 34):
            tx = 30 + 34 + 12
        else:
            icono_nota(d, 30, alto_img + 44, 26, BASE["tinta2"])
        txt = f"{musica['titulo']} — {musica['artista']}".rstrip(" —")
        d.text((tx, alto_img + 68), recortar(d, txt, TXT(22), W - tx - 30), font=TXT(22), fill=BASE["tinta2"],
               anchor="ls")
    # temperaturas chicas
    y0, y1, M = 498, H - 6, 10
    if m.get("gpu_temp") is not None:
        mitad = W // 2
        mini_temp(d, (M, y0, mitad - 4, y1), "CPU", m.get("cpu_nombre"), m["cpu_temp"], m["cpu_uso"],
                  cfg["caliente_cpu"])
        mini_temp(d, (mitad + 4, y0, W - M, y1), "GPU", m.get("gpu_nombre"), m["gpu_temp"], m["gpu_uso"],
                  cfg["caliente_gpu"])
    else:
        mini_temp(d, (M, y0, W - M, y1), "CPU", m.get("cpu_nombre"), m["cpu_temp"], m["cpu_uso"],
                  cfg["caliente_cpu"])


def pantalla(m, historia, cfg, maxlen):
    global BASE, ALERTA
    tema = cfg.get("tema", "oscuro")
    if tema == "mixto":  # claro en reposo (se lee como papel), oscuro jugando (las portadas lucen mas)
        juego = (m.get("ahora") or {}).get("juego")
        tema = tema_juego(juego, cfg) if juego else "claro"
    BASE, ALERTA = (CLARO, OSCURO) if tema == "claro" else (OSCURO, CLARO)
    W, H = cfg["ancho"], cfg["alto"]
    img = Image.new("L", (W, H), BASE["fondo"])
    d = ImageDraw.Draw(img)
    M = 10

    if (m.get("ahora") or {}).get("juego"):
        pantalla_juego(img, d, m, cfg)
        return png(img)

    # 1. recuadros
    y0, y1 = 8, 332
    if m.get("gpu_temp") is not None:
        mitad = W // 2
        recuadro(d, (M, y0, mitad - 4, y1), "CPU", m.get("cpu_nombre"), m["cpu_temp"], m["cpu_uso"],
                 m.get("cpu_max"), cfg["caliente_cpu"])
        recuadro(d, (mitad + 4, y0, W - M, y1), "GPU", m.get("gpu_nombre"), m["gpu_temp"], m["gpu_uso"],
                 m.get("gpu_max"), cfg["caliente_gpu"])
    else:
        recuadro(d, (M, y0, W - M, y1), "CPU", m.get("cpu_nombre"), m["cpu_temp"], m["cpu_uso"],
                 m.get("cpu_max"), cfg["caliente_cpu"])

    # 2. fila de datos
    datos = [("RAM", f"{m['ram']:.0f}", "%")]
    if m.get("vent"):
        datos.append(("VENTILADORES", f"{m['vent']:,.0f}".replace(",", "."), "rpm"))
    if m.get("bat") is not None:
        datos.append(("BATERÍA", f"{m['bat']}", "%"))
    fy0, fy1 = 344, 432
    ancho = (W - 2 * M) / len(datos)
    for i, (etq, val, uni) in enumerate(datos):
        x = M + i * ancho
        if i:
            d.line([x, fy0 + 6, x, fy1 - 6], fill=BASE["linea"], width=1)
        px = x + (16 if i else 6)
        espaciado(d, px, fy0 + 24, etq, ETQ(15), BASE["tinta2"], track=2)
        tam = 54  # achica el numero hasta que entre en su columna junto con la unidad
        while tam > 24 and d.textlength(val, font=NUM(tam)) + 6 + d.textlength(uni, font=TXT(22)) > ancho - 24:
            tam -= 2
        d.text((px, fy1 - 10), val, font=NUM(tam), fill=BASE["tinta"], anchor="ls")
        d.text((px + d.textlength(val, font=NUM(tam)) + 6, fy1 - 12), uni, font=TXT(22), fill=BASE["tinta2"],
               anchor="ls")

    # 3. ahora: juego o musica
    panel_ahora(img, d, (M, 446, W - M, H - 4), m.get("ahora"), cfg.get("estilo_juego", "logo"))
    return png(img)


def png(img):
    """Redondea todo a los 16 grises del Kindle (el texto suavizado incluido) y lo comprime."""
    out = io.BytesIO()
    img.point(lambda v: round(v / 17) * 17).save(out, "PNG", optimize=True)
    return out.getvalue()
