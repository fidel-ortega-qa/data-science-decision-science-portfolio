# Actividad digital por periodo y mes

Este caso académico compara el volumen de registros y las señales de actividad. El almacén resume 6,379,650 registros en **108 combinaciones de periodo y mes**. Cada grupo tiene once señales. El volumen se suma desde la tabla de grupos para evitar contarlo once veces.

| Producto | Cómo revisarlo |
|---|---|
| [Libro de Tableau](tableau/Actividad-digital.twbx) | Descarga el TWBX y ábrelo en Tableau Desktop o Reader. El paquete incluye los datos agregados de las tres hojas. |
| [Proyecto de Power BI](power-bi) | Descarga el repositorio como ZIP y extrae la carpeta completa. Abre Actividad.pbip en Power BI Desktop conservando las carpetas Actividad.Report y Actividad.SemanticModel. |
| [Tablero HTML](html/Actividad-digital.html) | Descárgalo y ábrelo en tu navegador. El selector compara doce meses para cada una de once señales. |
| [Data Warehouse en SQLite](warehouse) | Abre activity.sqlite con un cliente SQLite y ejecuta queries.sql para conciliar totales y medias. |

## Reproducción

Desde la raíz, ejecuta **python business-intelligence/tools/verify.py**. El verificador compara el XML de Tableau, las definiciones de Power BI y 132 valores del tablero HTML contra SQLite. Para regenerar los tableros ejecuta **python business-intelligence/tools/build_reports.py**.

Se cotejaron 36 medias de Tableau y 108 combinaciones de Power BI. La apertura en los clientes de escritorio, la evaluación nativa de DAX y el renderizado quedan pendientes. Los datos publicados son agregados.
