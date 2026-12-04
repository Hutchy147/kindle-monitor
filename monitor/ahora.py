"""Que esta pasando en la PC: el juego abierto y la musica que suena.

leer() devuelve {"juego": {...} | None, "musica": {...} | None}.
- Juego: Steam (registro RunningAppID) y, si no, la app en pantalla completa
  que no sea un navegador ni un reproductor.
- Musica: los controles multimedia de Windows (Spotify, YouTube en el navegador, etc.).
  Necesita: pip install winrt-runtime winrt-Windows.Media.Control winrt-Windows.Foundation
  y, para la tapa del disco, winrt-Windows.Storage.Streams (sin ese paquete, sale sin tapa).
"""
import asyncio
import ctypes
import hashlib
import pathlib
import tempfile
import time
import winreg
from ctypes import wintypes

import psutil

NO_JUEGOS = {"explorer.exe", "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe",
             "vlc.exe", "spotify.exe", "applicationframehost.exe", "searchhost.exe", "shellexperiencehost.exe",
             "lockapp.exe", "textinputhost.exe", "steamwebhelper.exe", "pythonw.exe", "python.exe"}
_desde = {}  # juego -> cuando lo vimos por primera vez
u32 = ctypes.windll.user32


def _steam():
    """(appid, nombre) del juego de Steam que esta corriendo, o None."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            app = winreg.QueryValueEx(k, "RunningAppID")[0]
        if not app:
            return None
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Valve\Steam\Apps\{app}") as k:
            return app, winreg.QueryValueEx(k, "Name")[0]
    except OSError:
        return None


def imagenes_steam(appid):
    """Logo y portada del juego desde el cache local de Steam (sin internet)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            base = pathlib.Path(winreg.QueryValueEx(k, "SteamPath")[0]) / "appcache" / "librarycache" / str(appid)
    except OSError:
        return {}
    out = {}
    for clave, nombre in (("logo", "logo.png"), ("portada", "library_hero.jpg")):
        encontrado = next(base.rglob(nombre), None) if base.is_dir() else None
        if encontrado:
            out[clave] = str(encontrado)
    return out


def _pantalla_completa():
    """(titulo, nombre_proceso, inicio) de la ventana de adelante si ocupa todo su monitor."""
    hwnd = u32.GetForegroundWindow()
    if not hwnd:
        return None
    r = wintypes.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
    u32.GetMonitorInfoW(u32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi))
    m = mi.rcMonitor
    if (r.left, r.top, r.right, r.bottom) != (m.left, m.top, m.right, m.bottom):
        return None
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        p = psutil.Process(pid.value)
        nombre, inicio = p.name(), p.create_time()
    except psutil.Error:
        return None
    if nombre.lower() in NO_JUEGOS:
        return None
    buf = ctypes.create_unicode_buffer(256)
    u32.GetWindowTextW(hwnd, buf, 256)
    return (buf.value or nombre.rsplit(".", 1)[0]), inicio


def juego():
    steam = _steam()
    nombre, imagenes, inicio = (steam[1], imagenes_steam(steam[0]), None) if steam else (None, {}, None)
    if not nombre:
        pc = _pantalla_completa()
        if pc:
            nombre, inicio = pc
    if not nombre:
        _desde.clear()
        return None
    inicio = inicio or _desde.setdefault(nombre, time.time())
    return {"titulo": nombre, "appid": steam[0] if steam else None, "minutos": int((time.time() - inicio) // 60),
            **imagenes}


async def _musica():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
    s = (await M.request_async()).get_current_session()
    if not s or int(s.get_playback_info().playback_status) != 4:  # 4 = reproduciendo
        return None
    p = await s.try_get_media_properties_async()
    if not p.title:
        return None
    aumid = s.source_app_user_model_id  # Store: "SpotifyAB.SpotifyMusic_xxx!Spotify"; escritorio: "Spotify.exe"
    app = aumid.split("!")[-1] if "!" in aumid else aumid.split("\\")[-1].removesuffix(".exe")
    clave = f"{p.title}|{p.artist}"
    if _tapa.get("clave") != clave:  # la tapa se lee una vez por cancion, no cada 5 s
        _tapa.update(clave=clave, ruta=await _guardar_tapa(p.thumbnail, clave))
    return {"titulo": p.title, "artista": p.artist or "", "app": app, "tapa": _tapa["ruta"]}


_tapa = {}
TAPAS = pathlib.Path(tempfile.gettempdir()) / "kindle-monitor-tapas"


async def _guardar_tapa(ref, clave):
    """Guarda la tapa del disco en un archivo temporal y devuelve su ruta (o None si no hay)."""
    if not ref:
        return None
    try:
        from winrt.windows.storage.streams import DataReader
        st = await ref.open_read_async()
        r = DataReader(st.get_input_stream_at(0))
        n = await r.load_async(st.size)
        datos = bytes(r.read_buffer(n))
    except Exception:
        return None
    if not datos:
        return None
    TAPAS.mkdir(exist_ok=True)
    for viejo in TAPAS.glob("*.img"):  # solo queda la de la cancion actual
        viejo.unlink(missing_ok=True)
    ruta = TAPAS / (hashlib.md5(clave.encode("utf-8")).hexdigest() + ".img")
    ruta.write_bytes(datos)
    return str(ruta)


def musica():
    try:
        return asyncio.run(_musica())
    except Exception:  # sin winrt o sin sesion multimedia
        return None


def leer():
    return {"juego": juego(), "musica": musica()}
