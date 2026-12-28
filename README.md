# FrameForge Studio

**Primera publicación oficial · versión 1.1.0 · Windows 10/11 (64 bits)**

Repositorio oficial: https://github.com/JosueTwT/FrameForge-Studio

FrameForge Studio convierte videos en secuencias con transparencia. Permite extraer fotogramas, seleccionar objetos con SAM 2 o quitar fondos uniformes por color, previsualizar resultados y exportar PNG, GIF, WebM, spritesheets y texturas animadas para Minecraft.

## Instalación para usuarios
1. Descarga `FrameForge-Studio-1.1.0-Windows-JosueTwT-FINAL.zip` desde GitHub Releases.
2. Extrae la carpeta `FrameForge`.
3. Ejecuta `Instalar.bat`.
4. Elige CPU + SAM 2, GPU NVIDIA + SAM 2 o modo Color.
5. Abre FrameForge Studio desde el acceso directo.

## Requisitos
- Windows 10/11 de 64 bits.
- Python 3.11 de 64 bits (el instalador intenta instalarlo si no está disponible).
- Internet durante la instalación de dependencias y la primera descarga de los pesos SAM 2.
- SAM 2 en CPU funciona sin NVIDIA, pero puede ser lento. El modo Color no requiere PyTorch ni SAM 2.

## Desarrollo y pruebas
- Interfaz: `app.py`
- Motor: `engine.py`
- Actualizaciones: `updater.py`
- Instalador: `Instalador/`

Prueba básica sin SAM 2 ni GPU:

```powershell
python test_engine.py
```

## Actualizaciones
El cliente consulta `https://raw.githubusercontent.com/JosueTwT/FrameForge-Studio/main/update-manifest.json` a través de `updates.json`.
El manifiesto remoto contiene la versión, la URL del paquete y las notas.

Para futuras versiones, actualiza `update-manifest.json` con la nueva versión y el enlace al ZIP de esa GitHub Release. El ZIP debe contener una carpeta `FrameForge/` con los archivos de la aplicación. No incluyas `.venv`, `__pycache__`, videos ni modelos descargados.

## Privacidad y componentes de terceros
Los videos se procesan localmente; FrameForge no los sube a un servidor. La instalación descarga dependencias y modelos de terceros. FrameForge utiliza Python, PyTorch, SAM 2, Pillow, NumPy e imageio-ffmpeg/FFmpeg. Cada componente conserva sus propios términos y licencias; consulta sus avisos antes de redistribuir binarios o crear un instalador empaquetado.
