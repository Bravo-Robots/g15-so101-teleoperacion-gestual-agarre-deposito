# G15 R02 · Selección final de evidencias

| Evidencia | Qué se ve | Qué está verificado |
|---|---|---|
| [01 · Ciclo completo con mano real y asistencia](01_Ciclo_completo_asistido.mp4) | La mano activa la aproximación, el agarre, el traslado y la apertura. Las vistas de pinza, bancada y general muestran el cubo durante todo el ciclo. | El simulador ejecuta la trayectoria de cada etapa tras recibir el gesto. El cubo se eleva 75,71 mm y queda apoyado en B y libre de los dedos durante el último segundo, a 0,88 mm del centro. [Criterios y medidas](01_Resultado_ciclo_asistido.json). |
| [02 · Agarre con mando directo](02_Agarre_en_mando_directo.mp4) | Tus movimientos gobiernan directamente los desplazamientos y la apertura. El extracto conserva el orden original y muestra el agarre y la elevación. | Se registró contacto bilateral y 34,19 mm de elevación. Se perdió el agarre durante el traslado y el cubo no llegó a B. [Gráfica de la trayectoria, altura y contactos](02_Telemetria_mando_directo.png). |
| [03 · Panel de control](03_Panel_del_operador.jpg) | Vistas de pinza, webcam de bancada y general, con coordenadas. El panel superior izquierdo se reserva para el recorte de la mano durante la sesión. | La webcam fija reproduce el punto de vista monocular del CAD R02. La cámara virtual de pinza acompaña al brazo. |

Los dos vídeos incluyen solo la zona de la mano, enmascarada alrededor de sus puntos, y una pista de vídeo sin audio. El brazo y la célula se renderizaron a partir de la telemetría registrada.

La [comparativa de las 16 poses](../R02_nivelado/Indice.md) contiene el ensayo de simulación con la secuencia de gestos reproducida. Es una campaña distinta de las tomas de webcam de esta selección.
