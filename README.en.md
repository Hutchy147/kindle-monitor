<h1 align="center">kindle-monitor</h1>

<p align="center">
  <b>Turn your old Kindle into a PC temperature monitor.</b><br>
  No jailbreak, no cables, 5 minutes. And full screen if you can jailbreak it.
</p>

<p align="center">
  <a href="README.md">Español</a> ·
  <a href="#quick-fix-5-minutes">Quick fix</a> ·
  <a href="#if-you-can-jailbreak-it">Jailbreak</a> ·
  <a href="#troubleshooting">Troubleshooting</a>
</p>

<p align="center">
  <img src="docs/img/pantalla-clara.png" width="260" alt="Light theme: big CPU and GPU, RAM, fans and music">
  &nbsp;
  <img src="docs/img/pantalla-oscura.png" width="260" alt="Dark theme">
  &nbsp;
  <img src="docs/img/gato.png" width="260" alt="PC off: a sleeping kitten">
</p>

> The on-screen labels and the code are in Spanish (CPU/GPU numbers need no translation).

---

## Sound familiar?

You have a Kindle 4 (or one from that era) in a drawer. You plug it into your PC and **it doesn't show up as a drive**, whatever cable you use. You look up how to jailbreak it and every guide starts with "copy these files over USB".

This repo is for that. There are two paths, and the PC side is the same for both:

| | **A · No jailbreak** | **B · Jailbroken** |
|---|---|---|
| **Who it's for** | Broken or charge-only USB, or you don't want to touch the system | The Kindle shows up as a drive |
| **Uses** | Wi-Fi and the built-in experimental browser | The jailbreak plus a client that draws directly |
| **Screen** | 600×680 (the browser bar takes the top) | 600×800, full screen |
| **Time** | 5 minutes | An afternoon |
| **Status** | ✅ Tested on a Kindle 4 with firmware 4.1.3, running daily | 🧪 Ready but not tested on a device ([tell me](../../issues) if you try it) |

If your USB doesn't work, don't waste time on cables: go straight to path A.

## What it shows

- **CPU and GPU** in big numbers, with today's max and the limit. Past the limit, the box inverts.
- **RAM and fans.**
- **Whatever music is playing** on Windows (Spotify, the browser, anything): song, artist and album art.
- **The Steam game** that's running: cover art, logo and minutes played, with small temperatures.
- **Light, dark or mixed theme** (light when idle, dark while gaming). With a game open it picks the color where the logo reads best.
- **When the PC is off,** a sleeping kitten until you turn it back on. Then it comes back by itself.

<p align="center"><img src="docs/img/como-funciona.svg" width="720" alt="The PC measures and draws the screen; the Kindle asks every 3 s whether anything changed and only then downloads the image"></p>

The PC does all the work: it measures, draws the screen in the Kindle's 16 grays and serves it on your network. The Kindle only shows it, and only downloads it when something visible changes.

## Quick fix (5 minutes)

### 1 · On the PC (Windows, Python 3)

```powershell
git clone https://github.com/Hutchy147/kindle-monitor
cd kindle-monitor\monitor
powershell -ExecutionPolicy Bypass -File instalar.ps1   # in an administrator terminal
```

The installer:
- installs `psutil` and `pillow`;
- opens port 8765 **for your local network only**;
- makes the monitor start with Windows, with no window.

At the end it prints the address for the Kindle: `http://<your-PC-IP>:8765/`.

### 2 · On the Kindle

1. Connect it to the same Wi-Fi as the PC.
2. *Menu → Experimental → Launch Browser* and open the address from step 1.
3. **Keep the screen from ever turning off.** On the home screen, type `;debugOn` in the search box and press Enter. Then type `~disableScreensaver` and press Enter.

Done. You never have to touch it again: if the page changes on the PC, the Kindle reloads by itself.

> If the Kindle restarts, repeat step 3. The commands are cleared on reboot.

### Optional extras

| For | Install |
|---|---|
| CPU temperature and fans | [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor): run it as administrator and turn on *Options → Remote Web Server → Run*. Without it, the monitor uses `nvidia-smi` for the GPU and the Windows thermal zone. |
| Music with album art | `pip install winrt-runtime winrt-Windows.Media.Control winrt-Windows.Foundation winrt-Windows.Storage.Streams` |

## If you can jailbreak it

> 🧪 I put this part together but **couldn't test it**, because my Kindle's USB is broken. If you try it, open an [issue](../../issues) and we'll mark it as tested.

Once jailbroken, the Kindle stops using the browser: it draws the image straight to the screen, full size and with no bar.

