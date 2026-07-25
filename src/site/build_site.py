import json
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_PATH = Path(__file__).with_name("index.template.html")
WEB_LAYER_DIR = PROJECT_ROOT / "outputs" / "web_layers"
TABLE_DIR = PROJECT_ROOT / "outputs" / "tables"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compact_json(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).replace(
        "</script>", "<\\/script>"
    )


ranked_work_orders = load_json(WEB_LAYER_DIR / "ranked_water_work_orders.geojson")
priority_table = json.loads(
    pd.read_csv(TABLE_DIR / "ranked_work_orders.csv").to_json(orient="records")
)

replacements = {
    "__UTILITY_LINES__": load_json(WEB_LAYER_DIR / "utility_lines.geojson"),
    "__UTILITY_DEVICES__": load_json(WEB_LAYER_DIR / "utility_devices.geojson"),
    "__ISOLATION_EDGES__": load_json(WEB_LAYER_DIR / "water_isolation_edges.geojson"),
    "__CLOSURE_VALVES__": load_json(
        WEB_LAYER_DIR / "recommended_valve_closures.geojson"
    ),
    "__CONFLICT_ASSETS__": load_json(
        WEB_LAYER_DIR / "excavation_conflict_assets.geojson"
    ),
    "__WORK_AREA__": load_json(WEB_LAYER_DIR / "excavation_work_area.geojson"),
    "__RANKED_WORK_ORDERS__": ranked_work_orders,
    "__PRIORITY_TABLE__": priority_table,
}

document = TEMPLATE_PATH.read_text(encoding="utf-8")
for token, value in replacements.items():
    document = document.replace(token, compact_json(value))

if "__" in document:
    unresolved = sorted(
        token for token in replacements if token in document
    )
    if unresolved:
        raise RuntimeError(f"Unresolved template tokens: {unresolved}")

targets = [
    PROJECT_ROOT / "docs" / "index.html",
    PROJECT_ROOT / "outputs" / "utility_operations_dashboard.html",
]
for target in targets:
    target.write_text(document, encoding="utf-8")
    print(target)
