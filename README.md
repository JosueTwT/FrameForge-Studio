# FrameForge Studio 1.3.0

Video → animaciones transparentes en Windows 10/11 x64. Procesamiento local.

## Para usuarios
Descarga el EXE de [Releases](https://github.com/JosueTwT/FrameForge-Studio/releases). El asistente ofrece:
- **CPU + SAM 2**: selección y seguimiento por IA. Compatible con equipos Intel/AMD sin NVIDIA, instala PyTorch CPU, sin CUDA. Tiny es el modelo más ligero; prueba clips cortos.
- **NVIDIA + SAM 2**: PyTorch CUDA 12.8 para NVIDIA compatible. También puedes seleccionar CPU en el programa.
- **Color**: sin PyTorch/SAM 2 en instalación nueva, ideal para fondos uniformes y efectos brillantes.

En la aplicación puedes elegir CPU o NVIDIA si el motor está instalado, cambiar a Color sin descargar nada, o pulsar **Instalar / cambiar motor…** para instalar/cambiar las dependencias. Color no elimina automáticamente dependencias de una instalación previa. No pierdes los pesos/modelos descargados al cambiar.
El instalador intenta instalar Python 3.11 para el usuario si no existe. Requiere internet.
