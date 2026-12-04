@echo off
rem Uso: arrastra un video o GIF sobre este archivo. Arma los cuadros para http://<PC>:8765/video
rem Hasta 20 s, 4 cuadros por segundo, 600x760, 16 grises (lo que muestra el Kindle 4).
cd /d "%~dp0"
if not exist cuadros mkdir cuadros
del /q cuadros\*.png 2>nul
ffmpeg -y -t 20 -i "%~1" -vf "fps=4,scale=600:760:force_original_aspect_ratio=decrease,pad=600:760:(ow-iw)/2:(oh-ih)/2:white,format=gray" -start_number 0 -f image2 cuadros\%%02d.png
pause
