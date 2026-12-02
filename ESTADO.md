# G15 · Estado y evidencias

[Proyecto de VS Code](G15_Teleoperacion.code-workspace) · [CAD R02](Diseno_R02/README.md) · [Simulación](Simulacion/README.md) · [Protocolo de evaluación](Simulacion/PROTOCOLO_G15.md)

La célula R02 integra el SO-101, el controlador gestual, la pieza libre y las colisiones del alojamiento de 32 mm con rebajes laterales. El ajuste fijo completó los 15 ensayos iniciales y los 67 ensayos de sensibilidad a pose. La campaña factorial introdujo tolerancia dimensional, fricción y sesgo de calibración. El centrado experimental observa la pieza suspendida antes de descender en B. Dio 15/16 en diagnóstico y 12/16 con poses reservadas, frente a 13/16 en ambas series del adaptativo en A. El centrado en B permanece opcional.

- [Evaluación de cierre y poses reservadas](Simulacion/evidencias/R02_cierre/Resultados.md)
- [Campaña factorial de referencia](Simulacion/evidencias/R02_campana/Resultados.md)
- [Vídeos y mapas de sensibilidad a pose](Simulacion/evidencias/R02_limites/Indice.md)

La cadena de webcam se verificó con vídeo de prueba, MediaPipe, UDP y MuJoCo. La prueba validó gesto óptico, pérdida de datos y rearme. La prueba en directo con Logitech C920 verificó un ciclo completo en modo asistido y un agarre con elevación en mando directo. Quedan el depósito en B con mando directo y la validación con el SO-101 físico. [Selección de vídeos para la entrega](Simulacion/evidencias/Seleccion_final/README.md). La nivelación antes del descenso y la corrección sostenida durante apertura y retirada completaron las 16 poses reservadas en simulación. La matriz también se utilizó durante el ajuste. [Comparación por pose](Simulacion/evidencias/R02_nivelado/Indice.md).
