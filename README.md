# FrameForge Studio 1.4.0

Video → animaciones transparentes en Windows 10/11 x64. Procesamiento local.

## Para usuarios
Descarga el EXE de [Releases](https://github.com/JosueTwT/FrameForge-Studio/releases). El asistente ofrece:
- **CPU + SAM 2**: selección y seguimiento por IA. Compatible con equipos Intel/AMD sin NVIDIA, instala PyTorch CPU, sin CUDA. Tiny es el modelo más ligero; prueba clips cortos.
- **NVIDIA + SAM 2**: PyTorch CUDA 12.8 para NVIDIA compatible. También puedes seleccionar CPU en el programa.
- **Color**: sin PyTorch/SAM 2 en instalación nueva, ideal para fondos uniformes y efectos brillantes.

En la aplicación puedes elegir CPU o NVIDIA si el motor está instalado, cambiar a Color sin descargar nada, o pulsar **Cambiar motor…** para instalar/cambiar las dependencias. Color no elimina automáticamente dependencias de una instalación previa. No pierdes los pesos/modelos descargados al cambiar.
El instalador intenta instalar Python 3.11 para el usuario si no existe. Requiere internet.

## Para el dueño del repositorio
1. Extrae el ZIP **GitHub Source** de 1.4.0 y sube su contenido (incluida la carpeta oculta `.github/workflows/`) a la raíz de la rama `main`. No subas el ZIP como único archivo.
2. En GitHub, entra a **Actions → FrameForge Windows Release → Run workflow**, elige main. Marca publish para crear el release y actualizar el manifiesto automáticamente. Si solo quieres probar la compilación, desmarca publish.
3. Cuando termine, Releases debe mostrar v1.4.0 con `FrameForge-Studio-1.4.0-Setup.exe` (para el público) y el ZIP (para el actualizador). El workflow publica el manifiesto SHA-256 después de crear los assets.
4. Si GitHub impide publicar, revisa Settings → Actions → General: Actions deben estar permitidas y las políticas del repositorio deben permitir que el workflow tenga acceso contents:write. Si la protección de main impide el commit automático, descarga el artifact FrameForge-Windows y publica su update-manifest.json manualmente después de subir ambos assets. No modifiques el ZIP publicado o el hash dejará de coincidir.
5. No publiques secretos/tokens, modelos, videos ni .venv. Conserva el manifiesto publicado en main hasta que termine el flujo.

## Pruebas
`python test_engine.py` y `python test_updater.py`. El motor de video y la validación de rutas ZIP se han probado; el instalador EXE se compila en Windows en GitHub Actions y debe probarse en Windows antes de compartirlo. No está firmado digitalmente.
El paquete de actualización usa SHA-256 para comprobar integridad, no sustituye una firma digital.

Al iniciar se busca una actualización en segundo plano. Instalar ahora descarga, comprueba el paquete y reinicia el programa. Guarda tus resultados antes de instalar. Recordar más tarde vuelve a avisar al próximo inicio. Saltar actualización oculta solo esa versión. Buscar actualizaciones permite recuperarla. Sin internet puedes seguir trabajando con los modelos ya descargados.
