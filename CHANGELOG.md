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
