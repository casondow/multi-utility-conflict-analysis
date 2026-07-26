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
priority_table_frame = pd.read_csv(TABLE_DIR / "ranked_work_orders.csv")
priority_table = json.loads(
    priority_table_frame.head(15).to_json(orient="records")
)
reference_summary = pd.read_csv(TABLE_DIR / "reference_layer_summary.csv")
network_summary = pd.read_csv(TABLE_DIR / "modeled_network_summary.csv")
isolation_summary = pd.read_csv(TABLE_DIR / "water_isolation_summary.csv").iloc[0]
screening = pd.read_csv(TABLE_DIR / "excavation_asset_screening.csv")
environmental = pd.read_csv(TABLE_DIR / "environmental_context_summary.csv").iloc[0]

network_metrics = dict(zip(network_summary["metric"], network_summary["value"]))
dashboard_stats = {
    "reference_features": int(reference_summary["feature_count"].sum()),
    "public_roads": int(
        reference_summary.loc[reference_summary["layer"] == "roads", "feature_count"].iloc[0]
    ),
    "public_parcels": int(
        reference_summary.loc[
            reference_summary["layer"] == "parcels", "feature_count"
        ].iloc[0]
    ),
    "modeled_utility_segments": int(
        network_metrics["modeled water mains in connected graph"]
        + network_metrics["modeled gas mains"]
        + network_metrics["modeled electric distribution segments"]
    ),
    "modeled_service_connections": int(network_metrics["modeled service connections"]),
    "isolation_connections": int(isolation_summary["estimated_connections_affected"]),
    "closure_valves": str(isolation_summary["recommended_closure_valves"]),
    "direct_conflicts": int(screening["direct_intersection"].sum()),
    "top_priority_score": float(priority_table_frame.iloc[0]["priority_score"]),
    "top_priority_street": str(priority_table_frame.iloc[0]["street_name"]),
    "special_flood_hazard": bool(
        environmental["work_area_inside_special_flood_hazard_area"]
    ),
    "nearest_stream_m": float(environmental["nearest_stream_distance_m"]),
}

replacements = {
    "__REFERENCE_ROADS__": load_json(WEB_LAYER_DIR / "reference_roads.geojson"),
    "__REFERENCE_PARCELS__": load_json(
        WEB_LAYER_DIR / "reference_parcels.geojson"
    ),
    "__REFERENCE_CITY__": load_json(
        WEB_LAYER_DIR / "reference_city_boundary.geojson"
    ),
    "__REFERENCE_FLOOD__": load_json(
        WEB_LAYER_DIR / "reference_flood_zones.geojson"
    ),
    "__REFERENCE_STREAMS__": load_json(
        WEB_LAYER_DIR / "reference_streams.geojson"
    ),
    "__STUDY_AREA__": load_json(WEB_LAYER_DIR / "study_area.geojson"),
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
    "__AFFECTED_CONNECTIONS__": load_json(
        WEB_LAYER_DIR / "affected_service_connections.geojson"
    ),
    "__RANKED_WORK_ORDERS__": ranked_work_orders,
    "__PRIORITY_TABLE__": priority_table,
    "__SOURCE_MANIFEST__": load_json(WEB_LAYER_DIR / "source_manifest.json"),
    "__DASHBOARD_STATS__": dashboard_stats,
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
