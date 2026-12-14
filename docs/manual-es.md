# PaintCraft 0.1.0 · Guía de uso

Para compartir una captura, **trabaje en una pestaña nueva y exporte una copia**. Guardar con Ctrl+S puede reemplazar el archivo abierto.

1. Abra una imagen con Ctrl+O, arrástrela a la ventana o pegue una captura con Ctrl+Mayús+V. Ctrl+N crea un lienzo blanco o transparente.
2. Use **C** para recortar. Arrastre el marco o sus tiradores; Enter aplica y Esc cancela. Con **V** cree una selección rectangular para copiar, cortar, eliminar, exportar o aplicar ajustes. Ctrl+D la desactiva.
3. Use **A** para una flecha, **R** para un rectángulo y **O** para una elipse. Mayús restringe las proporciones. Active contorno y relleno por separado. El clic izquierdo en la paleta cambia el color principal y el derecho, el relleno. Seleccione el número para colocar marcadores sucesivos.
4. **T** permite escribir sobre la imagen. Pulse para crear una caja o arrastre para definir su tamaño. El borde y los tiradores visibles permiten moverla y redimensionarla antes de aplicarla. En **Propiedades**, cambie la tipografía, el tamaño, el color, la negrita, la cursiva o el subrayado de toda la caja. Enter añade una línea. Pulse **Aplicar**, Ctrl+Enter o fuera de la caja en el lienzo para fijar el texto. Esc cancela. Una vez aplicado, el texto se convierte en píxeles; Ctrl+Z deshace la inserción completa.
5. **K** sustituye los píxeles por color opaco. Incluya un margen. **M** pixela y **U** desenfoca; ninguno garantiza confidencialidad. Ajuste la intensidad antes de confirmar. Para una selección existente, pulse *Usar selección*.
6. Revise **Archivo → Exportar copia segura** (Ctrl+Mayús+E). Mantenga activada la sustitución en negro de las zonas débiles. Inspeccione al tamaño real y elija un PNG distinto. La transparencia se aplana sobre blanco. La copia segura al portapapeles utiliza el mismo proceso.

## Edición y navegación

**Archivo → Capturar pantalla** solicita una captura interactiva al portal en Linux con Wayland. En Linux con X11 y en Windows intenta capturar la pantalla principal. El resultado se abre en una pestaña sin guardar; la captura en Windows aún no se ha probado en un escritorio real. El sistema puede conservar la captura original.

P: lápiz; B: pincel; E: borrar a transparencia; G: relleno contiguo; I: cuentagotas; L: línea. Los trazos y las formas se fijan al soltar. Ctrl+Z deshace y Ctrl+Y rehace. **Imagen** permite ajustar color, girar, voltear y redimensionar. En Ajustes, compare con el original antes de aceptar.

Ctrl+rueda cambia el zoom; Espacio y arrastre desplaza la vista. Ctrl+0 ajusta y Ctrl+1 muestra el 100 %. **Ver** permite ocultar paneles. Ctrl+V pega en el lienzo. Ctrl+E exporta sin cambiar la ruta de trabajo.

En **Editar → Preferencias** cambie el tema, el idioma (al reiniciar) y el modo privado. En Linux también puede activar la recuperación local opcional; en Windows no está disponible. En **Ayuda** personalice los atajos. La recuperación no guarda el historial ni las vistas previas sin confirmar.

**Límites:** la imagen original, las copias anteriores y el historial del portapapeles pueden seguir existiendo. Al reabrir una imagen normal ya no se conocen las posiciones del pixelado o desenfoque. No comparta archivos de recuperación. Si la captura del escritorio no está disponible, use la herramienta del sistema y pegue la imagen.

## Reducir el peso de un archivo

En **Archivo → Guardar copia comprimida**, indique el límite en kB (`1000 kB` equivale a 1 MB). La copia conserva el formato y las dimensiones originales; no sobrescribe el archivo abierto. JPEG y WebP reducen la calidad si hace falta. TIFF utiliza compresión sin pérdida. PNG prueba primero sin pérdida y, si no alcanza el límite, pregunta antes de reducir la paleta; esto puede alterar colores y transparencia. BMP no admite compresión. Si no es posible, no se guarda ningún archivo: aumente el límite o reduzca las dimensiones desde **Imagen → Redimensionar**.

JPEG y BMP sustituyen la transparencia por blanco. Esta opción no verifica la censura; para compartir una imagen con datos sensibles ocultos, use **Exportar copia segura**.
