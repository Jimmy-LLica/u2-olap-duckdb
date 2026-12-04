---
title: Construir una solución OLAP con DuckDB y publicarla automáticamente sin AWS
published: false
description: Modelo estrella, cubos SQL, roll-up y análisis de ventas con DuckDB, GitHub Actions y GitHub Pages.
tags: sql, analytics, python, tutorial
---

# Construir una solución OLAP con DuckDB y publicarla automáticamente sin AWS

Un total de ventas responde cuánto se vendió, pero no explica cómo cambió el resultado entre meses, regiones y categorías. Para responder esas preguntas conviene separar las medidas del negocio de las dimensiones que permiten explorarlas. Este proyecto utiliza DuckDB para construir un modelo estrella y calcular resultados OLAP que se publican automáticamente.

El procesamiento se ejecuta con Python y SQL en GitHub Actions. GitHub Pages presenta el cubo materializado en un dashboard y permite descargar tanto los informes como la base DuckDB. La solución no utiliza servicios AWS.

- [Repositorio de la aplicación](https://github.com/Jimmy-LLica/u2-olap-duckdb)
- [Dashboard público](https://jimmy-llica.github.io/u2-olap-duckdb/)
- [Ejecuciones de la automatización](https://github.com/Jimmy-LLica/u2-olap-duckdb/actions)

## El problema analítico

La fuente contiene 720 pedidos sintéticos de 2025, con tres regiones, seis productos y tres categorías. La aplicación permite analizar las ventas por mes, seleccionar una región y comparar categorías. También muestra crecimiento mensual y posiciones de categorías dentro de cada región.

El conjunto de ejemplo suma 2170 unidades y S/ 178 520 en ventas. Estos totales se usan para reconciliar el modelo dimensional y sus agregaciones. Los datos no representan una empresa real ni contienen información de clientes.

## Definir el grano y el modelo estrella

Antes de escribir un cubo hay que decidir qué representa una fila de la tabla de hechos. En esta demostración, cada pedido contiene un producto y una cantidad. Por tanto, `fact_sales` tiene una fila por pedido de un producto. Un sistema con varios productos por pedido necesitaría otro grano, como una fila por línea de pedido, y otra clave.

El modelo contiene tres dimensiones:

| Tabla | Contenido |
|---|---|
| `dim_date` | Fecha, año, trimestre, mes y año-mes |
| `dim_region` | Identificador y nombre de la región |
| `dim_product` | Identificador del producto, nombre y categoría |
| `fact_sales` | Pedido, claves dimensionales, cantidad e ingreso en céntimos |

La tabla de hechos tiene una clave primaria para evitar pedidos duplicados y claves foráneas hacia las dimensiones. Su definición está en `sql/schema.sql`:

```sql
CREATE TABLE fact_sales (
    order_id VARCHAR PRIMARY KEY,
    date_key INTEGER REFERENCES dim_date(date_key),
    region_key INTEGER REFERENCES dim_region(region_key),
    product_id VARCHAR REFERENCES dim_product(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    revenue_cents BIGINT NOT NULL CHECK (revenue_cents > 0)
);
```

El importe se mantiene en céntimos enteros durante el procesamiento. La interfaz lo convierte a soles solo al presentarlo. Antes de cargar el modelo, el código valida campos vacíos, cantidades y precios no positivos, productos inconsistentes y fechas fuera del año analizado.

## Calcular un cubo con SQL

Un cubo permite obtener diferentes combinaciones de agregación a partir de las mismas medidas. El proyecto usa las dimensiones mes, región y categoría:

```sql
SELECT month, region, category,
       grouping_id(month, region, category) AS grouping_level,
       count(*) AS orders,
       sum(quantity) AS units,
       sum(revenue_cents) AS revenue_cents
FROM sales
GROUP BY CUBE (month, region, category);
```

Con tres dimensiones se generan ocho combinaciones de agrupación. Incluyen el detalle mes-región-categoría, agregaciones por pares, totales por cada dimensión y el total general. `grouping_id()` permite identificar el nivel de cada fila. La [documentación de GROUPING SETS de DuckDB](https://duckdb.org/docs/stable/sql/query_syntax/grouping_sets) explica CUBE, ROLLUP y las funciones de agrupación.

El dashboard carga las celdas detalladas para aplicar filtros de región y categoría. Esas selecciones ilustran operaciones de slice y dice sobre un resultado ya materializado. Otro selector permite explorar los ocho niveles del cubo.

No se deben sumar indiscriminadamente todas las filas de `cube.csv`: el archivo contiene subtotales y totales que representan las mismas ventas a distintos niveles. Las pruebas comprueban que cada nivel por separado reconcilie con la tabla de hechos.

## Explorar la jerarquía temporal con ROLLUP

Para analizar año, trimestre y mes, `sql/rollup.sql` usa:

```sql
SELECT year, quarter, month,
       grouping_id(year, quarter, month) AS grouping_level,
       count(*) AS orders,
       sum(revenue_cents) AS revenue_cents
FROM sales
GROUP BY ROLLUP (year, quarter, month);
```

La salida permite pasar de meses a trimestres y luego al año. Con los doce meses presentes en el dataset, el informe contiene 18 filas: doce meses, cuatro trimestres, un subtotal anual y un total general. El subtotal anual y el total general coinciden porque la fuente solo incluye 2025.

## Comparar meses y ordenar categorías

`sql/growth.sql` crea un calendario completo para 2025, lo une con los ingresos mensuales y utiliza `LAG` para recuperar el ingreso del mes anterior. El crecimiento se calcula así:

```sql
round(
    100.0 * (revenue_cents - previous_revenue_cents)
    / nullif(previous_revenue_cents, 0),
    2
) AS growth_pct
```

El primer mes tiene una variación nula porque no existe un mes anterior en la ventana analizada. `NULLIF` también evita dividir por cero. El calendario impide que un mes sin ventas desaparezca y se compare por error con un periodo no consecutivo.

El ranking utiliza `DENSE_RANK` con una partición por región. Así, cada categoría se compara con las otras categorías de su misma región y los empates reciben la misma posición. Estas operaciones corresponden a las [funciones de ventana de DuckDB](https://duckdb.org/docs/stable/sql/functions/window_functions).

## Ejecutar y comprobar el proyecto

La aplicación requiere Python 3.12 y DuckDB 1.5.6:

```bash
git clone https://github.com/Jimmy-LLica/u2-olap-duckdb.git
cd u2-olap-duckdb
python -m venv .venv
```

En PowerShell se activa el entorno con `.venv/Scripts/Activate.ps1`; en Linux o macOS, con `source .venv/bin/activate`. Después:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
python -m http.server 8000 --directory dist
```

Al abrir `http://localhost:8000` se muestran los indicadores, el detalle, el cubo, el crecimiento y el ranking. También se pueden descargar `cube.csv`, `rollup.csv`, `growth.csv`, `ranking.csv` y `sales.duckdb`.

Las pruebas verifican que los ocho niveles del cubo reconcilien con las 720 filas de hechos, que los joins con las dimensiones no pierdan pedidos, que el roll-up tenga los niveles esperados y que un pedido duplicado falle en lugar de aumentar el total. Cada build crea una base nueva para evitar acumulaciones al repetir la ejecución.

## Desplegar automáticamente en un SaaS público

El workflow de GitHub Actions ejecuta las pruebas y el procesamiento antes de publicar `dist/`. Se activa por cambios en `main`, por ejecución manual y diariamente a las 11:20 UTC. Las pull requests construyen y prueban sin desplegar.

Para desplegar una copia, hay que subir el código a un repositorio público y seleccionar **GitHub Actions** como fuente en **Settings → Pages**. Las acciones oficiales cargan el artefacto y lo publican en el entorno `github-pages`. La [guía de GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) describe este flujo y sus permisos.

La base DuckDB se ejecuta durante el build. Pages sirve los resultados generados y el archivo de base de datos; no aloja un servidor SQL ni ejecuta consultas nuevas por cada visitante. Esta separación permite publicar una demostración analítica reproducible con una interfaz pública. Para consultas ad hoc en línea o datos privados se necesitaría otro componente de ejecución y control de acceso.
