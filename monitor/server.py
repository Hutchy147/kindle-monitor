"""Monitor de temperaturas de la PC para el navegador experimental del Kindle 4.

La PC dibuja toda la pantalla como un PNG en grises de 600x680 (800 en un Kindle liberado) y la sirve en la red local:
  /              pagina que muestra la pantalla y se recarga sola (abrir esta en el Kindle)
  /pantalla.png  la pantalla dibujada
  /data.json     los valores actuales
  /video         cuadros sueltos de cuadros/ pasados con JS (los arma hacer-video.bat)
Fuentes de temperatura, en orden: LibreHardwareMonitor (servidor web en el puerto 8085),
nvidia-smi y la zona termica de Windows.
Uso: python server.py [puerto]   (por defecto 8765)
"""
import ctypes
import io
import hashlib
import json
import pathlib
import re
import shutil
import socket
import statistics
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from collections import deque
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psutil

import ahora
import dibujo
import gato

AQUI = pathlib.Path(__file__).parent
CONFIG = {  # se puede pisar con config.json al lado de este archivo
    "nombre": socket.gethostname(),
    "puerto": 8765,
    "recarga_s": 3,        # cada cuanto pregunta el Kindle si hay algo nuevo (/estado, unos bytes)
    "refresco_max_s": 300, # aunque no cambie nada visible, redibuja cada tanto (grafico, minutos jugando)
    "muestra_s": 5,        # cada cuanto mide la PC
    "ancho": 600, "alto": 680,  # 680: lo que entra debajo de la barra del navegador del Kindle 4
    "caliente_cpu": 85, "caliente_gpu": 80,
    "lhm_url": "http://127.0.0.1:8085/data.json",
}
if (AQUI / "config.json").exists():
    CONFIG.update(json.loads((AQUI / "config.json").read_text(encoding="utf-8")))
if len(sys.argv) > 1:
    CONFIG["puerto"] = int(sys.argv[1])

HISTORIA = deque(maxlen=600 // CONFIG["muestra_s"])  # 10 minutos
CUADROS = AQUI / "cuadros"
VIDEO_MS = 250
SIN_VENTANA = 0x08000000  # CREATE_NO_WINDOW, para que nvidia-smi no abra consolas con pythonw


# --- Zona termica de Windows por PDH (nombre en ingles: anda con Windows en cualquier idioma) ---
class PdhTemp:
    def __init__(self):
        self.pdh = ctypes.WinDLL("pdh.dll")
        for f in ("PdhOpenQueryW", "PdhAddEnglishCounterW", "PdhCollectQueryData", "PdhGetFormattedCounterArrayW"):
            getattr(self.pdh, f).restype = wintypes.DWORD
        self.q, self.c = ctypes.c_void_p(), ctypes.c_void_p()
        if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.q)) or self.pdh.PdhAddEnglishCounterW(
                self.q, r"\Thermal Zone Information(*)\High Precision Temperature", None, ctypes.byref(self.c)):
            raise OSError("sin zona termica")
        self.pdh.PdhCollectQueryData(self.q)

    def leer(self):
        class Valor(ctypes.Structure):
            _fields_ = [("estado", wintypes.DWORD), ("v", ctypes.c_double)]

        class Item(ctypes.Structure):
            _fields_ = [("nombre", ctypes.c_wchar_p), ("valor", Valor)]

        self.pdh.PdhCollectQueryData(self.q)
        tam, n = wintypes.DWORD(0), wintypes.DWORD(0)
        if self.pdh.PdhGetFormattedCounterArrayW(self.c, 0x200, ctypes.byref(tam), ctypes.byref(n), None) != 0x800007D2:
            return None
        buf = ctypes.create_string_buffer(tam.value)
        if self.pdh.PdhGetFormattedCounterArrayW(self.c, 0x200, ctypes.byref(tam), ctypes.byref(n), buf):
            return None
        items = ctypes.cast(buf, ctypes.POINTER(Item))
        temps = [items[i].valor.v / 10 - 273.15 for i in range(n.value)]
        return max(temps) if temps else None


