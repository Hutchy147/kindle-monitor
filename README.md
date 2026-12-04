<h1 align="center">kindle-monitor</h1>

<p align="center">
  <b>Tu Kindle viejo como monitor de temperaturas de la PC.</b><br>
  Sin liberarlo, sin cables, en 5 minutos. Y si lo podés liberar, a pantalla completa.
</p>

<p align="center">
  <a href="README.en.md">English</a> ·
  <a href="#solución-rápida-5-minutos">Solución rápida</a> ·
  <a href="#si-lo-podés-liberar">Liberarlo</a> ·
  <a href="#problemas-frecuentes">Problemas</a>
</p>

<p align="center">
  <img src="docs/img/pantalla-clara.png" width="260" alt="Tema claro: CPU y GPU grandes, RAM, ventiladores y música">
  &nbsp;
  <img src="docs/img/pantalla-oscura.png" width="260" alt="Tema oscuro">
  &nbsp;
  <img src="docs/img/gato.png" width="260" alt="Con la PC apagada: un gatito durmiendo">
</p>

---

## ¿Te pasa esto?

Tenés un Kindle 4 (o uno de esa época) en un cajón. Lo enchufás a la PC y **no aparece como disco**, con ningún cable. Buscás cómo liberarlo y todas las guías empiezan con «copiá estos archivos por USB».

Este repo es para eso. Hay dos caminos, y la PC hace lo mismo en los dos:

| | **A · Sin liberar** | **B · Liberado** |
|---|---|---|
| **Para quién** | USB roto o sin datos, o no querés tocar el sistema | El Kindle aparece como disco en la PC |
| **Qué usa** | Wi-Fi y el navegador experimental que ya trae | El jailbreak y un cliente que dibuja directo |
| **Pantalla** | 600×680 (arriba queda la barra del navegador) | 600×800, completa |
| **Tiempo** | 5 minutos | Una tarde |
| **Estado** | ✅ Probado en un Kindle 4 con firmware 4.1.3, andando todos los días | 🧪 Armado, sin probar en un dispositivo ([contame](../../issues) si lo probás) |

Si el USB no te anda, no pierdas tiempo con cables: andá directo al camino A.

## Qué muestra

- **CPU y GPU** en grande, con la máxima del día y el límite. Si pasa el límite, la casilla se invierte.
- **RAM y ventiladores.**
- **La música** que suena en Windows (Spotify, el navegador, lo que sea): canción, artista y tapa del disco.
- **El juego de Steam** que está abierto: portada, logo y minutos jugando, con las temperaturas en chico.
- **Tema claro, oscuro o mixto** (claro en reposo, oscuro jugando). Con un juego abierto elige solo el color en el que el logo se lee mejor.
- **Con la PC apagada,** un gatito durmiendo hasta que la prendés. Después vuelve solo.

<p align="center"><img src="docs/img/como-funciona.svg" width="720" alt="La PC mide y dibuja la pantalla; el Kindle pregunta cada 3 s si cambió algo y solo entonces baja la imagen"></p>

La PC hace todo el trabajo: mide, dibuja la pantalla en los 16 grises del Kindle y la sirve en tu red. El Kindle solo la muestra, y la baja únicamente cuando cambia algo que se ve.

## Solución rápida (5 minutos)

### 1 · En la PC (Windows, con Python 3)

```powershell
git clone https://github.com/Hutchy147/kindle-monitor
cd kindle-monitor\monitor
powershell -ExecutionPolicy Bypass -File instalar.ps1   # en una terminal de administrador
```

El instalador:
- instala `psutil` y `pillow`;
- abre el puerto 8765 **solo para tu red local**;
- deja el monitor arrancando con Windows, sin ventana.

Al final te muestra la dirección para el Kindle: `http://<IP-de-tu-PC>:8765/`.

### 2 · En el Kindle

1. Conectalo al mismo Wi-Fi que la PC.
2. *Menu → Experimental → Launch Browser* y abrí la dirección del paso anterior.
3. **Que la pantalla no se apague nunca.** Andá a la pantalla de inicio y, en la búsqueda, escribí `;debugOn` y Enter. Después, `~disableScreensaver` y Enter.

Listo. No hay que volver a tocarlo: si la página cambia en la PC, el Kindle se recarga solo.

> Si el Kindle se reinicia, repetí el paso 3. Los comandos se borran con el reinicio.

### Extras opcionales

| Para | Instalá |
|---|---|
| Temperatura de CPU y ventiladores | [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor): abrilo como administrador y activá *Options → Remote Web Server → Run*. Sin él, usa `nvidia-smi` para la GPU y la zona térmica de Windows. |
| Música con tapa del disco | `pip install winrt-runtime winrt-Windows.Media.Control winrt-Windows.Foundation winrt-Windows.Storage.Streams` |

## Si lo podés liberar

> 🧪 Esta parte la armé pero **no la pude probar**, porque mi Kindle tiene el USB roto. Si la probás, abrí un [issue](../../issues) y la marcamos como probada.

Liberado, el Kindle deja de usar el navegador: dibuja la imagen directo en la pantalla, completa y sin barra.

