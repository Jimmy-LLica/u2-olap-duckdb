from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile
from warehouse import ROOT, create_warehouse, export_reports


def build():
    destination = ROOT / "build"
    destination.mkdir(exist_ok=True)
    # Cada build usa una BD nueva; no acumula ni duplica filas al repetirlo.
    with tempfile.TemporaryDirectory(dir=destination) as temporary:
        database = Path(temporary) / "sales.duckdb"
        connection = create_warehouse(ROOT / "data/orders.csv", database)
        try:
            result = export_reports(connection, temporary)
        finally:
            connection.close()
        result["generated_at"] = datetime.now(timezone.utc).isoformat()
        (Path(temporary) / "data.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        for source in Path(temporary).iterdir():
            shutil.copy2(source, destination / source.name)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    for source in (ROOT / "web").iterdir():
        shutil.copy2(source, dist / source.name)
    for source in destination.iterdir():
        if source.is_file():
            shutil.copy2(source, dist / source.name)
    (dist / ".nojekyll").touch()
    print(json.dumps(result["totals"]))
    return result


if __name__ == "__main__":
    build()