try:
    ZONA = PdhTemp()
except OSError:
    ZONA = None


# --- LibreHardwareMonitor: recorre el arbol de data.json ---
def _num(texto):
    try:
        return float(str(texto).split()[0].replace(",", "."))
    except (ValueError, IndexError):
        return None


def leer_lhm():
    try:
        with urllib.request.urlopen(CONFIG["lhm_url"], timeout=1) as r:
            arbol = json.load(r)
    except Exception:
        return {}
    out = {}

    def sensores(nodo, grupo=""):
        for h in nodo.get("Children", []):
            g = h.get("Text", "") if h.get("Value", "") in ("", None) else grupo
            if h.get("Value") not in ("", None):
                yield g, h.get("Text", ""), h.get("Value", "")
            yield from sensores(h, g)

    def tipo(nodo):
        img = nodo.get("ImageURL", "").lower()
        if "cpu" in img:
            return "cpu"
        if any(x in img for x in ("nvidia", "ati", "amd", "intel")):
            return "gpu"
        if "hdd" in img or "ssd" in img:
            return "disco"
        return None

    def buscar(nodo):
        for h in nodo.get("Children", []):
            t = tipo(h)
            if t and t not in out:
                temps, cargas = {}, {}
                for grupo, nombre, valor in sensores(h):
                    v = _num(valor)
                    if v is None:
                        continue
                    if "°C" in valor:
                        temps[nombre] = v
                    elif valor.strip().endswith("%") and grupo.lower().startswith("load"):
                        cargas[nombre] = v
                # fuera los umbrales (un SSD informa "Warning/Critical Temperature" en °C y no es su temperatura)
                temps = {k: v for k, v in temps.items()
                         if not any(x in k.lower() for x in ("warning", "critical", "limit", "threshold"))}
                if temps:
                    pref = [k for k in ("CPU Package", "Core (Tctl/Tdie)", "GPU Core", "Core Max",
                                        "Composite Temperature", "Temperature") if k in temps]
                    out[t] = {"nombre": h.get("Text", ""), "temp": temps[pref[0]] if pref else (min if t == "disco" else max)(temps.values()),
                              "uso": cargas.get("CPU Total", cargas.get("GPU Core"))}
            buscar(h)

    buscar(arbol)
    rpm = [_num(v) for _, _, v in sensores(arbol) if str(v).strip().endswith("RPM")]
    rpm = [r for r in rpm if r]
    if out and rpm:
        out["vent"] = max(rpm)
    return out


def leer_nvidia():
    if not shutil.which("nvidia-smi"):
        return None
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,temperature.gpu,utilization.gpu",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3,
                           creationflags=SIN_VENTANA)
        nombre, temp, uso = [x.strip() for x in r.stdout.splitlines()[0].split(",")]
        return {"nombre": nombre, "temp": float(temp), "uso": float(uso)}
    except Exception:
        return None


def medir():
    if CONFIG.get("remoto"):  # modo diseño: dibuja con los datos de otra PC (su /data.json)
        with urllib.request.urlopen(CONFIG["remoto"], timeout=3) as r:
            return json.load(r)
    lhm = leer_lhm()
    cpu = lhm.get("cpu") or {}
    gpu = lhm.get("gpu") or leer_nvidia() or {}
    fuente = "LibreHardwareMonitor" if lhm else ("nvidia-smi" if gpu else "Windows")
    if cpu.get("temp") is None and ZONA:
        cpu = {"nombre": "zona térmica", "temp": ZONA.leer()}
    bat = psutil.sensors_battery()
    try:
        actividad = ahora.leer()
    except Exception:
        actividad = {"juego": None, "musica": None}
    return {
        "ahora": actividad,
        "hora": time.strftime("%H:%M:%S"),
        "cpu_nombre": cpu.get("nombre"),
        "vent": lhm.get("vent"),
        "cpu_temp": cpu.get("temp"),
        "cpu_uso": cpu.get("uso") if cpu.get("uso") is not None else psutil.cpu_percent(),
        "gpu_temp": gpu.get("temp"), "gpu_uso": gpu.get("uso"), "gpu_nombre": gpu.get("nombre"),
        "disco_temp": (lhm.get("disco") or {}).get("temp"),
        "ram": psutil.virtual_memory().percent,
        "bat": None if bat is None else round(bat.percent),
        "enchufada": None if bat is None else bat.power_plugged,
        "fuente": fuente,
    }


