# Datos de demostración

`orders.csv` contiene 720 pedidos sintéticos, creados con semilla 42,
correspondientes a enero-diciembre de 2025. No representan ventas reales.
Importes expresados en soles (PEN); precios en céntimos enteros para evitar
errores de redondeo en el ETL. Se concede el uso de estos datos bajo la misma
licencia MIT del repositorio.

Grano: una fila por pedido de un producto; no contiene personas ni datos privados.
Campos: order_id, order_date, region, product_id, product_name, category,
quantity, unit_price_cents. El producto determina una única categoría y precio.
