# G15 · Banco de teleoperación · R02

![Conjunto](Conjunto.png)

La revisión utiliza el **SO‑101 follower** como referencia física para diseñar un banco de recogida y depósito. Las mallas de las piezas y las transformaciones entre articulaciones proceden del modelo SO‑101 con calibración nueva. El diseño del banco, los útiles, los acabados y la cámara de inspección son propios de G15.

| Archivo | Uso |
|---|---|
| Celula_R02.FCStd | Conjunto en milímetros. Bancada y útiles en sólidos CAD. Robot de referencia en mallas, agrupadas por nombre de eslabón. |
| Bancada_R02.step | Intercambio de sólidos de la bancada, soportes, estaciones y pieza. |
| Escenario_R02.blend | Conjunto a escala en metros con dos cámaras de estudio, materiales y mazos ilustrativos. |
| pose.json | Ángulos en radianes y transformaciones de cada pieza del robot en la pose de aproximación. |
| Inspeccion_R02.mp4 | Inspección visual del conjunto mediante movimiento de cámara. |

## Montaje y tarea

La bancada mide 488 × 300 × 12 mm. La cara inferior define Z = 0. La base del brazo asienta a Z = 15,6 mm. Los nidos A y B centran una pieza de 30 mm en (71, 10) y (122, −65) mm. Cada alojamiento mide 32 mm y tiene alivios laterales para acceder a la pieza. La cámara de proceso apunta hacia el espacio entre las estaciones.

La pose sitúa el marco de pinza en (71, 9,99, 71) mm, sobre la estación A. La cara superior de la pieza está a Z = 48 mm. Las cotas del marco de pinza y las de las puntas de los dedos son distintas. El controlador y las colisiones de una trayectoria completa requieren validación independiente. El recorrido del mazo, las roscas, las tolerancias de fabricación y el campo óptico quedan para la revisión de montaje físico.

![Detalle](Detalle.png)

## Reproducción y procedencia

Ejecutar `./regenerar.sh` en este equipo para crear una carpeta nueva con la pose, los sólidos, las mallas, la escena y sus imágenes. La macro bancada.py genera el utillaje en milímetros. estudio.py convierte esas mallas a metros e inserta el brazo mediante las matrices de pose.json. inspeccion.py renderiza la órbita en Blender.

La referencia de hardware procede de [TheRobotStudio / SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100), carpeta Simulation/SO101 de la copia local de XLeRobot v0.4. La distribución y la cita de origen acompañan las mallas en referencia/LICENSE y referencia/CITATION.cff. El mazo y los acabados representan una propuesta de instalación.

## Vista desde la cámara instalada

La [vista de proceso](Vista_sensor.png) se renderiza desde el frente de la óptica, mirando hacia las estaciones. Se ha supuesto una focal de 5 mm y un sensor de 6,4 mm de ancho, con proyección ideal. Es una comprobación de encuadre del diseño. La cámara física requerirá calibración de intrínsecos, distorsión y pose.
