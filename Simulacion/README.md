# G15 · Teleoperación del SO-101 en MuJoCo

[Vídeo del ciclo](evidencias/ciclo.mp4) · [Gráficas de altura, pinza y contactos](evidencias/altura_pinza_contactos.png) · [Trayectoria medida](evidencias/trayectoria.png) · [Criterios y medidas](evidencias/resultado.json)

## Ensayo reproducible

Los 21 puntos de mano accionan el embrague, fijan la posición de muñeca y abren o cierran la pinza según la distancia pulgar–índice normalizada por el ancho de palma. La cinemática inversa convierte esa consigna en objetivos para los cinco ejes del SO-101. El sexto servo acciona la mordaza. El ensayo reproduce nueve consignas de mano sintéticas por etapas con transiciones suaves entre objetivos. El ensayo recorre el controlador de landmarks, la IK, los actuadores y la dinámica. La detección óptica con una persona requiere una sesión aparte.

La pieza tiene articulación libre, masa de 35 g y colisiones cúbicas de 30 mm. Las dos almohadillas de contacto son solidarias al dedo fijo y la mordaza móvil. El agarre depende del contacto y la fricción en MuJoCo. La bancada y las superficies visibles proceden de R02. El escenario R02 de 32 mm conserva los rebajes laterales del CAD mediante una descomposición convexa de la superficie del nido. El freno por pérdida de mano conserva la última consigna. La integración usa un controlador local nuevo compatible con los gestos documentados en el traspaso de G15.

Desde esta carpeta, en este PC:

```bash
PY=/home/robot/Documentos/ChatGPT/xlerobot/sim_xlerobot/.venv/bin/python
MUJOCO_GL=egl "$PY" prueba.py --entrada evidencias/entrada_gestos.json --video
/usr/bin/python3 evaluar.py
"$PY" prueba.py --entrada evidencias/entrada_gestos.json --pinza-abierta --salida evidencias/control_abierto
```

La integración usa MuJoCo 3.17.0, NumPy, SciPy y FFmpeg. La física avanza cada 2 ms, el CSV registra cada 20 ms y el vídeo muestra 25 imágenes por segundo. Las gráficas proceden del CSV de la ejecución grabada. La prueba exige elevación superior a 50 mm, contacto bilateral durante todo el traslado muestreado, error final inferior a 5 mm y un segundo con la pieza apoyada en B, libre de ambos dedos y con deriva inferior a 1 mm. El control negativo repite los movimientos con la pinza abierta y exige que el cubo permanezca por debajo de 10 mm de elevación y fuera del soporte B.

## Uso con una mano

Inicia ambos comandos en terminales separadas, desde esta carpeta. La primera muestra la simulación. La segunda abre la cámara local, usa el modelo MediaPipe instalado con Yanshee y envía los landmarks por loopback. Esc termina la captura. El filtro óptico calcula la extensión de corazón, anular y meñique antes de habilitar el embrague. El transporte local libera el mando si falta una observación válida o se agota el plazo de 250 ms.

```bash
/home/robot/Documentos/ChatGPT/xlerobot/sim_xlerobot/.venv/bin/python prueba.py --nido-mm 32 --en-vivo --salida evidencias/webcam_en_vivo
/home/robot/Yanshee/venv/bin/python camara.py
```

Mantén extendidos corazón, anular y meñique para habilitar el movimiento. La posición de la muñeca en la imagen gobierna X e Y. Acercar la mano a la cámara eleva la herramienta. Separa o junta pulgar e índice para abrir o cerrar. Recoger los dedos del embrague, perder la detección o dejar de recibir datos durante 250 ms detiene el avance de las consignas.

## Evaluación de cierre R02

Como variante experimental, el modo de repetición admite `--adaptativo --centrar-deposito`. Usa una observación sintética de X en A y otra de XY del cubo suspendido en B. La segunda corrige hasta 3 mm por eje antes de bajar. El objetivo en B se desplaza 0,6 mm en X para compensar el movimiento durante la apertura.

```bash
PY=/home/robot/Documentos/ChatGPT/xlerobot/sim_xlerobot/.venv/bin/python
OPENBLAS_NUM_THREADS=1 "$PY" campana.py --cierre
OPENBLAS_NUM_THREADS=1 "$PY" campana.py --reserva
/usr/bin/python3 cierre.py
```

[Informe de cierre](evidencias/R02_cierre/Resultados.md) · [Protocolo](PROTOCOLO_G15.md) · [Histórico del primer ensayo de 32 mm](evidencias/nido_32mm/telemetria.csv)

## Prueba de webcam con vídeo

Ejecutar desde esta carpeta. La prueba arranca MuJoCo sin ventana, abre un puerto local temporal y verifica la transición de mando, la pérdida por silencio, la recepción de un paquete inválido y el rearme. Después ejecuta la detección real de MediaPipe sobre el vídeo de prueba y comprueba que una mano extendida llega a mover el mando. El vídeo incluye fotogramas vacíos y un pulgar arriba.

