"""Modelo dimensional y operaciones OLAP reproducibles en DuckDB."""
import csv
from contextlib import suppress
import json
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent


def records(connection, sql):
    cursor = connection.execute(sql)
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def create_warehouse(source, database):
    connection = duckdb.connect(str(database))
    try:
        connection.execute("BEGIN TRANSACTION")
        connection.execute("""
            CREATE TABLE staging_orders AS SELECT * FROM read_csv(
                ?, header=true, columns={
                    'order_id': 'VARCHAR', 'order_date': 'DATE', 'region': 'VARCHAR',
                    'product_id': 'VARCHAR', 'product_name': 'VARCHAR', 'category': 'VARCHAR',
                    'quantity': 'INTEGER', 'unit_price_cents': 'BIGINT'
                })
        """, [str(source)])
        bad_rows = connection.execute("""
            SELECT count(*) FROM staging_orders WHERE
                order_id IS NULL OR trim(order_id) = '' OR order_date IS NULL
                OR year(order_date) <> 2025 OR region IS NULL OR trim(region) = ''
                OR product_id IS NULL OR trim(product_id) = ''
                OR product_name IS NULL OR trim(product_name) = ''
                OR category IS NULL OR trim(category) = ''
                OR quantity IS NULL OR quantity <= 0
                OR unit_price_cents IS NULL OR unit_price_cents <= 0
        """).fetchone()[0]
        count = connection.execute("SELECT count(*) FROM staging_orders").fetchone()[0]
        conflicts = connection.execute("""
            SELECT count(*) FROM (
                SELECT product_id FROM staging_orders GROUP BY product_id
                HAVING count(DISTINCT (product_name, category, unit_price_cents)) > 1
            )
        """).fetchone()[0]
        if bad_rows or conflicts or not count:
            raise ValueError("Datos inválidos, productos inconsistentes o fuente vacía.")
        connection.execute((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
        # Las PK/FK hacen fallar duplicados o dimensiones inconsistentes.
        connection.execute("COMMIT")
        return connection
    except Exception:
        with suppress(duckdb.Error):
            connection.execute("ROLLBACK")
        connection.close()
        raise


def export_reports(connection, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    reports = {}
    for name in ("cube", "rollup", "growth", "ranking"):
        reports[name] = records(connection, (ROOT / f"sql/{name}.sql").read_text(encoding="utf-8"))
        with (output / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(reports[name][0]))
            writer.writeheader()
            writer.writerows(reports[name])
    totals = records(connection, """
        SELECT count(*) AS orders, sum(quantity) AS units,
               sum(revenue_cents) AS revenue_cents FROM fact_sales
    """)[0]
    cube_total = next(row for row in reports["cube"] if row["grouping_level"] == 7)
    if totals["orders"] != cube_total["orders"] or totals["revenue_cents"] != cube_total["revenue_cents"]:
        raise ValueError("El cubo no reconcilia con la tabla de hechos.")
    result = dict(totals=totals, **reports)
    (output / "data.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