def bucle_medicion():
    psutil.cpu_percent()
    while True:
        try:
            HISTORIA.append(medir())
            anotar_maximas()
        except Exception as e:  # una falla de un sensor no tiene que tirar el servidor
            print("medicion:", e, flush=True)
        time.sleep(CONFIG["muestra_s"])


# --- Dibujo de la pantalla: ver dibujo.py ---
# La tinta electronica parpadea con cada imagen nueva: el Kindle solo la baja cuando cambia algo que se ve.
VISTA = {"n": 0, "ref": None, "t": 0.0}
_vista_lock = threading.Lock()


def _difiere(a, b, umbral):
    if a is None or b is None:
        return (a is None) != (b is None)
    return abs(a - b) >= umbral


def cambio_visible(m, ref):
    if ref is None:
        return True
    for k, u in (("cpu_temp", 3), ("gpu_temp", 3), ("cpu_uso", 15), ("gpu_uso", 15), ("ram", 5), ("vent", 150)):
        if _difiere(m.get(k), ref.get(k), u):
            return True
    for k, lim in (("cpu_temp", "caliente_cpu"), ("gpu_temp", "caliente_gpu")):  # cruzar el limite, siempre
        if ((m.get(k) or 0) >= CONFIG[lim]) != ((ref.get(k) or 0) >= CONFIG[lim]):
            return True
    if m.get("bat") != ref.get("bat"):
        return True
    a, b = m.get("ahora") or {}, ref.get("ahora") or {}
    titulo = lambda x: (x or {}).get("titulo")
    musica = lambda x: ((x or {}).get("titulo"), (x or {}).get("artista"))
    return titulo(a.get("juego")) != titulo(b.get("juego")) or musica(a.get("musica")) != musica(b.get("musica"))


MAXIMAS = {"dia": None}


def anotar_maximas():
    """Maxima del dia de CPU y GPU, sobre la mediana de 30 s (sin los picos sueltos del sensor)."""
    hoy = time.strftime("%Y-%m-%d")
    if MAXIMAS["dia"] != hoy:
        MAXIMAS.clear()
        MAXIMAS["dia"] = hoy
    m = suavizado()
    for k in ("cpu_temp", "gpu_temp"):
        if m.get(k) is not None:
            MAXIMAS[k] = max(MAXIMAS.get(k, m[k]), m[k])


def suavizado():
    """La ultima medicion con temperaturas y usos como mediana de los ultimos 30 s: el "CPU Package" de los
    Ryzen salta +-5 grados cada 5 s en reposo, y sin esto el Kindle redibujaria a cada rato."""
    if not HISTORIA:
        return medir()
    m = dict(HISTORIA[-1])
    ultimas = list(HISTORIA)[-6:]
    for k in ("cpu_temp", "gpu_temp", "cpu_uso", "gpu_uso", "vent"):
        vals = [h.get(k) for h in ultimas if h.get(k) is not None]
        if vals:
            m[k] = statistics.median(vals)
    m["cpu_max"], m["gpu_max"] = MAXIMAS.get("cpu_temp"), MAXIMAS.get("gpu_temp")
    return m