1. **Liberarlo.** Seguí la guía del [wiki de MobileRead para el Kindle 4 sin táctil](https://wiki.mobileread.com/wiki/Kindle4NTHacking). Antes, fijate tu versión de firmware (*Menu → Settings*, abajo de todo) y que la guía la soporte.
2. **Mostrar la imagen.** Instalá [kindle-dash](https://github.com/pascalw/kindle-dash): su autor lo probó en un Kindle 4 sin táctil. Baja una imagen de una dirección cada tanto y la dibuja a pantalla completa. Apuntalo a `http://<IP-de-tu-PC>:8765/pantalla.png`.
3. **Usar toda la pantalla.** En la PC, en `monitor\config.json`, poné `"alto": 800`.

Ya liberado, podés instalar [KOReader](https://kindlemodding.org/jailbreaking/post-jailbreak/koreader.html) para leer EPUB, PDF y cómics.

## Configuración

Copiá `monitor\config.ejemplo.json` como `monitor\config.json` y cambiá lo que quieras:

| Clave | Qué hace | Por defecto |
|---|---|---|
| `tema` | `"claro"`, `"oscuro"` o `"mixto"` | `"oscuro"` |
| `juegos` | color fijo por juego: `{"<appid o título>": "claro"}` | lo elige solo |
| `caliente_cpu`, `caliente_gpu` | límite en °C para invertir la casilla | `85`, `80` |
| `recarga_s` | cada cuántos segundos pregunta el Kindle si hay algo nuevo | `3` |
| `alto` | alto de la imagen: `680` con navegador, `800` liberado | `680` |
| `remoto` | dibujar con los datos de otra PC: `"http://<otra-PC>:8765/data.json"` | — |

Después de cambiarlo, reiniciá el monitor (o la PC).

## Problemas frecuentes

<details>
<summary><b>El Kindle no aparece en la PC por USB</b></summary>

Si probaste varios cables que sí pasan datos y en dos PC no aparece, lo más probable es que sea el conector micro-USB del Kindle: carga, pero no pasa datos. Con este repo no lo necesitás: usá el camino A, por Wi-Fi.
</details>

<details>
<summary><b>La página no carga en el Kindle</b></summary>

- Revisá que estén en la misma red Wi-Fi.
- Probá la dirección desde el celular: si tampoco carga, es el firewall. Corré `abrir-firewall.ps1` como administrador.
- Si la IP de la PC cambió, reservala en el router (DHCP fijo) para que no cambie más.
</details>

<details>
<summary><b>La pantalla se apaga sola o muestra el protector</b></summary>

Repetí `;debugOn` y `~disableScreensaver` en la búsqueda de la pantalla de inicio. Se borran cada vez que el Kindle se reinicia.
</details>

<details>
<summary><b>No muestra la temperatura de la CPU o los ventiladores</b></summary>

Windows no da esos datos sin ayuda. Abrí LibreHardwareMonitor como administrador con el servidor web activado (ver Extras opcionales).
</details>

<details>
<summary><b>¿Puedo ver videos o GIF?</b></summary>

El navegador del Kindle 4 no anima los GIF, y como mucho muestra unas 6 imágenes por segundo. Para un monitor alcanza de sobra; para video, no. Si querés probar igual, arrastrá un video sobre `hacer-video.bat` (necesita ffmpeg) y abrí `/video`.
</details>

## Lo que me costó descubrir

Todo esto ya está resuelto en el código. Lo dejo anotado para quien quiera tocarlo o llevarlo a otro dispositivo:

- **Los comandos ocultos.** `~help` y los demás solo andan después de `;debugOn`. `~disableScreensaver` es el que sirve. `~usbNetwork` y `~exec` no hicieron nada en el 4.1.3.
- **Velocidad máxima: 6,2 imágenes por segundo** a pantalla completa, medida con una prueba de 15 s (`/prueba/iniciar` desde la PC).
- **El puntero volvía al centro** cada vez que cambiaba la imagen. La solución fue tener dos imágenes encimadas: la nueva se carga en la oculta y solo se cambia cuál se ve, así el navegador no reacomoda la página.
- **Con la PC apagada, el pedido no falla: se queda colgado**, así que esperar un error no sirve. La página cuenta 10 s sin respuesta y muestra el gatito, que ya viene dentro de la página: no necesita red.
- **No redibujar de más.** La temperatura de los Ryzen salta ±5° cada pocos segundos. Se usa la mediana de 30 s, y solo se redibuja si cambia algo que se ve: 3°, 15 % de uso, un cruce de límite, otro juego u otra canción. Si no, cada 5 minutos.
- **El color de cada juego** se elige midiendo el contraste del logo sobre fondo blanco y sobre negro, y gana el que se lee mejor.

## Cómo está hecho

```
monitor/
├── server.py        servidor HTTP: mide, decide cuándo redibujar y sirve la página
├── dibujo.py        dibuja la pantalla en los 16 grises del Kindle 4 (Pillow)
├── ahora.py         juego de Steam abierto y música que suena en Windows
├── gato.py          el gatito de PC apagada
├── instalar.ps1     instalación en un paso
└── fuentes/         IBM Plex Sans y Mono (licencia OFL)
```

| Ruta | Qué devuelve |
|---|---|
| `/` | la página para el Kindle |
| `/pantalla.png` | la pantalla dibujada (la que usa el camino B) |
| `/data.json` | los valores medidos, con las máximas del día |
| `/estado` | lo que consulta el Kindle cada 3 s |
| `/prueba/iniciar` | prueba de velocidad (solo desde la misma PC) |

## Licencia

El código es [MIT](LICENSE). Las fuentes IBM Plex van con su licencia [OFL](monitor/fuentes/LICENSE.txt).