```bash
PY=/home/robot/Documentos/ChatGPT/xlerobot/sim_xlerobot/.venv/bin/python
bash preparar_video_webcam.sh
"$PY" validar_webcam.py evidencias/R02_webcam/entrada.mp4
```

[Informe de integración](evidencias/R02_webcam/prueba.json) · [Mediciones de visión](evidencias/R02_webcam/vision.csv) · [Recepción y mando en MuJoCo](evidencias/R02_webcam/en_vivo.csv)

El vídeo de prueba se compuso con fotogramas vacíos y dos imágenes de MediaPipe. [Pulgar arriba](https://storage.googleapis.com/mediapipe-assets/thumb_up.jpg) · [Mano extendida](https://storage.googleapis.com/mediapipe-assets/left_hands.jpg)

## Diagnóstico de depósito

La telemetría de R02 registra giro, inclinación y holgura del cubo. El gráfico del caso reservado 16 muestra aproximadamente 7,8° de inclinación al final del descenso y un vuelco durante la retirada. Se mantiene la configuración de referencia. Bajar 2 mm adicionales dio 11/16 y retrasar la retirada del brazo hasta el 30 % de la apertura dio 8/16. La referencia dio 13/16 sobre las mismas poses.

[Vídeo del caso 16](evidencias/R02_deposito/caso_16/ciclo.mp4) · [Gráfica de descenso, apertura y retirada](evidencias/R02_deposito/caso_16/deposito.png) · [Descenso adicional](evidencias/R02_liberacion_baja/resumen.csv) · [Apertura antes de retirar](evidencias/R02_apertura_primero/resumen.csv)

## Nivelación durante el depósito en B

La variante `--adaptativo --nivelar-b` mide la dirección vertical del cubo mientras está suspendido en B. La cinemática inversa compensa la diferencia de inclinación entre la pinza y el cubo. La corrección XY usa el centro observado y deja un margen de 0,35 mm en X antes de abrir. La consigna corregida se conserva durante la apertura y la retirada del dedo fijo. Las observaciones de pose proceden del simulador.

```bash
PY=/home/robot/Documentos/ChatGPT/xlerobot/sim_xlerobot/.venv/bin/python
MUJOCO_GL=egl LP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 "$PY" ensayo_nivelado.py video
/usr/bin/python3 graficar_nivelado.py
find evidencias/R02_nivelado -name ciclo.mp4 -printf '%h\0' | xargs -0 -I '{}' /usr/bin/python3 graficar_deposito.py '{}'
```

[Vídeos y gráficas por pose](evidencias/R02_nivelado/Indice.md). Se reutilizaron las 16 poses reservadas para ajustar y evaluar esta variante. Los resultados describen esa matriz.

## Grabación con mano real y vista del brazo

`./grabar_mando_directo.sh` abre una ventana con el recorte de la mano y el brazo simulado. Una palma abierta habilita el mando. La posición de la muñeca en la imagen gobierna XY, el tamaño aparente de la palma gobierna Z y la distancia pulgar–índice gobierna la pinza. La pérdida de mano congela la última consigna. La nueva detección requiere rearmar con la palma abierta.

`./grabar_ciclo_webcam.sh` usa un controlador distinto. Los gestos en directo activan cuatro etapas y la simulación ejecuta la trayectoria de referencia en cada una. El vídeo identifica ese modo como ciclo asistido.

La cámara guarda un recorte fijo sincronizado con telemetría. La composición exportada aplica una máscara alrededor de los puntos de mano y contiene una sola pista de vídeo. Para compartir la prueba, usar `webcam_g15.mp4` dentro de la carpeta de la sesión.

## Vistas para teleoperar

El mando directo reúne cuatro paneles. La webcam real mira la mano. La cámara virtual de muñeca mira el espacio entre los dedos. La cámara virtual fija usa la posición y la óptica monocular del CAD R02. La vista general muestra las dos estaciones y las coordenadas del brazo. La montura de muñeca es una referencia de simulación para practicar el encuadre.

P cambia entre sensibilidad normal y precisión. La ganancia del movimiento XYZ pasa al 35 % y la referencia de la mano se recalibra desde la posición de mando actual. La apertura de la pinza conserva su escala. Usar precisión para los últimos milímetros y normal para trasladar el cubo. L bloquea X e Y en la posición de mando actual. La mano sigue controlando Z y apertura. L vuelve a liberar XY y toma la posición actual de la mano como referencia para evitar saltos. Esc cierra la ventana.

[Vistas verificadas](evidencias/R02_camaras/vistas_operador.jpg) · [Ejemplo de cámaras fija y de muñeca en LeRobot](https://huggingface.co/docs/lerobot/en/cheat-sheet)
