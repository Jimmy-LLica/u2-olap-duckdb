# Ventas desde todas las dimensiones

Solución reproducible para la **Actividad Grupal 02-U2**.
Stack: Python 3.12, DuckDB 1.5.6, GitHub Actions y GitHub Pages. No requiere AWS,
tarjeta, API keys ni secretos de aplicación.

## Enlaces

- Repositorio público: https://github.com/Jimmy-LLica/u2-olap-duckdb
- Aplicación pública: https://jimmy-llica.github.io/u2-olap-duckdb/
- Automatización: https://github.com/Jimmy-LLica/u2-olap-duckdb/actions
- [Artículo completo](docs/articulo.md), listo para publicar en Dev.to, Medium o Hashnode.
- Artículo en una plataforma de la actividad: pendiente de publicación en la cuenta del autor.

El [primer despliegue verificado](https://github.com/Jimmy-LLica/u2-olap-duckdb/actions/runs/47287861950) terminó con build y deploy correctos. El dashboard público fue comprobado en navegador.

## Ejecución local

```bash
python -m venv .venv
# Windows PowerShell:
.venv/Scripts/Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
python -m http.server 8000 --directory dist
```

Abrir http://localhost:8000. No abrir `index.html` con `file://`, porque la aplicación carga JSON mediante fetch.
`build/` contiene resultados del procesamiento y `dist/` el artefacto que se publica.
Para reconstruir desde cero se pueden eliminar esas dos carpetas generadas.

## Arquitectura

CSV sintético versionado → procesamiento Python en GitHub Actions → controles y pruebas →
artefacto `dist/` → GitHub Pages → dashboard público.


## Modelo y operaciones OLAP

- `dim_date`: fecha, año, trimestre y mes; `dim_region`: región; `dim_product`: producto y categoría.
- `fact_sales`: un pedido de un producto, cantidad e importe en céntimos. Tiene PK y FK reales.
- `sql/cube.sql`: las ocho combinaciones de mes, región y categoría mediante CUBE.
- `sql/rollup.sql`: jerarquía año → trimestre → mes mediante ROLLUP.
- `sql/growth.sql`: meses completos de 2025 y crecimiento con LAG; evita división por cero.
- `sql/ranking.sql`: DENSE_RANK por región.
- El dashboard permite slice y dice sobre las celdas ya calculadas. La base descargable permite nuevas consultas locales.

Las consultas se ejecutan en DuckDB durante el build. Pages **no ejecuta SQL en un servidor**;
publica el cubo materializado, los CSV y la base `.duckdb`. El modelo valida el año 2025 porque
el calendario del ejemplo cubre ese año. Para extenderlo hay que ajustar esa validación y `growth.sql`.

Las pruebas verifican reconciliación en todos los niveles del cubo, integridad de joins,
roll-up, crecimiento y rechazo de pedidos duplicados.


## Despliegue automático sin AWS

1. Crear un repositorio **público** con estos archivos en la rama `main`.
2. En **Settings → Pages → Build and deployment → Source**, elegir **GitHub Actions**.
3. En **Actions → Test, build and deploy**, ejecutar **Run workflow** si el primer intento
   ocurrió antes de habilitar Pages.
4. Esperar que `build` y `deploy` terminen en verde; abrir la URL del entorno `github-pages`.

Cada push a `main`, ejecución manual y programación diaria a las 11:20 UTC
(06:20 de Lima) vuelve a probar, procesar y desplegar. Las pull requests solo prueban y construyen.
La programación refresca la publicación; **no inventa ni descarga nuevas ventas**.
Se usan las acciones oficiales checkout, setup-python, upload-artifact,
configure-pages, upload-pages-artifact y deploy-pages. El job de despliegue tiene permisos
`pages: write` e `id-token: write`; el de build solo lee el repositorio.
No es necesario un token personal para ejecutar el workflow.

## Correspondencia con la actividad

| Requisito | Evidencia |
|---|---|
| Repositorio público de la aplicación | Código, datos, SQL/lógica, pruebas y README |
| Despliegue por automatización | `.github/workflows/deploy.yml`, ejecución verde y entorno github-pages |
| Publicación en nube/SaaS | Resultados procesados en Actions y aplicación pública en Pages |
| Sin AWS | Ninguna cuenta, credencial o recurso AWS requerido |
| Artículo público por integrante | Añadir el enlace real de Medium, Dev.to o Hashnode al entregar |

La arquitectura es analítica **por lotes** con una interfaz estática. Si el docente exige
un servicio Python/SQL persistente o consultas ad hoc en nube, ese requisito adicional requiere
otro despliegue; no se presenta Pages como una base de datos alojada.

## Estructura

```text
.github/workflows/deploy.yml   CI y despliegue
data/orders.csv               720 pedidos sintéticos de 2025
data/README.md                Diccionario y origen
sql/                          Modelo y consultas OLAP
warehouse.py                  Construcción y exportación
web/                          Interfaz sin dependencias externas
tests/                        Pruebas de calidad y reconciliación
```

## Referencias

- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://duckdb.org/docs/stable/clients/python/overview
- https://duckdb.org/docs/stable/sql/query_syntax/grouping_sets

Licencia MIT. Datos sintéticos: no representan una empresa real.
