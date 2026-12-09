# Impacto vial por estado y mes

¿Una referencia por estado mejora el pronóstico nacional de impacto alto?

**Resultados.** 7728394 registros únicos. Brier 0.052344 nacional y 0.053163 por estado.

**Procedencia.** Análisis Python previo + ampliación en R. El análisis renovado recibió asistencia. El reporte mide impactos entre accidentes registrados, no tasas de siniestralidad de la población.

**Reproducción.** El directorio contiene código y pruebas. La reproducción exacta de las cifras requiere las fuentes descritas en cada caso.
Consulta las opciones de **python src/aggregate.py --help**. Genera data/state_month_severity.csv a partir de US_Accidents_March23.csv y ejecuta **Rscript analysis.R** desde el directorio del proyecto. [Resultados de referencia](reports/scores.csv).