def estado():
    """Numero de la pantalla vigente: sube cuando hay que redibujar."""
    m = suavizado()
    with _vista_lock:
        if cambio_visible(m, VISTA["ref"]) or time.time() - VISTA["t"] >= CONFIG["refresco_max_s"]:
            VISTA.update(n=VISTA["n"] + 1, ref=m, t=time.time())
        return VISTA["n"]


def pantalla():
    estado()
    m = VISTA["ref"]  # lo mismo que decidio el redibujo
    return dibujo.pantalla(m, historia_suave(), CONFIG, HISTORIA.maxlen)


def historia_suave():
    """El grafico de 10 min con mediana movil de 3 muestras: sin los dientes del CPU Package."""
    h = list(HISTORIA)
    out = []
    for i, x in enumerate(h):
        y = dict(x)
        for k in ("cpu_temp", "gpu_temp"):
            vals = [v.get(k) for v in h[max(0, i - 2):i + 1] if v.get(k) is not None]
            if vals:
                y[k] = statistics.median(vals)
        out.append(y)
    return out


# La pagina queda fija. Cada recarga_s, JS pregunta /estado (unos bytes) y baja la imagen solo si cambio:
# menos parpadeo de la tinta. Si la PC se apaga, queda la ultima pantalla con un aviso, y cuando vuelve
# sigue sola. JS viejo a proposito (navegador del Kindle 4). Sin JS, la recarga de <noscript> hace de respaldo.
PAGINA = ('<html><head><title>{n}</title><noscript><meta http-equiv="refresh" content="60"></noscript></head>'
          '<body style="margin:0;background:#fff">'
          # dos imagenes encimadas: la nueva se carga en la oculta y se cambia solo la visibilidad, sin tocar el
          # layout, para ver si asi el navegador deja de llevar el puntero al centro en cada actualizacion
          '<div style="position:relative;width:{w}px;height:{h}px">'
          '<img id="p0" src="/pantalla.png?{ts}" width="{w}" height="{h}" style="position:absolute;left:0;top:0">'
          '<img id="p1" width="{w}" height="{h}" style="position:absolute;left:0;top:0;visibility:hidden"></div>'
          '<div id="r" style="display:none;position:absolute;left:0;top:230px;width:{w}px;background:#000;'
          'color:#fff;font:bold 44px sans-serif;text-align:center;padding:30px 0"></div>'
          # /estado responde "<pantalla> <version de esta pagina> <prueba>": si la pagina cambio, se recarga sola
          '<script>var q=[document.getElementById("p0"),document.getElementById("p1")],c=0,r=document.getElementById("r"),'
          'v="{v}",VER="{ver}",hecha="0",enprueba=0,ok=0,G={g},ult=new Date().getTime(),dorm=0,fr=0,x=null;'
          'function ahora(){{return new Date().getTime();}}'
          # pone src en la oculta y, cuando cargo (o a los 2 s si onload no llega), la muestra y oculta la otra
          'function poner(s){{var o=q[1-c],hecho=0;function sw(){{if(hecho)return;hecho=1;'
          'o.style.visibility="visible";q[c].style.visibility="hidden";c=1-c;}}'
          'o.onload=sw;o.src=s;setTimeout(sw,2000);}}'
          'function img(e){{var n=new Image();n.onload=function(){{poner(n.src);v=e;ok++;if(ok>=300)location.reload();}};'
          'n.src="/pantalla.png?"+ahora();}}'
          # prueba de velocidad: imagenes de pantalla completa una tras otra durante 15 s, lo mas rapido posible
          'function prueba(id){{hecha=id;enprueba=1;r.style.display="none";var k=0,t0=ahora();'
          'function sig(){{var n=new Image();n.onload=function(){{q[c].src=n.src;k++;if(ahora()-t0<15000)setTimeout(sig,0);'
          'else fin(k,ahora()-t0);}};n.onerror=function(){{fin(k,ahora()-t0);}};n.src="/prueba.png?k="+k+"&t="+ahora();}}'
          'sig();}}'
          'function fin(k,ms){{var f=Math.round(k*10000/ms)/10;r.innerHTML=f+" imágenes por segundo<br>"+k+" en "+'
          'Math.round(ms/1000)+" s";r.style.display="block";var x=new XMLHttpRequest();'
          'x.open("GET","/resultado?id="+hecha+"&k="+k+"&ms="+ms,true);x.send(null);'
          'setTimeout(function(){{r.style.display="none";enprueba=0;v="";}},60000);}}'
          # PC apagada: si /estado no contesta bien en 10 s, gatito durmiendo fijo, con una imagen que ya esta en
          # la pagina (data: URI, sin red). Cada consulta colgada se aborta: el navegador del K4 no avisa el error.
          'function gato(){{if(dorm)poner(G[0]);}}'
          'function t(){{if(enprueba)return;if(!dorm&&ahora()-ult>10000){{dorm=1;gato();}}'
          'if(x&&x.readyState!=4){{x.onreadystatechange=null;try{{x.abort();}}catch(e){{}}}}'
          'var y=new XMLHttpRequest();x=y;y.onreadystatechange=function(){{'
          'if(y.readyState!=4||y.status!=200)return;'
          'ult=ahora();if(dorm){{dorm=0;v="";}}'
          'var s=y.responseText.split(" ");if(s[1]&&s[1]!=VER){{location.reload();return;}}'
          'if(s[2]&&s[2]!="0"&&s[2]!=hecha){{prueba(s[2]);return;}}'
          'if(s[0]!=v)img(s[0]);}};'
          'y.open("GET","/estado?nv=1&t="+ahora(),true);y.send(null);}}'
          'setInterval(t,{r}000);</script>'
          '</body></html>')
