# G15 · Célula de teleoperación · R01

![Vista general](Conjunto.png)

La estación A presenta una pieza cúbica. El caso de uso previsto consiste en reconocer la orden de embrague, aproximar la pinza, cerrar, trasladar la pieza y depositarla en B. La escena muestra la pose de aproximación. La estación B exige movimiento lateral, un requisito que debe contrastarse con los grados de libertad del controlador antes de conectar la simulación.

| Elemento | Especificación de la revisión |
|---|---|
| Referencia | Origen en el centro de la cara inferior de la placa. Z vertical, Y paralelo a los ejes de las bielas. |
| Placa | 480 × 340 × 12 mm. Retícula de 11 × 7 taladros de Ø6,6 mm a paso de 40 mm. |
| Estaciones | Centro A en (47, 0) mm y B en (90, −72) mm. Alojamientos cuadrados de 34 mm para un cubo de 30 mm. |
| Pinza | Abertura de aproximación de 36 mm entre caras interiores. Holgura nominal de 3 mm por lado respecto al cubo centrado. |
| Articulaciones | Centros X/Z en (−140, 78), (−85, 211) y (47, 142) mm. Ejes transversales de Ø12 mm. |
| Cámara de tarea | Orientación nominal hacia (65, −30, 35) mm. Campo de visión y oclusiones pendientes de calibración. |

## Archivos de trabajo

- **Celula_G15.FCStd** contiene 31 cuerpos identificados por función. Las dimensiones y operaciones constructivas se editan en **generar.FCMacro** y se regeneran. El documento guarda los sólidos resultantes.
- **Celula_G15.step** sirve para intercambio mecánico. **mallas/** contiene una superficie STL en milímetros por cuerpo.
- **Escenario_G15.blend** contiene las piezas a escala métrica, materiales, serigrafía, iluminación y dos cámaras ortográficas. **Conjunto.png** y **Detalle.png** proceden de esta escena.

![Detalle de la pinza](Detalle.png)

## Reproducción
Identifica la revisión con este directorio. En este PC, `./regenerar.sh` ejecuta la cadena completa y escribe los resultados en una carpeta nueva.

Desde este directorio, ejecuta la macro con FreeCAD y la variable G15_OUT apuntando a la carpeta de salida. Después ejecuta Blender 4.5 en segundo plano desde la carpeta que contiene las mallas.

```bash
G15_OUT="$PWD" freecad generar.FCMacro
blender -b -P escena.py
```

## Estándar de entrega para los siguientes proyectos

1. **Definir la tarea.** Documentar pieza, herramienta, referencias, unidades, tolerancias funcionales y criterio observable de éxito.
2. **Mantener una fuente geométrica.** Generar CAD de intercambio y mallas desde las mismas cotas. Conservar nombres entre CAD, render y simulador.
3. **Comprobar el intercambio.** Reabrir el CAD, verificar validez y número de sólidos en STEP y medir una dimensión conocida tras la importación.
4. **Guardar evidencia identificable.** Entregar una vista del conjunto y un detalle de la interacción. Para pruebas dinámicas guardar configuración, semilla, checkpoint cuando corresponda, trayectoria, vídeo y resultado del mismo episodio.
5. **Cerrar la integración.** Validar apertura y recorrido de la pinza, colisiones, alcance y pose de depósito. Registrar éxito, pérdida de seguimiento y parada por pérdida de embrague.

En R01 se reabrieron FCStd y STEP y se verificaron los 31 sólidos. Se generaron las vistas con Cycles. La validación cinemática, el ensayo con el controlador G15 y la fabricación quedan pendientes. Los renders documentan el diseño.

## Vídeo de inspección

[Órbita del conjunto en Blender](Inspeccion.mp4). La cámara recorre 70° en cuatro segundos para inspeccionar la disposición del brazo, las estaciones y la cámara de tarea. Puedes regenerar la secuencia con `blender -b Escenario_G15.blend -P inspeccion.py`.

El [plano general A3](Plano_G15.svg) contiene planta y alzado proyectados desde FreeCAD, cotas de implantación e interfaces de la tarea. Se regenera con plano.py.
