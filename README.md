# G15 R02 · SO-101 teleoperado por gestos para agarre y depósito

**Autoría compartida** · [David (david2526IA)](https://github.com/david2526IA) y [Bravo Robots](https://github.com/Bravo-Robots).

G15 integra una célula CAD, un SO-101 simulado en MuJoCo y un mando por gestos de la mano. La tarea de referencia consiste en recoger un cubo de 30 mm en A, transportarlo y dejarlo apoyado en el alojamiento R02 de 32 mm en B.

[GitHub de David](https://github.com/david2526IA/g15-so101-teleoperacion-gestual-agarre-deposito) · [GitHub de Bravo Robots](https://github.com/Bravo-Robots/g15-so101-teleoperacion-gestual-agarre-deposito) · [Dataset en Hugging Face](https://huggingface.co/datasets/bravo-robots/g15-so101-evaluacion-agarre-deposito-r02)

[Demostraciones](#demostraciones) · [Evaluación](#evaluación) · [Inicio rápido](#inicio-rápido) · [CAD R02](Diseno_R02/README.md) · [Protocolo](Simulacion/PROTOCOLO_G15.md)

## Demostraciones

| Ciclo asistido con mano real | Agarre en mando directo |
| :---: | :---: |
| [![Acercamiento, agarre, traslado y depósito en B](docs/figuras/ciclo_asistido.gif)](Simulacion/evidencias/Seleccion_final/01_Ciclo_completo_asistido.mp4) | [![La mano controla el brazo y eleva el cubo](docs/figuras/mando_directo.gif)](Simulacion/evidencias/Seleccion_final/02_Agarre_en_mando_directo.mp4) |
| Cuatro gestos activan trayectorias por etapas. El cubo queda apoyado en B a **0,88 mm del centro**. | La mano gobierna posición y apertura. Hubo agarre bilateral y **34,19 mm de elevación**. Se perdió el agarre durante el traslado. |

Los vídeos sincronizan la mano real con las cámaras simuladas de pinza, bancada y vista general. La imagen de la mano está enmascarada y el vídeo carece de audio. [Índice y medidas de cada toma](Simulacion/evidencias/Seleccion_final/README.md).

## Sistema

```mermaid
flowchart LR
    A["Webcam C920"] --> B["MediaPipe · 21 puntos de mano"]
    B --> C["Control gestual por UDP local"]
    C --> D["Mando directo o activación por etapas"]
    D --> E["Cinemática inversa y pinza"]
    E --> F["SO-101 y célula R02 en MuJoCo"]
    F --> G["Cámaras simuladas y telemetría"]
```

En mando directo, la muñeca gobierna XY, el ancho aparente de la palma gobierna Z y la distancia pulgar–índice gobierna la pinza. **P** reduce la sensibilidad y **L** bloquea XY durante la alineación. Las cámaras de pinza y bancada dan contexto al operador. La [célula R02 en CAD y Blender](Diseno_R02/README.md) permite revisar el alojamiento de 32 mm, sus rebajes laterales y el encuadre del sensor.

## Evaluación

![Comparación por pose antes y después del ajuste, con aciertos, inclinación al final del descenso y holgura mínima en B](Simulacion/evidencias/R02_nivelado/comparativa.png)

| Prueba | Resultado | Evidencia |
|---|---:|---|
| Ajuste del depósito con los mismos gestos y poses | **13/16 → 16/16** | [Datos y vídeos por pose](Simulacion/evidencias/R02_nivelado/Indice.md) |
| Sensibilidad a pose, agarre fijo | **67/67 ciclos** en 66 poses distintas | [Mapa de poses](Simulacion/evidencias/R02_limites/mapa_completo.png) |
| Perturbaciones de tolerancia, fricción y calibración | Original **8/16** · fijo **12/16** · adaptativo en A **13/16** | [Campaña factorial](Simulacion/evidencias/R02_campana/Resultados.md) |
| Mando directo con webcam | **34,19 mm** de elevación en la toma seleccionada | [Telemetría](Simulacion/evidencias/Seleccion_final/02_Telemetria_mando_directo.png) |

La matriz de 16 poses también se utilizó durante el ajuste. La nivelación usa la pose observada en el simulador. Quedan por validar el ciclo completo en mando directo y las pruebas con el SO-101 físico.

## Inicio rápido

Abre `G15_Teleoperacion.code-workspace` en VS Code. Para la prueba reproducible, usa Linux, Python 3.11 y FFmpeg. La generación de vídeo requiere un entorno EGL.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cd Simulacion
MUJOCO_GL=egl python prueba.py --nido-mm 32 --adaptativo --nivelar-b \
  --entrada evidencias/entrada_gestos.json --salida evidencias/reproduccion --video
python evaluar.py --salida evidencias/reproduccion
```

[Documentación de simulación y webcam](Simulacion/README.md) · [Protocolo de evaluación](Simulacion/PROTOCOLO_G15.md) · [Estado y pendientes](ESTADO.md) · [Publicación](docs/PUBLICACION.md)

## Procedencia

El modelo de referencia SO-101 se distribuye con su [licencia](Diseno_R02/referencia/LICENSE) y [cita](Diseno_R02/referencia/CITATION.cff). Esos términos corresponden al modelo de referencia. Para conceder permisos de reutilización del código y del CAD propios de G15, el titular debe elegir la licencia del proyecto.

La presentación de las demostraciones y las comparativas toma como referencia la [página del proyecto Diffusion Policy](https://diffusion-policy.cs.columbia.edu/).