1. **Jailbreak it.** Follow the [MobileRead wiki guide for the Kindle 4 Non-Touch](https://wiki.mobileread.com/wiki/Kindle4NTHacking). First, check your firmware version (*Menu → Settings*, at the bottom) and make sure the guide supports it.
2. **Show the image.** Install [kindle-dash](https://github.com/pascalw/kindle-dash): its author tested it on a Kindle 4 Non-Touch. It downloads an image from an address every so often and draws it full screen. Point it at `http://<your-PC-IP>:8765/pantalla.png`.
3. **Use the whole screen.** On the PC, set `"alto": 800` in `monitor\config.json`.

Once it's jailbroken you can also install [KOReader](https://kindlemodding.org/jailbreaking/post-jailbreak/koreader.html) to read EPUB, PDF and comics.

## Configuration

Copy `monitor\config.ejemplo.json` to `monitor\config.json` and change what you want:

| Key | What it does | Default |
|---|---|---|
| `tema` | `"claro"` (light), `"oscuro"` (dark) or `"mixto"` (mixed) | `"oscuro"` |
| `juegos` | fixed color per game: `{"<appid or title>": "claro"}` | picked automatically |
| `caliente_cpu`, `caliente_gpu` | limit in °C that inverts the box | `85`, `80` |
| `recarga_s` | how often, in seconds, the Kindle asks for changes | `3` |
| `alto` | image height: `680` with the browser, `800` jailbroken | `680` |
| `remoto` | draw with another PC's data: `"http://<other-PC>:8765/data.json"` | — |

After changing it, restart the monitor (or the PC).

## Troubleshooting

<details>
<summary><b>The Kindle doesn't show up over USB</b></summary>

If you tried several cables that do carry data, on two PCs, and it still doesn't show up, the Kindle's micro-USB port is the most likely cause: it charges, but it doesn't carry data. With this repo you don't need it: use path A, over Wi-Fi.
</details>

<details>
<summary><b>The page doesn't load on the Kindle</b></summary>

- Check that both are on the same Wi-Fi network.
- Open the address on your phone: if it doesn't load there either, it's the firewall. Run `abrir-firewall.ps1` as administrator.
- If the PC's IP changed, reserve it in your router (static DHCP) so it stays the same.
</details>

<details>
<summary><b>The screen turns off or shows the screensaver</b></summary>

Repeat `;debugOn` and `~disableScreensaver` in the home screen search box. They are cleared every time the Kindle restarts.
</details>

<details>
<summary><b>CPU temperature or fans don't show up</b></summary>

Windows doesn't expose that data without help. Run LibreHardwareMonitor as administrator with the web server turned on (see Optional extras).
</details>

<details>
<summary><b>Can it play videos or GIFs?</b></summary>

The Kindle 4 browser doesn't animate GIFs, and it tops out at about 6 images per second. That's plenty for a monitor, but not for video. If you want to try anyway, drag a video onto `hacer-video.bat` (needs ffmpeg) and open `/video`.
</details>

## Things that took me a while to figure out

All of this is already handled in the code. I'm writing it down for anyone who wants to change it or port it to another device:

- **The hidden commands.** `~help` and the rest only work after `;debugOn`. `~disableScreensaver` is the one that matters. `~usbNetwork` and `~exec` did nothing on 4.1.3.
- **Top speed: 6.2 images per second** full screen, measured over a 15 s test (`/prueba/iniciar` from the PC).
- **The pointer jumped back to the center** every time the image changed. The fix was two stacked images: the new one loads into the hidden one and only the visible one switches, so the browser doesn't re-lay out the page.
- **With the PC off, the request doesn't fail: it hangs**, so waiting for an error doesn't work. The page counts 10 s without an answer and shows the kitten, which is already embedded in the page and needs no network.
- **Don't redraw for nothing.** Ryzen temperatures jump ±5° every few seconds. The monitor uses a 30 s median and only redraws when something visible changes: 3°, 15 % usage, a limit crossed, another game or another song. Otherwise, every 5 minutes.
- **Each game's color** is picked by measuring the logo's contrast on white and on black; whichever reads better wins.

## How it's built

```
monitor/
├── server.py        HTTP server: measures, decides when to redraw, serves the page
├── dibujo.py        draws the screen in the Kindle 4's 16 grays (Pillow)
├── ahora.py         running Steam game and music playing on Windows
├── gato.py          the PC-off kitten
├── instalar.ps1     one-step install
└── fuentes/         IBM Plex Sans and Mono (OFL license)
```

| Path | Returns |
|---|---|
| `/` | the page for the Kindle |
| `/pantalla.png` | the drawn screen (the one path B uses) |
| `/data.json` | the measured values, with today's max |
| `/estado` | what the Kindle polls every 3 s |
| `/prueba/iniciar` | speed test (from the same PC only) |

## License

The code is [MIT](LICENSE). The IBM Plex fonts keep their [OFL](monitor/fuentes/LICENSE.txt) license.
