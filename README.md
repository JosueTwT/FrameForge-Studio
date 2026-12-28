# FrameForge Studio

**Turn videos and PNG sequences into transparent animations for games, Minecraft and personal projects.**

FrameForge Studio is a free, locally run Windows application for background removal, object tracking, frame editing, spritesheet creation and direct Minecraft exports. Organize multiple animations in a single editable project.

[Download the latest release](https://github.com/JosueTwT/FrameForge-Studio/releases/latest) · [Release notes](CHANGELOG.md) · [Report an issue](https://github.com/JosueTwT/FrameForge-Studio/issues) · [Español](#español)

![FrameForge Studio editor showing an animation project](editor.png)

## English

### Features

- Extract frames from video or import a numbered PNG image sequence.
- Remove backgrounds with SAM 2.1, color selection, Fast tracking or manual masks. EdgeTAM and XMem are experimental options.
- Guide selection using points, freehand interior strokes and closed outlines. Add marks on several keyframes to refine tracking.
- Choose automatic tracking or a fixed mask between keyframes. Color mode applies the palette without object tracking.
- Restore original pixels with Brush and hide them with Eraser on individual frames.
- Preview transparency, masks and selections before exporting.
- Keep or remove multiple colors, adjust edge softness and recover compatible highlights or particles.
- Save several animations, their settings, audio and edits in a portable `.ffproj` project.
- Export transparent PNG frames, GIF, WebM with optional audio, full-resolution spritesheets, paginated atlases and Minecraft resources.
- Export Bedrock HUD animations and optional add-ons with functions and sound.
- Switch between English and Spanish. Press **F1** for an interactive tour that highlights actual editor controls.

### What's new in 2.3.0

- English and Spanish at setup and in the editor.
- Multiple keyframe selection using Ctrl or Shift, with an option to copy marks to selected frames.
- Separate selection tools and motion settings.
- Local Brush and Eraser corrections with Ctrl+Z undo.
- Audio import or extraction from a video, with volume and delay settings.
- Bedrock `.mcaddon` export including a resource pack, a behavior pack and a function for each selected animation.
- Guided walkthrough of the editor.

### Installation and quick start

1. Download the file ending in `Setup.exe` from Releases. Choose a language and engine. Setup uses an internet connection to prepare Python 3.11, Qt and FFmpeg.
2. Import a video or a numbered PNG sequence. Each import adds an animation on the left.
3. Choose a cutout engine. Mark the object with the left mouse button and subtract areas with the right button. Press **F5** to preview a frame. With already-transparent PNGs, choose **Original**.
4. Process the animation, then use the Brush or Eraser to refine individual frames if needed.
5. Save with **Ctrl+S** and export with **Ctrl+E**. The project includes frames, settings, marks, edits, audio and rendered results. Models and temporary tracking caches are stored separately.

If using the Windows ZIP instead, extract the entire folder and run `Instalar.bat`. Lightweight mode does not need PyTorch or model weights.

### Choosing an engine

| Engine | Best use |
| --- | --- |
| Automatic | Selects Fast or a compatible local model under the NVIDIA profile. |
| Fast | Finds connected color regions from points or strokes and tracks them in both directions. Similar colors or changing lighting may interfere. |
| Color | Removes or keeps specific shades across every frame without tracking. |
| Fixed lasso | Holds a manually drawn shape until the next marked frame. |
| SAM 2.1 on CPU | AI segmentation without NVIDIA CUDA. Tiny is a good starting point for short clips. |
| SAM 2.1 on NVIDIA | Accelerated tracking with a compatible CUDA GPU. |
| EdgeTAM and XMem | Optional experimental engines. XMem can use a closed outline as its starting mask. |

Processing takes place locally. Internet access is required for installation, initial model downloads and update checks. Fast can try OpenCL for color comparisons on compatible drivers. Other parts of the analysis remain on the CPU. The SAM 2.1 models include Tiny, Small, Base+ and Large. Optional [EdgeTAM](https://github.com/facebookresearch/EdgeTAM) and [XMem](https://github.com/hkchengrex/XMem) downloads include third-party code and weights running with your user permissions. Review their licenses and use trusted sources.

### Selection and correction

Choose **Motion → Track object** or **Hold between keyframes** with Fast or AI. In hold mode the first mask also covers frames preceding the first mark. Mark the same object at different positions along the timeline using its object number. Open **Keyframes** to select multiple destinations and copy marks when the object stays in place.

In **Colors**, add Keep or Remove samples using the eyedropper. Click a swatch to edit it or its action to invert it. The last rule takes priority. Keep-only palettes isolate the selected shades. Adding a Remove rule starts from the original image in Color mode. SAM 2 and Fixed lasso operate from the mask. Use Recompose after tracking to apply color and edge adjustments without rerunning the AI in the same session.

Brush and Eraser corrections affect only the current frame and are saved separately. The Original view always displays the source.

### Spritesheet quality

| Export option | Result |
| --- | --- |
| Fit to limit | A single PNG within the selected maximum dimensions. Resizes only as needed and respects the per-frame cap. |
| Original 100% | Preserves the imported frame pixels. Choose automatic or custom columns. The limit becomes a warning. |
| Split pages | Multiple PNGs with a JSON index, preserving the original frame resolution. Available for Spritesheet. |

For example, 220 frames at 848 × 480 produce a 9328 × 9600 atlas in automatic original mode. Fitting to 8192 produces a 7953 × 8180 atlas. Import at original size to retain the most detail. PNG compression preserves pixels. Huge textures may exceed game or GPU limits.

### Minecraft integration

**Java Edition:** Export spritesheets, PNG sequences, and vertical animated textures with `.mcmeta`.

**Bedrock Edition:** Export a HUD resource pack with textures and animation JSON. Configure the title trigger, size, position, layer and cycles per animation. New clips use the filename, one cycle and 100% of the HUD area. Fill can stretch the image, while Keep aspect ratio may leave margins.

Choose the selected animation, all animations or the legacy death-animation option. Each custom animation needs a unique name and trigger. The complete project creates a separate atlas for each animation. Use Reset HUD when migrating older project settings, and re-export from the original frames to avoid further loss of detail.

#### Bedrock add-ons with audio

1. Select an animation, open **Audio** and import your own sound or extract audio from a video. Set volume and delay in milliseconds. Each animation can store one mono WAV track.
2. Select **Export → Minecraft Bedrock** and enable **Create add-on with functions and audio**. Choose all animations if needed.
3. Open the resulting `.mcaddon` and activate its resource and behavior packs in a test world. Avoid adding the separate visual-only `.mcpack` from the same export.
4. Run the command listed in `funciones.txt` with the required permissions. For an animation named impacto, use:

   ```mcfunction
   /function ff/impacto
   ```

   From a command block, use `execute as @p at @s run function ff/impacto`. The sound starts once per function call. Avoid repeating the command automatically.
5. For WebM, enable Include sound. Audio is trimmed at the end of the video. Other image formats remain silent.

For a visual-only pack, activate the `.mcpack` and run the exact command from `comandos.txt`. Preserve the spaces in the legacy title prefix. Other packs that modify the same HUD may conflict. Test on the intended Bedrock client.

### Updates and development status

The application checks for updates at startup. Read the release notes, install immediately, postpone or skip a version. Save your project before installing updates.

FrameForge Studio is in beta. The local tests cover project persistence, masks, export, audio encoding and add-on structure. The Windows installer, real GPU and AI model performance, and in-game audio/HUD behavior require further testing.

Suggestions and bug reports are welcome, especially from 2D animators, game developers and Minecraft creators.

### Credits

The HUD adapts an example from Darkbasement Studio (Elmamthim, Senyugamer and Viruz). FrameForge Studio is an independent project by JosueTwT, unaffiliated with Mojang or Microsoft.


---

## Español

**Convierte videos y secuencias de PNG en animaciones transparentes para videojuegos, Minecraft y proyectos personales.**

FrameForge Studio es una aplicación gratuita para Windows que reúne eliminación de fondos, seguimiento de objetos, edición de fotogramas, creación de spritesheets y exportación directa para Minecraft. Organiza varias animaciones dentro de un proyecto editable.

[Descargar la última versión](https://github.com/JosueTwT/FrameForge-Studio/releases/latest) · [Notas de versión](CHANGELOG.md) · [Informar de un problema](https://github.com/JosueTwT/FrameForge-Studio/issues) · [English](#english)

### Novedades en 2.3

Elige Español o English en la instalación o en la barra superior. Pulsa F1 para recorrer los controles. El editor guarda la preferencia en la instalación local.

#### ¿Se tiene que mover la máscara?

- **Color** toma una o varias muestras por trazo y aplica la paleta a todos los cuadros sin rastrear objetos.
- **Rápido o IA** permiten elegir **Movimiento → Seguir objeto** o **Fijo entre cuadros guía**. En modo fijo, la primera máscara también cubre los cuadros anteriores a la primera marca.
- Marca el mismo objeto en distintos momentos de la línea de tiempo. Si se mantiene en la misma posición, abre **Cuadros guía**, selecciona destinos con Ctrl o Mayús y copia las marcas. Si cambia de posición, vuelve a marcarlo en su nueva ubicación con el mismo número de objeto. F5 prueba un cuadro.
- Tras el recorte usa **Pincel** para recuperar los píxeles originales y **Borrador** para ocultarlos en el cuadro actual. Ctrl+Z deshace retoques del cuadro actual. La vista Original siempre muestra la fuente. Los retoques se aplican al exportar y se guardan por separado de la máscara.

#### Sonido y funciones de Bedrock

1. Selecciona una animación y pulsa **Audio**. Importa una grabación propia o un video con sonido. Ajusta el volumen y el retraso en milisegundos. El proyecto guarda una copia WAV mono. Cada animación admite una pista.
2. En **Exportar** elige **Minecraft Bedrock** y activa **Crear complemento con funciones y audio**. Para preparar varias animaciones elige **Todas las animaciones**. La casilla queda desactivada inicialmente.
3. Abre el archivo .mcaddon y activa los paquetes de recursos y comportamiento en un mundo de prueba. Evita instalar también el .mcpack visual de la misma salida. Necesitas permisos para ejecutar comandos.
4. Usa en el chat el comando de funciones.txt. Por ejemplo, si la animación se llama impacto, escribe `/function ff/impacto`. La función activa la imagen y el sonido para quien la ejecuta. Desde un bloque de comandos usa `execute as @p at @s run function ff/impacto`. Evita repetir automáticamente el comando. El sonido se inicia una vez por llamada, incluso si la imagen tiene varios ciclos.
5. En WebM marca **Incluir sonido**. El audio se recorta al final del video. Los demás formatos visuales se exportan sin sonido. Guarda el .ffproj para conservar la pista y los retoques editables.

### Cómo elegir la calidad

Un atlas reúne los cuadros en una cuadrícula. La compresión PNG conserva los píxeles. Lo que cambia el detalle es reducir la resolución.

| En Exportar | Resultado |
| --- | --- |
| Ajustar al límite | Un PNG que cabe en el máximo por lado. Reduce solo si es necesario y respeta el tope por cuadro del inspector. |
| Original 100 % | Un PNG con los píxeles importados. Puedes elegir las columnas. El límite sirve como advertencia. |
| Dividir en páginas | Varios PNG y un índice JSON sin reducir los cuadros. Disponible para Spritesheet. |

Con 220 cuadros de 848 × 480, Original genera 9328 × 9600. Con un máximo de 8192, Ajustar genera 7953 × 8180. Para conservar el detalle importa el video en tamaño original. El juego podría rechazar una textura gigante.

### Recorte

**Dibuja el contorno una vez.** En Recorte, selecciona SAM 2 y Contorno cerrado. Busca un cuadro donde el objeto se vea completo, rodea su silueta y suelta el botón. Resta zonas con el botón derecho. Usa F5 para revisar el cuadro y **Seguir objeto** para propagar la selección hacia delante y hacia atrás. Si pierde el objeto, corrige el cuadro problemático y vuelve a procesar. Con Lazo fijo, el contorno permanece en la misma posición hasta el próximo cuadro marcado.

**Conserva varios tonos.** En Colores, selecciona Conservar o Quitar y usa el cuentagotas. Repite con cada muestra. Haz clic en el recuadro para editar un tono, en su acción para invertirla o en × para quitarlo. La última regla tiene prioridad. En el método Color, una paleta solo de conservación aísla los tonos elegidos. Al incluir una regla de eliminación se parte de la imagen original. Con SAM 2 y Lazo fijo se parte de la máscara. Ajusta el umbral para incluir tonos próximos. Los colores iguales del fondo también pueden entrar.

**Reutiliza el seguimiento.** Tras cambiar colores o bordes con SAM 2, usa Recomponer para aplicar los ajustes sin ejecutar la IA otra vez en la misma sesión.

### Primer proyecto

1. Descarga el archivo que termina en `Setup.exe` desde Releases. Elige un motor. La instalación necesita internet y prepara Python 3.11, Qt y FFmpeg.
2. Importa un video o una secuencia de PNG numerados del mismo tamaño. Cada importación agrega una animación a la izquierda.
3. En **Recorte**, usa clic izquierdo para conservar y clic derecho para excluir con SAM 2. Pulsa **F5** para probar un cuadro y **Seguir objeto** para calcular el seguimiento. Con PNG transparentes usa **Original**.
4. Guarda con **Ctrl+S**. El archivo `.ffproj` incluye cuadros, marcas, configuración y resultados procesados. Puede ocupar bastante más que el video. Los modelos y la caché temporal del seguimiento quedan fuera.
5. Abre **Exportar** con **Ctrl+E** y escribe un nombre nuevo. Cada salida tiene su propia carpeta.

### ¿Qué motor elijo?

| Motor | Para qué sirve |
| --- | --- |
| Automático | Usa Rápido o un modelo local compatible en el perfil NVIDIA. |
| Rápido | Traza por dentro del objeto. Busca regiones conectadas y las sigue en ambas direcciones. Puede desviarse si cambia el color o hay objetos similares. |
| EdgeTAM y XMem | Opcionales en beta. XMem puede iniciarse con un lazo cerrado. |
| Color | Quitar un fondo plano o negro rápidamente. Toma una muestra y ajusta el umbral. |
| CPU + SAM 2 | Seleccionar objetos sin NVIDIA. Empieza con Tiny y clips cortos. |
| NVIDIA + SAM 2 | Acelerar el seguimiento en una GPU compatible con CUDA. |

El procesamiento es local. Se necesita conexión para instalar componentes, descargar un modelo por primera vez y buscar actualizaciones. La conservación de partículas depende del contraste con el fondo.

### Un HUD para Bedrock

Los clips nuevos usan el nombre del archivo, un ciclo y el 100 % del área del HUD. Llenar puede deformar el resultado si la relación de aspecto cambia. Mantener proporción puede dejar márgenes. El área segura del juego y los bordes transparentes del propio video también influyen.

Si abres un proyecto de 2.0, pulsa **Restablecer HUD** para centrarlo, usar el 100 %, restablecer un ciclo y quitar el límite de resolución anterior. Reexporta desde el proyecto o el video original. No se recuperan detalles de texturas ya reducidas. Desactiva la versión anterior del paquete en tu mundo antes de probar la nueva.

Con lado máximo 0, el editor elige la máxima resolución posible sin ampliar el original. A partir de 64 megapíxeles se avisa del consumo de memoria. Al exportar, revisa la resolución indicada. Para conservar más detalle por fotograma, prueba con menos FPS al importar el video o reduce la duración del clip. Usa límites de textura que tu dispositivo admita.

En **Bedrock** configura el activador, la escala, la posición y la duración en ciclos. Cada animación debe tener un nombre y un activador distintos. El ancho de la cuadrícula puede ajustarse para evitar celdas vacías. Los FPS de salida cambian la velocidad de reproducción.

- **Solo muerte** usa únicamente el clip seleccionado, lo llama `muerte` y conserva el activador del HUD de referencia.
- **Animación seleccionada** conserva su activador personalizado.
- **Todo el proyecto** combina las animaciones en un HUD y mantiene un atlas independiente para cada una.

Abre el `.mcpack` y activa el paquete de recursos en tu mundo. Ejecuta el comando exacto de `comandos.txt` con los permisos necesarios. Si usas el prefijo original, conserva todos sus espacios. El HUD responde a títulos. Para dispararlo al morir, tu mapa debe enviar ese título. Otros paquetes que cambien el mismo HUD pueden interferir.

El editor puede leer los paquetes generados por FrameForge 2.x. Para continuar editando con los originales y las marcas, abre el `.ffproj`.

### Otros formatos

PNG por fotograma, GIF con transparencia binaria, WebM VP9 con alfa, atlas paginados con JSON y texturas verticales con `.mcmeta` para Java. WebM admite una pista de audio opcional.

### Actualizaciones

Al iniciar se consulta el canal oficial. Revisa las notas, instala, aplaza hasta el siguiente inicio o salta una versión. Puedes recuperarla desde **Actualizaciones**. Guarda el proyecto antes de instalar.

### Créditos

El HUD adapta el ejemplo de Darkbasement Studio (Elmamthim, Senyugamer y Viruz). FrameForge Studio es un proyecto independiente de JosueTwT, sin afiliación con Mojang ni Microsoft.

### Instalación y ayuda

Desde el ZIP de Windows extrae la carpeta completa y ejecuta Instalar.bat. Para empezar sin PyTorch elige Ligero. Pulsa F1 dentro del editor. En Motores y descargas puedes cambiar el perfil y elegir modelos. El perfil ligero no requiere descargar pesos.

Rápido permite probar OpenCL para las comparaciones de color en equipos con controlador compatible. El resto del análisis sigue en CPU. SAM 2.1 ofrece Tiny, Small, Base+ y Large. La aceleración CUDA requiere el perfil NVIDIA. Las descargas beta obtienen pesos y código externo de [EdgeTAM](https://github.com/facebookresearch/EdgeTAM) y [XMem](https://github.com/hkchengrex/XMem). Se ejecutan en procesos separados con los permisos de tu usuario. Actívalos solo si confías en los proyectos y revisa sus licencias.

FrameForge Studio está en beta. Se necesitan más pruebas del instalador, las GPU, los modelos de IA y la reproducción dentro de Minecraft. Las sugerencias y reportes de errores son bienvenidos.
