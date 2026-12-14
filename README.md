# <img src="src/paintcraft/icon.svg" width="36" alt=""> PaintCraft

[🇪🇸 Español](README.md) · [🇬🇧 English](README.en.md)

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![PySide6](https://img.shields.io/badge/PySide6-6.8%2B-41CD52?style=flat-square&logo=qt&logoColor=white)](https://pypi.org/project/PySide6-Essentials/)
[![Pillow](https://img.shields.io/badge/Pillow-12.2%2B-9B59B6?style=flat-square)](https://pypi.org/project/Pillow/)
[![Estado](https://img.shields.io/badge/Estado-Desarrollo%200.1.0-orange?style=flat-square)](docs/validation.md)

PaintCraft es un editor de imágenes de escritorio para preparar capturas, añadir anotaciones y ocultar información antes de compartirla. Trabaja con archivos locales, sin enviar imágenes a un servidor.

**Licencia:** [PolyForm Noncommercial 1.0.0](LICENSE). Permite usar, modificar y redistribuir PaintCraft únicamente para fines no comerciales; no autoriza el uso comercial.

[Manual de uso](docs/manual-es.md) · [Licencia PolyForm Noncommercial](LICENSE) · [Requisitos de compilación](docs/packaging.md) · [Validación y limitaciones](docs/validation.md)

![PaintCraft mostrando una captura ficticia con un dato cubierto mediante censura opaca](docs/paintcraft.png)

## ¿Qué permite hacer?

- Abrir imágenes o pegar capturas en pestañas independientes.
- Recortar, dibujar, añadir flechas, formas, números y texto.
- Guardar una copia comprimida en su formato original, sin cambiar las dimensiones ni sobrescribir el original.
- Censurar zonas con un color opaco; también permite pixelar y desenfocar para efectos visuales.
- Revisar la imagen antes de exportar una **copia segura en PNG** sin sobrescribir el original.

Admite PNG, JPEG, BMP, WebP y TIFF de un solo fotograma. Cada pestaña conserva su propio historial de cambios.

## Usar PaintCraft

1. Abra una imagen con **Ctrl+O** o arrástrela a la ventana. Para pegar una captura como imagen nueva, pulse **Ctrl+Mayús+V**. También puede usar **Archivo → Capturar pantalla**, según las capacidades del sistema.
2. Seleccione una herramienta en el panel izquierdo: **C** recorta, **A** crea flechas, **T** añade texto y **V** selecciona una zona. Arrastre sobre el lienzo y pulse **Intro** para aplicar cuando aparezca una vista previa; **Esc** la cancela.
3. Para ocultar información, use **Censurar** (**K**) y cubra completamente la zona sensible. **M** pixela y **U** desenfoca, pero no garantizan la confidencialidad.
4. Elija **Archivo → Exportar copia segura** (**Ctrl+Mayús+E**). Revise la vista previa y guarde el PNG con **otro nombre**. También puede copiar la versión segura al portapapeles desde el menú Archivo.

> [!WARNING]
> La aplicación no detecta secretos automáticamente. Una captura original, una copia anterior o el historial del portapapeles pueden seguir conteniendo datos sensibles. Inspeccione el resultado antes de compartirlo y consulte la sección de [privacidad](#privacidad).

La [guía de uso completa](docs/manual-es.md) explica las herramientas, los atajos y las opciones de exportación.

Para reducir el peso de una imagen, use **Archivo → Guardar copia comprimida**. La copia conserva el formato original: JPEG y WebP pueden reducir calidad; TIFF usa compresión sin pérdida; BMP no admite compresión. PNG prueba primero sin pérdida y, si no alcanza el límite, pregunta antes de reducir la paleta de colores. Por ejemplo, indique `1000 kB` para intentar generar un archivo de hasta 1 MB. No todos los formatos o imágenes pueden alcanzar cualquier límite sin reducir dimensiones. JPEG y BMP sustituyen la transparencia por blanco; para compartir capturas con datos ocultos, use **Exportar copia segura**.

## Obtener una versión para su sistema

Este repositorio contiene el código y los scripts para generar paquetes locales; **no incluye ejecutables descargables**. Cada paquete debe compilarse en el sistema de destino, desde la raíz del proyecto:

| Sistema de destino | Archivos de empaquetado | Comando de compilación | Resultado |
| --- | --- | --- | --- |
| Linux x86-64 | [`packaging/linux/`](packaging/linux/) | `packaging/linux/build.sh` | AppImage y paquete `.deb` en `dist/linux/` |
| Windows 10 (1809 o posterior) y Windows 11, x64 | [`packaging/windows/`](packaging/windows/) | `python packaging/windows/build.py` | ZIP con `PaintCraft.exe` en `dist/windows/` |

- **Linux:** conceda permiso de ejecución al archivo AppImage y ábralo. El `.deb` es la alternativa para instalar la aplicación en un sistema Debian compatible.
- **Windows:** extraiga el ZIP completo y abra `PaintCraft.exe` en la carpeta `PaintCraft`. Mantenga el ejecutable junto al resto de los archivos extraídos. No necesita instalar Python para ejecutar el paquete.

Los ajustes se guardan en el perfil de usuario, **no** junto al ejecutable. La recuperación de documentos tras un cierre inesperado solo está disponible en Linux. Consulte los [requisitos de compilación y verificación](docs/packaging.md).

## Abrir PaintCraft desde un icono

- **Linux:** si instala el `.deb`, PaintCraft aparece en el menú de aplicaciones. Para usar la AppImage sin instalarla, guárdela en una ubicación fija y cree `~/.local/share/applications/paintcraft-local.desktop` con este contenido. Sustituya ambas rutas por las rutas **absolutas** de su equipo:

  ```ini
  [Desktop Entry]
  Type=Application
  Name=PaintCraft
  Exec=/home/user/Applications/PaintCraft-0.1.0-x86_64.AppImage %F
  Icon=/home/user/PainCraft/src/paintcraft/icon.svg
  Terminal=false
  Categories=Graphics;RasterGraphics;
  ```

  Conceda permiso de ejecución a la AppImage. Si mueve la AppImage o el icono, actualice las rutas del acceso del menú.

- **Windows:** para el ZIP, extraiga todos los archivos a una ubicación fija y cree un **acceso directo a `PaintCraft.exe`** en el escritorio o el menú Inicio. No necesita un `.bat`: el ejecutable ya inicia la interfaz sin consola. Si mueve la carpeta extraída, vuelva a crear el acceso directo.

Si ejecuta el **código fuente** en Windows y quiere abrirlo con doble clic, cree `Launch PaintCraft.bat` en la raíz del proyecto con este contenido, después de preparar `.venv` siguiendo las instrucciones de abajo:

```bat
@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Missing .venv\Scripts\pythonw.exe. Set up the environment first.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m paintcraft
```

Puede crear un acceso directo al `.bat`, pero mostrará brevemente una consola. Para diagnosticar errores, use `python.exe` desde PowerShell como se indica más abajo: `pythonw.exe` no muestra la salida de la terminal. **La opción recomendada para usuarios es el acceso directo al `.exe` del ZIP.**

## Descargar el código fuente

En una terminal, clona este repositorio con su URL de GitHub:

```bash
git clone https://github.com/pelejebre/PaintCraft.git
cd PaintCraft
```

Para obtener cambios posteriores, desde esa carpeta ejecute `git pull`. Si no tiene Git, puede usar **Code → Download ZIP** en GitHub y extraer el archivo.

## Ejecutar desde el código fuente en Linux

Se requiere Python 3.12 o posterior y un entorno gráfico compatible con Qt. En Debian o Ubuntu, instale primero las bibliotecas de Qt y, desde la raíz del repositorio, prepare el entorno una sola vez:

```bash
sudo apt install libegl1 libgl1 libxkbcommon0
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-build-isolation -e .
```

En otras distribuciones, instale los paquetes equivalentes de las bibliotecas de Qt. Para abrir PaintCraft, ejecute solo este comando. No necesita reinstalar las dependencias cada vez:

```bash
.venv/bin/python -m paintcraft
```

## Ejecutar desde el código fuente en Windows

Se requiere Windows 10 (versión 1809 o posterior) o Windows 11 y Python x64 3.12 o posterior. En PowerShell, desde la raíz del repositorio, prepare el entorno una sola vez:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

Para abrir PaintCraft, ejecute por separado:

```powershell
.\.venv\Scripts\python.exe -m paintcraft
```

Si prefiere un paquete sin instalar Python en el equipo donde lo usará, compile el ZIP **desde Windows** con `python packaging/windows/build.py`, extraiga `dist/windows/PaintCraft-0.1.0-windows-x64.zip` y abra `PaintCraft.exe` dentro de la carpeta `PaintCraft`. Esta ruta de compilación y el funcionamiento en Windows aún requieren pruebas nativas.

## Privacidad, seguridad y cambios

### Privacidad

La censura opaca sustituye los píxeles, aunque el editor conserva datos de deshacer en memoria. La exportación segura compone la imagen sobre blanco, reaplica las censuras opacas y comprueba su cobertura. Por defecto, también cubre de negro las zonas registradas de desenfoque y mosaico. Genera un PNG RGB nuevo, lo vuelve a leer y verificar, y lo guarda de forma atómica; rechaza sobrescribir la imagen actual, la original o sus alias detectados. La copia segura al portapapeles solo proporciona bytes PNG. Revise siempre la vista previa.

PaintCraft no detecta secretos: el desenfoque y el mosaico pueden seguir siendo legibles. Solo conoce las zonas marcadas en el documento actual; no identifica ediciones anteriores, píxeles duplicados ni contenido copiado a otro lugar. No usa telemetría, edición en la nube, lista de archivos recientes ni registro del contenido. El modo privado suprime la recuperación, también para las pestañas que se abrieron durante ese modo hasta que se cierren. La recuperación opcional guarda píxeles localmente sin cifrar, y una sesión bloqueada puede dejar instantáneas. Las escrituras atómicas crean temporalmente el archivo nuevo en la carpeta de destino.

La exportación y el modo privado no eliminan originales, copias de seguridad, datos de intercambio, restos del sistema de archivos, miniaturas, capturas del portal de escritorio ni el historial del portapapeles. No son borrado forense ni garantizan el anonimato.

### Novedades de 0.1.0

- Edición raster por pestañas con selección rectangular, dibujo, rótulos, ajustes, transformaciones e historial por región.
- Censura opaca, desenfoque y pixelado, exportación PNG verificada y salida al portapapeles.
- Texto movible y redimensionable en el lienzo, con controles tipográficos en vivo.
- Copias comprimidas que conservan el formato y las dimensiones; la reducción de paleta PNG requiere confirmación.
- Preparación de paquetes locales para Linux y Windows; el paquete Windows aún no se ha validado en un escritorio nativo.
- Recuperación opcional en Linux, modo privado y controles bilingües.
