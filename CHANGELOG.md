## FrameForge Studio 2.3.0 · Keyframes, brush and audio

• Choose English or Spanish during setup and switch languages from the top bar. Press F1 to tour the editor.
• Color samples shades without tracking an object. With AI or Fast, track motion or hold the mask between keyframes.
• Select multiple frames using Ctrl or Shift. Copy object marks, refine them and preview with F5.
• Brush restores original pixels and Eraser hides them on the current frame. Ctrl+Z undoes the last local correction.
• Save one sound per animation, with volume and delay. Export WebM with audio or a Bedrock add-on with functions.
• For Bedrock, enable both packs and run the command from funciones.txt in the game. The separate .mcpack contains only the visuals.

Keep a backup of older projects before editing. Some exports require substantial temporary disk space. Final sound and HUD behavior needs testing in the Bedrock client.

## FrameForge Studio 2.3.0 · Cuadros guía, pincel y sonido

• Elige Español o English al instalar y cambia desde la barra superior. Pulsa F1 para recorrer el editor.
• Color toma muestras sin rastrear objetos. Con IA o Rápido puedes seguir el movimiento o mantener una máscara fija entre cuadros guía.
• Controla varios cuadros con Ctrl o Mayús. Copia las marcas del objeto, corrígelas y comprueba el resultado con F5.
• Pincel recupera el original y Borrador oculta píxeles solo en el cuadro actual. Ctrl+Z deshace el último retoque de ese cuadro.
• Guarda un sonido por animación con volumen y retraso. Exporta WebM con audio o un complemento Bedrock con funciones.
• Para Bedrock activa ambos paquetes y usa el comando de funciones.txt dentro del juego. El .mcpack independiente solo contiene la parte visual.

Guarda una copia de los proyectos antiguos antes de editarlos. Algunas salidas requieren mucho espacio temporal. La prueba final del sonido y el HUD depende del cliente de Bedrock.

## FrameForge Studio 2.2.0 · Recorte y exportación

• Rápido sigue regiones de color desde puntos o trazos sin cargar SAM 2. Automático elige según perfil, modelos locales y memoria disponible.
• Color permite tomar varias muestras al arrastrar. Revisa los tonos en Colores y elige Conservar o Quitar.
• Pulsa F1 para abrir la guía y F5 para comprobar un cuadro. El seguimiento ligero informa del avance y los cuadros por segundo.
• En Exportar puedes ajustar al límite, conservar el 100 % de la resolución importada o crear varias páginas PNG para spritesheets. Verás las dimensiones antes de guardar.
• Los perfiles CPU y NVIDIA permiten descargar modelos durante la instalación o desde el editor. EdgeTAM, XMem y la aceleración OpenCL de Rápido son experimentales.
• Las texturas enormes pueden superar lo que acepta el juego. Guarda el proyecto antes de actualizar. La instalación de dependencias necesita internet.

# Cambios

## 2.1.0

- Nuevos clips al 100 % del HUD, centrados, sin el límite inicial de 256 px. El editor avisa si debe reducir la resolución.
- Nombre basado en el archivo. La exportación usa la animación activa por defecto.
- Un ciclo por título. Al terminar se oculta y elimina el control del HUD. El bucle del visor es opcional.
- Lazo libre para SAM 2 y recorte fijo sin IA. Usa el botón derecho para restar.
- Paleta con cuentagotas, muestras editables y reglas para conservar o quitar colores.
- Conservación del canal alfa original y reutilización de máscaras en la vista previa.

En proyectos anteriores, usa Bedrock > Restablecer HUD y vuelve a exportar desde los originales. Un paquete ya reducido no recupera los detalles perdidos.


## 2.0.0


- Editor Qt con visor central, inspector, miniaturas y un icono propio para Windows.
- Proyectos .ffproj portátiles con varias animaciones, marcas, ajustes y recortes procesados.
- Importación de secuencias PNG y exportación con nombre.
- Bedrock HUD con activadores por título, atlas, tiempos por cuadro y paquete .mcpack.
- Importación de paquetes HUD exportados por FrameForge 2.0.
- Modo Solo muerte basado en el HUD de referencia, sin ruletas.

La actualización instala Qt por internet. Guarda el proyecto antes de instalar. Los paquetes de recursos no detectan muertes por sí solos.

## 1.4.0
- Avisos al iniciar con instalación voluntaria, recordatorio y opción de saltar una versión.
- Corrección de Tiny, compatibilidad con etiquetas antiguas y validación de texto al empaquetar.
- Miniaturas, vistas persistentes, revisión individual y controles de exportación.
- Margen transparente para Minecraft y filtros de borde en modo Color.

## 1.3.0
- Pestañas, vista previa con F5, selección en verde, máscara y transparencia.
- Registro sin consola y protección frente a vistas obsoletas.
- Reutilización del modelo SAM 2 en sesiones sucesivas.

## 1.2.0
- Corregida la ruta de origen del instalador BAT/PowerShell y uso de rutas literales.
- Perfiles CPU + SAM 2 sin CUDA, GPU + SAM 2 y Color.
- Cambio de motor desde la aplicación; menú de dispositivo más claro.
- Instalador EXE reproducible con Inno Setup y workflow Windows en GitHub Actions.
- Validación de canal, SHA-256 y rutas del paquete de actualización.
- Conservación del ambiente de dependencias al actualizar.
- Pruebas existentes de exportación y nueva prueba de validación de paquetes.