GATO = json.dumps(gato.cuadros(CONFIG["ancho"], CONFIG["alto"], 1))  # el gatito, fijo (en bucle se veia feo)
VERSION_PAGINA = hashlib.md5((PAGINA + str(CONFIG["recarga_s"])).encode()).hexdigest()[:8]

# Prueba de velocidad del Kindle: se dispara desde la PC (GET /prueba/iniciar, solo localhost); la pagina
# del Kindle la ve en /estado, la corre y manda el resultado a /resultado.
PRUEBA = {"id": 0, "resultado": None}
if "--prueba" in sys.argv:  # armada desde el arranque: la corre la primera pagina nueva que cargue el Kindle
    PRUEBA["id"] = int(time.time())


def estado_texto():
    return f"{estado()} {VERSION_PAGINA} {PRUEBA['id']}"


def imagen_prueba(k):
    from PIL import Image, ImageDraw
    img = Image.new("L", (CONFIG["ancho"], CONFIG["alto"]), 255)
    d = ImageDraw.Draw(img)
    d.text((CONFIG["ancho"] / 2, 120), "PRUEBA DE VELOCIDAD", font=dibujo.ETQ(26), fill=0, anchor="mm")
    d.text((CONFIG["ancho"] / 2, CONFIG["alto"] / 2 + 40), str(k), font=dibujo.NUM(300), fill=0, anchor="mm")
    out = io.BytesIO()
    img.save(out, "PNG", compress_level=1)
    return out.getvalue()


