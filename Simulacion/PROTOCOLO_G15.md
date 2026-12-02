# Protocolo de sensibilidad del G15 R02

## Pregunta y diseño

¿La corrección de X basada en la pose inicial mejora la recogida y el depósito cuando varían la fricción, las dimensiones y la calibración?

El diseño cruza cuatro factores a dos niveles y evalúa los tres controladores sobre cada escenario. Se registra una única pose por celda factorial, generada con semilla 20261201. Cada controlador recibe la misma reproducción de los 21 puntos de mano. El método adaptativo usa una lectura sintética de X en A con ruido uniforme de ±0,15 mm y aplica el mismo margen de 1 mm del ajuste fijo. La lectura se toma antes de iniciar el ciclo. Los tres métodos conservan el mismo control en B.

| Factor | Niveles |
|---|---|
| Ancho nominal de la cavidad R02 | 31,8 y 32,2 mm |
| Arista de colisión del cubo | 29,9 y 30,1 mm |
| Coeficiente de fricción deslizante de los dedos | 0,45 y 1,30 |
| Sesgo cartesiano del brazo en X | −0,6 y +0,6 mm |
| Pose en A | X ±0,45 mm, Y ±0,35 mm, giro ±1,5° |

El modelo de ancho escala las superficies de cada nido en XY desde su centro. La variante de tamaño modifica la caja de colisión del cubo. Estos niveles son perturbaciones de ingeniería elegidas para el piloto. Para asociarles probabilidades de campo se necesitan medidas físicas de fabricación, fricción y calibración.

## Aceptación y análisis

- Recogida con elevación superior a 50 mm y contacto bilateral en todas las muestras del traslado.
- Depósito dentro del contorno con holgura positiva, apoyo continuo en B, altura de asiento dentro de ±0,2 mm y ambos dedos libres durante el último segundo.
- Clasificación por primera fase que incumple un criterio. Se conservan el error final, la holgura y la telemetría.
- Comparación pareada por escenario e intervalos Wilson descriptivos. El diseño piloto prioriza sensibilidad y detección de fallos. Una estimación poblacional requiere más poses por celda y un conjunto de evaluación independiente.

## Reproducción

Ejecutar `campana.py` con el intérprete de MuJoCo usado para `prueba.py`. El resumen, la gráfica y la telemetría quedan en `evidencias/R02_campana`. El paso físico es de 2 ms y la telemetría se muestrea cada 20 ms.

## Validación física y con operadores

Medir cavidad y cubo con referencia metrológica, registrar la alineación del brazo y estimar la fricción efectiva de los dedos. Usar esas medidas para fijar el dominio experimental y bloquear las pruebas por pieza y sesión. Para la parte gestual, registrar pérdidas de seguimiento, tiempo de recuperación y latencia entre captura y actuación. Medir el depósito con una referencia externa y comparar las fases de fallo entre simulación y banco.

Congelar el código y los criterios antes de la evaluación con operadores. Repetir y aleatorizar las condiciones pareadas, registrar versiones y calibraciones, y dimensionar las réplicas a partir de la diferencia mínima de éxito que importe para la aplicación.

## Evaluación de cierre

La corrección en B observa el centro XY del cubo al terminar el traslado y ajusta la consigna de descenso. La lectura comparte el ruido en X asignado al escenario. La corrección se limita a ±3 mm por eje y el objetivo incluye 0,6 mm de compensación en X por la apertura. La evaluación empareja el adaptativo original en A con el adaptativo que incorpora B.

La serie de diagnóstico conserva las poses de la campaña original. La serie reservada conserva los niveles factoriales y usa poses continuas dentro del intervalo de la tabla, con semilla 20261202. El controlador se fijó antes de ejecutar la serie reservada. Las pruebas están implementadas en el reproductor de gestos del simulador. La interfaz de cámara en vivo requiere integrar la observación de pieza y la detección de fases.
