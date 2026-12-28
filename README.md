# FrameForge Studio

**De un clip a una animación transparente para Minecraft.** Marca el objeto, revisa el recorte y reúne varias animaciones en un proyecto local de Windows.

[Descargar la última versión](https://github.com/JosueTwT/FrameForge-Studio/releases/latest) · [Notas de versión](CHANGELOG.md) · [Informar de un problema](https://github.com/JosueTwT/FrameForge-Studio/issues)

![El editor de FrameForge con una animación de corazón y el inspector de Bedrock](editor.png)

## Primer proyecto

1. Descarga el archivo que termina en `Setup.exe` desde Releases. Elige un motor. La instalación necesita internet y prepara Python 3.11, Qt y FFmpeg.
2. Importa un video o una secuencia de PNG numerados del mismo tamaño. Cada importación agrega una animación a la izquierda.
3. En **Recorte**, usa clic izquierdo para conservar y clic derecho para excluir con SAM 2. Pulsa **F5** para probar un cuadro y **Procesar video** para calcular el seguimiento. Con PNG transparentes usa **Original**.
4. Guarda con **Ctrl+S**. El archivo `.ffproj` incluye cuadros, marcas, configuración y resultados procesados. Puede ocupar bastante más que el video. El audio, los modelos y la caché temporal del seguimiento quedan fuera.
5. Abre **Exportar** con **Ctrl+E** y escribe un nombre nuevo. Cada salida tiene su propia carpeta.

## ¿Qué motor elijo?

| Motor | Para qué sirve |
| --- | --- |
| Color | Quitar un fondo plano o negro rápidamente. Toma una muestra y ajusta el umbral. |
| CPU + SAM 2 | Seleccionar objetos sin NVIDIA. Empieza con Tiny y clips cortos. |
| NVIDIA + SAM 2 | Acelerar el seguimiento en una GPU compatible con CUDA. |

El procesamiento es local. Se necesita conexión para instalar componentes, descargar un modelo por primera vez y buscar actualizaciones. La conservación de partículas depende del contraste con el fondo.

## Un HUD para Bedrock

En **Bedrock** configura el activador, la escala, la posición y la duración en ciclos. Cada animación debe tener un nombre y un activador distintos. El ancho de la cuadrícula puede ajustarse para evitar celdas vacías. Los FPS de salida cambian la velocidad de reproducción.

- **Solo muerte** usa únicamente el clip seleccionado, lo llama `muerte` y conserva el activador del HUD de referencia.
- **Animación seleccionada** conserva su activador personalizado.
- **Todo el proyecto** combina las animaciones en un HUD y mantiene un atlas independiente para cada una.

Abre el `.mcpack` y activa el paquete de recursos en tu mundo. Ejecuta el comando exacto de `comandos.txt` con los permisos necesarios. Si usas el prefijo original, conserva todos sus espacios. El HUD responde a títulos. Para dispararlo al morir, tu mapa debe enviar ese título. Otros paquetes que cambien el mismo HUD pueden interferir.

El editor puede leer los paquetes generados por FrameForge 2.0. Para continuar editando con los originales y las marcas, abre el `.ffproj`.

## Otros formatos

PNG por fotograma, GIF con transparencia binaria, WebM VP9 con alfa, atlas paginados con JSON y texturas verticales con `.mcmeta` para Java. Todas las exportaciones son silenciosas.

## Actualizaciones

Al iniciar se consulta el canal oficial. Revisa las notas, instala, aplaza hasta el siguiente inicio o salta una versión. Puedes recuperarla desde **Actualizaciones**. Guarda el proyecto antes de instalar.

## Créditos

El HUD adapta el ejemplo de Darkbasement Studio (Elmamthim, Senyugamer y Viruz). FrameForge Studio es un proyecto independiente de JosueTwT, sin afiliación con Mojang ni Microsoft.