class Handler(BaseHTTPRequestHandler):
    def enviar(self, cuerpo, tipo):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "max-age=3600" if self.path.startswith("/cuadros/") else "no-store")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta == "/":
            html = PAGINA.format(r=CONFIG["recarga_s"], n=CONFIG["nombre"], ts=int(time.time()), v=estado(),
                                 ver=VERSION_PAGINA,
                                 w=CONFIG["ancho"], h=CONFIG["alto"], g=GATO)
            self.enviar(html.encode("utf-8"), "text/html; charset=utf-8")
        elif ruta == "/estado":
            if "nv=1" in self.path:
                self.enviar(estado_texto().encode(), "text/plain")
            else:
                # pagina vieja (sin recarga sola): una respuesta distinta cada vez le hace bajar una imagen por
                # consulta, y esa pagina se recarga sola a las 100 imagenes -> pasa a la nueva sin tocar el Kindle
                self.enviar(str(time.time_ns()).encode(), "text/plain")
        elif ruta == "/prueba.png":
            q = urllib.parse.parse_qs(self.path.partition("?")[2])
            self.enviar(imagen_prueba(int((q.get("k") or ["0"])[0] or 0)), "image/png")
        elif ruta == "/resultado":
            q = {k: v[0] for k, v in urllib.parse.parse_qs(self.path.partition("?")[2]).items()}
            try:
                k, ms = int(q["k"]), int(q["ms"])
                PRUEBA["resultado"] = {"id": q.get("id"), "imagenes": k, "ms": ms, "por_segundo": round(k * 1000 / ms, 2),
                                       "hora": time.strftime("%H:%M:%S")}
                PRUEBA["id"] = 0
                (AQUI / "prueba-velocidad.txt").write_text(json.dumps(PRUEBA["resultado"]), encoding="utf-8")
                print("prueba de velocidad:", PRUEBA["resultado"], flush=True)
            except (KeyError, ValueError, ZeroDivisionError):
                pass
            self.enviar(b"ok", "text/plain")
        elif ruta in ("/prueba/iniciar", "/prueba/estado") and self.client_address[0] == "127.0.0.1":
            if ruta == "/prueba/iniciar":
                PRUEBA.update(id=int(time.time()), resultado=None)
            self.enviar(json.dumps(PRUEBA).encode(), "application/json")
        elif ruta == "/pantalla.png":
            self.enviar(pantalla(), "image/png")
        elif ruta == "/data.json":
            m = dict(HISTORIA[-1]) if HISTORIA else medir()
            m["cpu_max"], m["gpu_max"] = MAXIMAS.get("cpu_temp"), MAXIMAS.get("gpu_temp")
            self.enviar(json.dumps(m, ensure_ascii=False).encode("utf-8"), "application/json")
        elif ruta == "/video":
            # El navegador del Kindle 4 no anima GIF: pasamos los cuadros a mano con JS.
            n = len(list(CUADROS.glob("*.png")))
            html = ('<html><body style="margin:0;background:#fff;text-align:center"><img id="v" src="/cuadros/00.png">'
                    '<script>var n=%d,i=0,ms=%d,c=[];for(var k=0;k<n;k++){c[k]=new Image();'
                    'c[k].src="/cuadros/"+(k<10?"0":"")+k+".png";}'
                    'setInterval(function(){i=(i+1)%%n;document.getElementById("v").src=c[i].src;},ms);'
                    '</script></body></html>') % (n, VIDEO_MS)
            self.enviar(html.encode(), "text/html")
        elif ruta.startswith("/cuadros/") and re.fullmatch(r"\d{2,4}\.png", ruta[9:]) and (CUADROS / ruta[9:]).is_file():
            # solo nombres como 07.png: en Windows "\" y "C:\..." tambien son rutas, no alcanza con rechazar "/"
            self.enviar((CUADROS / ruta[9:]).read_bytes(), "image/png")
        else:
            self.send_error(404)

    def log_message(self, *a):
        pass


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.0.1", 1))  # no manda nada; solo elige la interfaz
        return s.getsockname()[0]
    finally:
        s.close()


if __name__ == "__main__":
    threading.Thread(target=bucle_medicion, daemon=True).start()
    print(f"Monitor listo. En el Kindle abrí:  http://{ip_local()}:{CONFIG['puerto']}/", flush=True)
    ThreadingHTTPServer(("0.0.0.0", CONFIG["puerto"]), Handler).serve_forever()
