"""Reproducible GIS workflow for the Buford utility-management portfolio.

Public reference geography is downloaded from authoritative Gwinnett County
ArcGIS services. Utility assets, service connections, operating conditions, and
work orders are planning-grade models created for portfolio demonstration.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from datetime import date
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "buford"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURE_DIR = PROJECT_ROOT / "outputs" / "figures"
TABLE_DIR = PROJECT_ROOT / "outputs" / "tables"
WEB_DIR = PROJECT_ROOT / "outputs" / "web_layers"

for directory in (
    RAW_DIR,
    INTERIM_DIR,
    PROCESSED_DIR,
    FIGURE_DIR,
    TABLE_DIR,
    WEB_DIR,
):
    directory.mkdir(parents=True, exist_ok=True)


STUDY_BBOX = (-84.0072, 34.1046, -83.9823, 34.1252)
CITY_HALL = (-83.994729157405, 34.114907054614)
STUDY_AREA_NAME = "Downtown Buford utility-planning study area"

SOURCE_LAYERS = {
    "roads": {
        "url": "https://gis3.gwinnettcounty.com/mapvis/rest/services/"
        "GISDataBrowser/GC_Roads/MapServer/2",
        "where": "1=1",
        "fields": (
            "CENTERLINEID,FULLNAME,ROADCLASS,OWNEDBY,MAINTBY,"
            "SPEED_LIMIT,STATUS"
        ),
        "geometry": STUDY_BBOX,
        "authority": "Gwinnett County GIS",
    },
    "parcels": {
        "url": "https://gis3.gwinnettcounty.com/mapvis/rest/services/"
        "GISDataBrowser/GC_Parcel/MapServer/6",
        "where": "1=1",
        "fields": "PCDESC,CALCULATEDACREAGE,ZONING,PROPCLAS",
        "geometry": STUDY_BBOX,
        "authority": "Gwinnett County GIS",
    },
    "city_boundary": {
        "url": "https://dwrarcgis.gwinnettcounty.com/server/rest/services/"
        "Gwinnett_Services/BackgroundData/MapServer/11",
        "where": "CITY_NAME='BUFORD'",
        "fields": "CITY_NAME",
        "geometry": None,
        "authority": "Gwinnett County GIS",
    },
    "flood_zones": {
        "url": "https://dwrarcgis.gwinnettcounty.com/server/rest/services/"
        "Gwinnett_Services/BackgroundData/MapServer/6",
        "where": "1=1",
        "fields": "FLD_ZONE,FLOODWAY,SFHA_TF",
        "geometry": STUDY_BBOX,
        "authority": "Gwinnett County GIS / FEMA flood mapping",
    },
    "streams": {
        "url": "https://dwrarcgis.gwinnettcounty.com/server/rest/services/"
        "Gwinnett_Services/BackgroundData/MapServer/13",
        "where": "1=1",
        "fields": "NAME,ORDER_,BASIN,STRAHLER",
        "geometry": STUDY_BBOX,
        "authority": "Gwinnett County GIS",
    },
}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def write_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows and not fieldnames:
        raise ValueError(f"Cannot infer columns for empty table: {path}")
    if fieldnames:
        columns = fieldnames
    else:
        columns = list(rows[0])
        columns.extend(
            key
            for row in rows[1:]
            for key in row
            if key not in columns
        )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def feature_collection(features: list[dict], name: str) -> dict:
    return {"type": "FeatureCollection", "name": name, "features": features}


def rounded(value, digits: int = 6):
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, list):
        return [rounded(item, digits) for item in value]
    if isinstance(value, dict):
        return {key: rounded(item, digits) for key, item in value.items()}
    return value


def arcgis_query(
    layer_url: str,
    where: str,
    out_fields: str,
    geometry: tuple[float, float, float, float] | None,
) -> dict:
    parameters = {
        "where": where,
        "outFields": out_fields,
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
    }
    if geometry:
        parameters.update(
            {
                "geometry": ",".join(str(value) for value in geometry),
                "geometryType": "esriGeometryEnvelope",
                "inSR": "4326",
                "spatialRel": "esriSpatialRelIntersects",
            }
        )
    request_url = f"{layer_url}/query?{urllib.parse.urlencode(parameters)}"
    request = urllib.request.Request(
        request_url,
        headers={"User-Agent": "Buford-GIS-Portfolio/1.0"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = json.load(response)
    if "error" in payload:
        raise RuntimeError(f"ArcGIS query failed: {payload['error']}")
    return payload


def iter_coordinates(value):
    if (
        isinstance(value, list)
        and len(value) >= 2
        and isinstance(value[0], (int, float))
        and isinstance(value[1], (int, float))
    ):
        yield float(value[0]), float(value[1])
    elif isinstance(value, list):
        for item in value:
            yield from iter_coordinates(item)


def geometry_bbox(geometry: dict) -> tuple[float, float, float, float]:
    coordinates = list(iter_coordinates(geometry["coordinates"]))
    longitudes = [coordinate[0] for coordinate in coordinates]
    latitudes = [coordinate[1] for coordinate in coordinates]
    return min(longitudes), min(latitudes), max(longitudes), max(latitudes)


def bbox_intersects(first, second) -> bool:
    return not (
        first[2] < second[0]
        or first[0] > second[2]
        or first[3] < second[1]
        or first[1] > second[3]
    )


def clip_ring_to_bbox(ring, bbox) -> list[list[float]]:
    boundaries = (
        ("left", bbox[0]),
        ("right", bbox[2]),
        ("bottom", bbox[1]),
        ("top", bbox[3]),
    )

    def inside(point, boundary, value):
        if boundary == "left":
            return point[0] >= value
        if boundary == "right":
            return point[0] <= value
        if boundary == "bottom":
            return point[1] >= value
        return point[1] <= value

    def intersection(start, end, boundary, value):
        if boundary in {"left", "right"}:
            fraction = (value - start[0]) / ((end[0] - start[0]) or 1e-12)
            return [value, start[1] + fraction * (end[1] - start[1])]
        fraction = (value - start[1]) / ((end[1] - start[1]) or 1e-12)
        return [start[0] + fraction * (end[0] - start[0]), value]

    output = [list(point[:2]) for point in ring]
    for boundary, value in boundaries:
        input_points = output
        output = []
        if not input_points:
            break
        previous = input_points[-1]
        for current in input_points:
            current_inside = inside(current, boundary, value)
            previous_inside = inside(previous, boundary, value)
            if current_inside:
                if not previous_inside:
                    output.append(intersection(previous, current, boundary, value))
                output.append(current)
            elif previous_inside:
                output.append(intersection(previous, current, boundary, value))
            previous = current
    if len(output) >= 3:
        if output[0] != output[-1]:
            output.append(output[0])
        return rounded(output)
    return []


def clip_polygon_geometry(geometry: dict, bbox) -> dict | None:
    source_polygons = (
        [geometry["coordinates"]]
        if geometry["type"] == "Polygon"
        else geometry["coordinates"]
    )
    clipped_polygons = []
    for polygon in source_polygons:
        clipped_rings = [
            clipped
            for ring in polygon
            for clipped in [clip_ring_to_bbox(ring, bbox)]
            if clipped
        ]
        if clipped_rings:
            clipped_polygons.append(clipped_rings)
    if not clipped_polygons:
        return None
    if len(clipped_polygons) == 1:
        return {"type": "Polygon", "coordinates": clipped_polygons[0]}
    return {"type": "MultiPolygon", "coordinates": clipped_polygons}


def trim_line_geometry(geometry: dict, bbox) -> dict | None:
    source_lines = (
        [geometry["coordinates"]]
        if geometry["type"] == "LineString"
        else geometry["coordinates"]
    )
    trimmed_lines = []
    for coordinates in source_lines:
        current = []
        for index in range(len(coordinates) - 1):
            start, end = coordinates[index], coordinates[index + 1]
            if segment_intersects_bbox(start, end, bbox):
                if not current or current[-1] != start:
                    current.append(start)
                current.append(end)
            elif len(current) >= 2:
                trimmed_lines.append(current)
                current = []
        if len(current) >= 2:
            trimmed_lines.append(current)
    if not trimmed_lines:
        return None
    if len(trimmed_lines) == 1:
        return {"type": "LineString", "coordinates": rounded(trimmed_lines[0])}
    return {"type": "MultiLineString", "coordinates": rounded(trimmed_lines)}


def point_in_ring(point: tuple[float, float], ring: list[list[float]]) -> bool:
    x_value, y_value = point
    inside = False
    previous = ring[-1]
    for current in ring:
        x_one, y_one = previous[:2]
        x_two, y_two = current[:2]
        intersects = (y_one > y_value) != (y_two > y_value)
        if intersects:
            crossing_x = (x_two - x_one) * (y_value - y_one) / (
                (y_two - y_one) or 1e-12
            ) + x_one
            if x_value < crossing_x:
                inside = not inside
        previous = current
    return inside


def point_in_geometry(point: tuple[float, float], geometry: dict) -> bool:
    geometry_type = geometry["type"]
    coordinates = geometry["coordinates"]
    if geometry_type == "Polygon":
        return point_in_ring(point, coordinates[0]) and not any(
            point_in_ring(point, hole) for hole in coordinates[1:]
        )
    if geometry_type == "MultiPolygon":
        return any(
            point_in_ring(point, polygon[0])
            and not any(point_in_ring(point, hole) for hole in polygon[1:])
            for polygon in coordinates
        )
    return False


def polygon_centroid(geometry: dict) -> tuple[float, float]:
    if geometry["type"] == "Polygon":
        ring = geometry["coordinates"][0]
    elif geometry["type"] == "MultiPolygon":
        ring = max(geometry["coordinates"], key=lambda polygon: len(polygon[0]))[0]
    else:
        raise ValueError("Centroid helper expects polygon geometry")
    unique_ring = ring[:-1] if ring and ring[0] == ring[-1] else ring
    return (
        sum(point[0] for point in unique_ring) / len(unique_ring),
        sum(point[1] for point in unique_ring) / len(unique_ring),
    )


def line_midpoint(coordinates: list[list[float]]) -> tuple[float, float]:
    if len(coordinates) == 1:
        return tuple(coordinates[0][:2])
    segment_lengths = [
        haversine_m(coordinates[index], coordinates[index + 1])
        for index in range(len(coordinates) - 1)
    ]
    halfway = sum(segment_lengths) / 2
    travelled = 0.0
    for index, segment_length in enumerate(segment_lengths):
        if travelled + segment_length >= halfway:
            fraction = (halfway - travelled) / (segment_length or 1)
            start, end = coordinates[index], coordinates[index + 1]
            return (
                start[0] + fraction * (end[0] - start[0]),
                start[1] + fraction * (end[1] - start[1]),
            )
        travelled += segment_length
    return tuple(coordinates[-1][:2])


def haversine_m(first, second) -> float:
    longitude_one, latitude_one = map(math.radians, first[:2])
    longitude_two, latitude_two = map(math.radians, second[:2])
    delta_lon = longitude_two - longitude_one
    delta_lat = latitude_two - latitude_one
    haversine_value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(latitude_one)
        * math.cos(latitude_two)
        * math.sin(delta_lon / 2) ** 2
    )
    return 6_371_008.8 * 2 * math.asin(math.sqrt(haversine_value))


def polyline_length_m(coordinates: list[list[float]]) -> float:
    return sum(
        haversine_m(coordinates[index], coordinates[index + 1])
        for index in range(len(coordinates) - 1)
    )


def local_xy(point, origin) -> tuple[float, float]:
    longitude_scale = 111_320 * math.cos(math.radians(origin[1]))
    return (
        (point[0] - origin[0]) * longitude_scale,
        (point[1] - origin[1]) * 110_540,
    )


def point_segment_distance_m(point, start, end) -> float:
    origin = point
    start_x, start_y = local_xy(start, origin)
    end_x, end_y = local_xy(end, origin)
    delta_x, delta_y = end_x - start_x, end_y - start_y
    denominator = delta_x * delta_x + delta_y * delta_y
    if denominator == 0:
        return math.hypot(start_x, start_y)
    fraction = max(
        0.0,
        min(1.0, -(start_x * delta_x + start_y * delta_y) / denominator),
    )
    return math.hypot(start_x + fraction * delta_x, start_y + fraction * delta_y)


def point_line_distance_m(point, coordinates) -> float:
    return min(
        point_segment_distance_m(point, coordinates[index], coordinates[index + 1])
        for index in range(len(coordinates) - 1)
    )


def geometry_line_parts(geometry: dict) -> list[list[list[float]]]:
    if geometry["type"] == "LineString":
        return [geometry["coordinates"]]
    if geometry["type"] == "MultiLineString":
        return geometry["coordinates"]
    return []


def segment_intersects_bbox(start, end, bbox) -> bool:
    if bbox[0] <= start[0] <= bbox[2] and bbox[1] <= start[1] <= bbox[3]:
        return True
    if bbox[0] <= end[0] <= bbox[2] and bbox[1] <= end[1] <= bbox[3]:
        return True

    def orientation(first, second, third):
        value = (second[1] - first[1]) * (third[0] - second[0]) - (
            second[0] - first[0]
        ) * (third[1] - second[1])
        if abs(value) < 1e-12:
            return 0
        return 1 if value > 0 else 2

    def intersects(first, second, third, fourth):
        return (
            orientation(first, second, third) != orientation(first, second, fourth)
            and orientation(third, fourth, first) != orientation(third, fourth, second)
        )

    corners = [
        (bbox[0], bbox[1]),
        (bbox[2], bbox[1]),
        (bbox[2], bbox[3]),
        (bbox[0], bbox[3]),
    ]
    return any(
        intersects(start, end, corners[index], corners[(index + 1) % 4])
        for index in range(4)
    )


def line_intersects_bbox(coordinates, bbox) -> bool:
    return any(
        segment_intersects_bbox(coordinates[index], coordinates[index + 1], bbox)
        for index in range(len(coordinates) - 1)
    )


def deterministic_number(key: str, minimum: int, maximum: int) -> int:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return minimum + int(digest[:10], 16) % (maximum - minimum + 1)


def normalize_land_use(description: str | None) -> str:
    value = (description or "Other").lower()
    if any(word in value for word in ("residential", "townhome", "duplex", "mobile")):
        return "residential"
    if any(word in value for word in ("retail", "office", "commercial", "mixed")):
        return "commercial"
    if any(word in value for word in ("warehouse", "industrial", "manufactur")):
        return "industrial"
    if any(
        word in value
        for word in ("religious", "school", "city of", "government", "public")
    ):
        return "institutional"
    if any(word in value for word in ("vacant", "residual", "hoa", "common area")):
        return "vacant"
    return "other"


def modeled_connections(description: str | None, acreage) -> int:
    value = (description or "").lower()
    acres = float(acreage or 0)
    if "duplex" in value:
        return 2
    if "apartment" in value:
        return max(4, min(40, round(acres * 8)))
    group = normalize_land_use(description)
    return {
        "residential": 1,
        "commercial": 2,
        "industrial": 1,
        "institutional": 3,
        "vacant": 0,
        "other": 1,
    }[group]


def study_area_feature() -> dict:
    minimum_lon, minimum_lat, maximum_lon, maximum_lat = STUDY_BBOX
    ring = [
        [minimum_lon, minimum_lat],
        [maximum_lon, minimum_lat],
        [maximum_lon, maximum_lat],
        [minimum_lon, maximum_lat],
        [minimum_lon, minimum_lat],
    ]
    return {
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [ring]},
        "properties": {
            "study_area": STUDY_AREA_NAME,
            "area_sq_miles": 2.02,
            "data_class": "analyst_defined_boundary",
        },
    }


def normalize_source_features(layer_name: str, payload: dict, city_geometry: dict) -> dict:
    features = []
    source_features = payload.get("features", [])
    if layer_name == "roads":
        source_features = sorted(
            source_features,
            key=lambda feature: int(
                feature.get("properties", {}).get("CENTERLINEID") or 0
            ),
        )
    elif layer_name == "parcels":
        source_features = sorted(
            source_features,
            key=lambda feature: polygon_centroid(feature["geometry"]),
        )
    for index, source_feature in enumerate(source_features, start=1):
        geometry = rounded(source_feature["geometry"])
        properties = source_feature.get("properties", {})
        if layer_name == "flood_zones":
            geometry = clip_polygon_geometry(geometry, STUDY_BBOX)
            if geometry is None:
                continue
        if layer_name == "streams":
            geometry = trim_line_geometry(
                geometry,
                (
                    STUDY_BBOX[0] - 0.002,
                    STUDY_BBOX[1] - 0.002,
                    STUDY_BBOX[2] + 0.002,
                    STUDY_BBOX[3] + 0.002,
                ),
            )
            if geometry is None:
                continue
        if layer_name == "roads":
            normalized = {
                "road_id": f"RD-{int(properties.get('CENTERLINEID') or index):07d}",
                "street_name": (properties.get("FULLNAME") or "Unnamed street").strip(),
                "road_class": properties.get("ROADCLASS") or "Unknown",
                "owned_by": properties.get("OWNEDBY") or "Unknown",
                "maintained_by": properties.get("MAINTBY") or "Unknown",
                "speed_limit_mph": properties.get("SPEED_LIMIT"),
                "status": properties.get("STATUS") or "Unknown",
                "data_class": "public_reference",
            }
        elif layer_name == "parcels":
            centroid = polygon_centroid(geometry)
            description = properties.get("PCDESC") or "Other"
            normalized = {
                "parcel_id": f"BUF-P{index:04d}",
                "land_use_group": normalize_land_use(description),
                "land_use_description": description,
                "zoning": properties.get("ZONING") or "Not reported",
                "calculated_acres": round(
                    float(properties.get("CALCULATEDACREAGE") or 0), 3
                ),
                "inside_buford_city": point_in_geometry(centroid, city_geometry),
                "data_class": "public_reference_no_owner_or_address",
            }
        elif layer_name == "city_boundary":
            normalized = {
                "city_name": properties.get("CITY_NAME") or "BUFORD",
                "data_class": "public_reference",
            }
        elif layer_name == "flood_zones":
            normalized = {
                "flood_zone": properties.get("FLD_ZONE") or "Unknown",
                "floodway": properties.get("FLOODWAY") or "Not reported",
                "special_flood_hazard": properties.get("SFHA_TF") or "Not reported",
                "data_class": "public_reference",
            }
        elif layer_name == "streams":
            normalized = {
                "stream_name": properties.get("NAME") or "Unnamed stream",
                "stream_order": properties.get("ORDER_"),
                "basin": properties.get("BASIN") or "Not reported",
                "strahler_order": properties.get("STRAHLER"),
                "data_class": "public_reference",
            }
        else:
            raise ValueError(f"Unknown layer: {layer_name}")
        features.append(
            {"type": "Feature", "geometry": geometry, "properties": normalized}
        )
    return feature_collection(features, layer_name)


def stage_01_download_reference_data() -> dict:
    raw_payloads = {}
    for layer_name, specification in SOURCE_LAYERS.items():
        raw_payloads[layer_name] = arcgis_query(
            specification["url"],
            specification["where"],
            specification["fields"],
            specification["geometry"],
        )
    city_payload = raw_payloads["city_boundary"]
    if len(city_payload.get("features", [])) != 1:
        raise RuntimeError("Expected exactly one Buford city-boundary feature")
    city_geometry = city_payload["features"][0]["geometry"]

    normalized_layers = {}
    for layer_name, payload in raw_payloads.items():
        normalized = normalize_source_features(layer_name, payload, city_geometry)
        normalized_layers[layer_name] = normalized
        write_json(RAW_DIR / f"{layer_name}.geojson", normalized)
        write_json(WEB_DIR / f"reference_{layer_name}.geojson", normalized)

    study_area = feature_collection([study_area_feature()], "study_area")
    write_json(RAW_DIR / "study_area.geojson", study_area)
    write_json(WEB_DIR / "study_area.geojson", study_area)

    manifest = {
        "project": "Buford Multi-Utility Asset Management and Capital Planning",
        "study_area": STUDY_AREA_NAME,
        "accessed_on": date.today().isoformat(),
        "spatial_reference": "EPSG:4326",
        "privacy_note": (
            "Parcel owner, mailing-address, tax-value, and street-address fields "
            "were not requested or retained."
        ),
        "modeling_note": (
            "Utility assets and operating attributes are modeled and must not be "
            "used for locating, excavation, engineering design, or emergency response."
        ),
        "sources": {
            name: {
                "authority": specification["authority"],
                "service_url": specification["url"],
                "where": specification["where"],
                "requested_fields": specification["fields"],
                "feature_count": len(normalized_layers[name]["features"]),
            }
            for name, specification in SOURCE_LAYERS.items()
        },
    }
    write_json(RAW_DIR / "source_manifest.json", manifest)
    write_json(WEB_DIR / "source_manifest.json", manifest)

    rows = [
        {
            "layer": layer_name,
            "feature_count": len(collection["features"]),
            "data_class": collection["features"][0]["properties"]["data_class"]
            if collection["features"]
            else "empty",
        }
        for layer_name, collection in normalized_layers.items()
    ]
    write_csv(TABLE_DIR / "reference_layer_summary.csv", rows)
    return {"manifest": manifest, "summary": rows}


def stage_02_validate_reference_data() -> dict:
    expected = {
        "roads": ("LineString", 200),
        "parcels": ("Polygon", 500),
        "city_boundary": ("Polygon", 1),
        "flood_zones": ("Polygon", 1),
        "streams": ("LineString", 1),
    }
    checks = []
    layer_summary = []
    prohibited_parcel_fields = {
        "owner",
        "owner1",
        "owner2",
        "mailaddr",
        "locaddr",
        "taxpin",
        "totval1",
    }
    for layer_name, (geometry_family, minimum_count) in expected.items():
        collection = read_json(RAW_DIR / f"{layer_name}.geojson")
        features = collection["features"]
        geometry_types = {feature["geometry"]["type"] for feature in features}
        accepted_types = {geometry_family, f"Multi{geometry_family}"}
        coordinate_values = [
            coordinate
            for feature in features
            for coordinate in iter_coordinates(feature["geometry"]["coordinates"])
        ]
        coordinates_valid = all(
            -180 <= longitude <= 180 and -90 <= latitude <= 90
            for longitude, latitude in coordinate_values
        )
        checks.extend(
            [
                {
                    "layer": layer_name,
                    "check": "minimum feature count",
                    "passed": len(features) >= minimum_count,
                    "detail": f"{len(features)} features; expected at least {minimum_count}",
                },
                {
                    "layer": layer_name,
                    "check": "geometry type",
                    "passed": geometry_types.issubset(accepted_types),
                    "detail": ", ".join(sorted(geometry_types)),
                },
                {
                    "layer": layer_name,
                    "check": "WGS84 coordinate range",
                    "passed": coordinates_valid,
                    "detail": "all coordinates fall within longitude/latitude bounds",
                },
            ]
        )
        identifiers = [
            next(
                (
                    value
                    for key, value in feature["properties"].items()
                    if key.endswith("_id")
                ),
                None,
            )
            for feature in features
        ]
        if any(identifier is not None for identifier in identifiers):
            populated = [identifier for identifier in identifiers if identifier is not None]
            checks.append(
                {
                    "layer": layer_name,
                    "check": "normalized identifiers are unique",
                    "passed": len(populated) == len(set(populated)),
                    "detail": f"{len(set(populated))} unique IDs",
                }
            )
        layer_summary.append(
            {
                "layer": layer_name,
                "feature_count": len(features),
                "geometry_types": ", ".join(sorted(geometry_types)),
                "source_class": "authoritative public reference",
            }
        )

    parcel_collection = read_json(RAW_DIR / "parcels.geojson")
    parcel_fields = {
        field.lower()
        for feature in parcel_collection["features"]
        for field in feature["properties"]
    }
    checks.append(
        {
            "layer": "parcels",
            "check": "no owner, mailing, address, or tax-value fields retained",
            "passed": prohibited_parcel_fields.isdisjoint(parcel_fields),
            "detail": "privacy-sensitive source attributes were excluded",
        }
    )
    checks.append(
        {
            "layer": "all",
            "check": "all data-quality checks pass",
            "passed": all(check["passed"] for check in checks),
            "detail": "portfolio release gate",
        }
    )
    write_csv(TABLE_DIR / "reference_data_quality_report.csv", checks)
    write_csv(TABLE_DIR / "reference_layer_summary.csv", layer_summary)
    if not all(check["passed"] for check in checks):
        failed = [check for check in checks if not check["passed"]]
        raise AssertionError(f"Reference-data QA failed: {failed}")
    return {"checks": checks, "summary": layer_summary}


def node_key(coordinate) -> tuple[float, float]:
    return round(coordinate[0], 5), round(coordinate[1], 5)


def largest_component(edge_records: list[dict]) -> set[tuple[float, float]]:
    adjacency = defaultdict(set)
    for edge in edge_records:
        adjacency[edge["from_key"]].add(edge["to_key"])
        adjacency[edge["to_key"]].add(edge["from_key"])
    visited = set()
    components = []
    for start in adjacency:
        if start in visited:
            continue
        component = set()
        queue = deque([start])
        visited.add(start)
        while queue:
            current = queue.popleft()
            component.add(current)
            for neighbor in adjacency[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        components.append(component)
    return max(components, key=len)


def utility_attributes(utility: str, road: dict, asset_id: str) -> dict:
    road_class = road["properties"]["road_class"]
    install_year = deterministic_number(asset_id, 1968, 2021)
    condition_score = deterministic_number(f"{asset_id}-condition", 48, 94)
    base = {
        "asset_id": asset_id,
        "utility": utility,
        "street_name": road["properties"]["street_name"],
        "road_class": road_class,
        "owner": "City of Buford (modeled)",
        "status": "active",
        "install_year": install_year,
        "condition_score": condition_score,
        "condition": (
            "good"
            if condition_score >= 75
            else "fair"
            if condition_score >= 50
            else "poor"
        ),
        "length_m": round(polyline_length_m(road["geometry"]["coordinates"]), 1),
        "data_class": "planning_grade_modeled_asset",
        "location_confidence": "conceptual—not for field locating",
    }
    if utility == "water":
        diameter = {
            "Freeway": 16,
            "Major Arterial": 12,
            "Minor Arterial": 10,
            "Major Collector": 8,
            "Secondary Local": 6,
        }.get(road_class, 6)
        material = (
            "cast_iron"
            if install_year < 1976
            else "ductile_iron"
            if install_year < 2001
            else "pvc"
        )
        base.update(
            {
                "diameter_in": diameter,
                "material": material,
                "pressure_zone": "BUF-DT-01",
                "break_history_10yr": deterministic_number(
                    f"{asset_id}-breaks", 0, 2
                ),
            }
        )
    elif utility == "gas":
        base.update(
            {
                "diameter_in": 6
                if road_class in {"Freeway", "Major Arterial"}
                else 4,
                "material": "steel" if install_year < 1990 else "polyethylene",
                "pressure_class": "distribution",
                "modeled_depth_ft": 3.0,
            }
        )
    else:
        base.update(
            {
                "placement": (
                    "underground"
                    if deterministic_number(f"{asset_id}-placement", 0, 9) >= 3
                    else "overhead"
                ),
                "voltage_class": "primary_distribution",
                "modeled_voltage_kv": 12.47,
            }
        )
    return base


def offset_coordinates(coordinates, latitude_offset: float) -> list[list[float]]:
    return [[point[0], round(point[1] + latitude_offset, 6)] for point in coordinates]


def stage_03_build_modeled_network() -> dict:
    roads = read_json(RAW_DIR / "roads.geojson")["features"]
    parcels = read_json(RAW_DIR / "parcels.geojson")["features"]
    valid_roads = [
        road
        for road in roads
        if road["geometry"]["type"] == "LineString"
        and len(road["geometry"]["coordinates"]) >= 2
        and road["properties"]["status"].lower() == "current"
    ]
    candidate_edges = []
    for road in valid_roads:
        coordinates = road["geometry"]["coordinates"]
        candidate_edges.append(
            {
                "road": road,
                "from_key": node_key(coordinates[0]),
                "to_key": node_key(coordinates[-1]),
            }
        )
    component_nodes = largest_component(candidate_edges)
    connected_edges = [
        edge
        for edge in candidate_edges
        if edge["from_key"] in component_nodes and edge["to_key"] in component_nodes
    ]
    node_ids = {
        key: f"WN-{index:04d}"
        for index, key in enumerate(sorted(component_nodes), start=1)
    }
    water_features = []
    edge_records = []
    for index, edge in enumerate(connected_edges, start=1):
        road = edge["road"]
        asset_id = f"WM-{index:04d}"
        properties = utility_attributes("water", road, asset_id)
        properties.update(
            {
                "edge_id": f"WE-{index:04d}",
                "from_node": node_ids[edge["from_key"]],
                "to_node": node_ids[edge["to_key"]],
                "estimated_service_connections": 0,
                "critical_service_count": 0,
            }
        )
        feature = {
            "type": "Feature",
            "geometry": road["geometry"],
            "properties": properties,
        }
        water_features.append(feature)
        edge_records.append(
            {
                "feature": feature,
                "from_key": edge["from_key"],
                "to_key": edge["to_key"],
            }
        )

    service_features = []
    edge_by_id = {
        feature["properties"]["edge_id"]: feature for feature in water_features
    }
    for index, parcel in enumerate(parcels, start=1):
        centroid = polygon_centroid(parcel["geometry"])
        connections = modeled_connections(
            parcel["properties"]["land_use_description"],
            parcel["properties"]["calculated_acres"],
        )
        if connections <= 0:
            continue
        nearest = min(
            water_features,
            key=lambda feature: point_line_distance_m(
                centroid, feature["geometry"]["coordinates"]
            ),
        )
        distance_m = point_line_distance_m(centroid, nearest["geometry"]["coordinates"])
        assigned = distance_m <= 150
        assigned_edge_id = nearest["properties"]["edge_id"] if assigned else None
        land_use_group = parcel["properties"]["land_use_group"]
        service_feature = {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": list(centroid)},
            "properties": {
                "service_id": f"SC-{index:04d}",
                "land_use_group": land_use_group,
                "estimated_connections": connections,
                "critical_service": land_use_group == "institutional",
                "assigned_edge_id": assigned_edge_id,
                "distance_to_modeled_main_m": round(distance_m, 1),
                "inside_buford_city": parcel["properties"]["inside_buford_city"],
                "data_class": "modeled_service_estimate_from_public_parcel",
            },
        }
        service_features.append(service_feature)
        if assigned:
            edge_by_id[assigned_edge_id]["properties"][
                "estimated_service_connections"
            ] += connections
            if land_use_group == "institutional":
                edge_by_id[assigned_edge_id]["properties"][
                    "critical_service_count"
                ] += 1

    focal_candidates = [
        feature
        for feature in water_features
        if feature["properties"]["street_name"]
        in {"S LEE ST", "BUFORD HWY", "E MAIN ST", "W MAIN ST"}
        and feature["properties"]["road_class"] != "Secondary Local"
    ]
    if not focal_candidates:
        focal_candidates = water_features
    focal_feature = max(
        focal_candidates,
        key=lambda feature: (
            feature["properties"]["estimated_service_connections"] * 20
            - haversine_m(
                line_midpoint(feature["geometry"]["coordinates"]), CITY_HALL
            )
            / 25
        ),
    )
    focal_properties = focal_feature["properties"]
    focal_properties.update(
        {
            "install_year": 1962,
            "material": "cast_iron",
            "condition_score": 15,
            "condition": "poor",
            "break_history_10yr": 3,
            "scenario_asset": True,
        }
    )

    adjacency = defaultdict(set)
    edge_count_by_node = defaultdict(int)
    for edge in edge_records:
        adjacency[edge["from_key"]].add(edge["to_key"])
        adjacency[edge["to_key"]].add(edge["from_key"])
        edge_count_by_node[edge["from_key"]] += 1
        edge_count_by_node[edge["to_key"]] += 1

    focal_node_ids = {
        focal_properties["from_node"],
        focal_properties["to_node"],
    }
    valve_node_keys = {
        key
        for key, degree in edge_count_by_node.items()
        if degree >= 3
        or node_ids[key] in focal_node_ids
        or (
            degree == 2
            and deterministic_number(f"{key}-valve", 0, 9) == 0
        )
    }
    source_key = min(component_nodes, key=lambda key: (key[0], -key[1]))
    water_device_features = []
    valve_id_by_node = {}
    for index, key in enumerate(sorted(valve_node_keys), start=1):
        valve_id = f"WV-{index:04d}"
        valve_id_by_node[node_ids[key]] = valve_id
        water_device_features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": list(key)},
                "properties": {
                    "asset_id": valve_id,
                    "asset_type": "water_valve",
                    "utility": "water",
                    "node_id": node_ids[key],
                    "status": "open",
                    "operable": deterministic_number(f"{valve_id}-operable", 0, 19)
                    > 0,
                    "last_inspection_year": deterministic_number(
                        f"{valve_id}-inspection", 2020, 2026
                    ),
                    "data_class": "planning_grade_modeled_asset",
                },
            }
        )

    node_features = []
    for key in sorted(component_nodes):
        node_id = node_ids[key]
        node_features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": list(key)},
                "properties": {
                    "node_id": node_id,
                    "node_role": (
                        "source"
                        if key == source_key
                        else "valve"
                        if node_id in valve_id_by_node
                        else "junction"
                    ),
                    "valve_id": valve_id_by_node.get(node_id),
                    "degree": edge_count_by_node[key],
                    "data_class": "modeled_network_topology",
                },
            }
        )

    nonlocal_roads = [
        road
        for road in valid_roads
        if road["properties"]["road_class"] != "Secondary Local"
    ]
    gas_features = []
    electric_features = []
    for index, road in enumerate(nonlocal_roads, start=1):
        gas_id = f"GM-{index:04d}"
        electric_id = f"EL-{index:04d}"
        gas_features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": offset_coordinates(
                        road["geometry"]["coordinates"], -0.000035
                    ),
                },
                "properties": utility_attributes("gas", road, gas_id),
            }
        )
        electric_features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": offset_coordinates(
                        road["geometry"]["coordinates"], 0.000035
                    ),
                },
                "properties": utility_attributes("electric", road, electric_id),
            }
        )

    other_devices = []
    for index, feature in enumerate(gas_features[::12], start=1):
        other_devices.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": list(line_midpoint(feature["geometry"]["coordinates"])),
                },
                "properties": {
                    "asset_id": f"GV-{index:03d}",
                    "asset_type": "gas_valve",
                    "utility": "gas",
                    "status": "open",
                    "data_class": "planning_grade_modeled_asset",
                },
            }
        )
    for index, feature in enumerate(electric_features[::8], start=1):
        other_devices.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": list(line_midpoint(feature["geometry"]["coordinates"])),
                },
                "properties": {
                    "asset_id": f"TX-{index:03d}",
                    "asset_type": "transformer",
                    "utility": "electric",
                    "status": "active",
                    "capacity_kva": deterministic_number(
                        f"TX-{index:03d}-capacity", 1, 4
                    )
                    * 75,
                    "data_class": "planning_grade_modeled_asset",
                },
            }
        )

    work_center = line_midpoint(focal_feature["geometry"]["coordinates"])
    longitude_half = 42 / (
        111_320 * math.cos(math.radians(work_center[1]))
    )
    latitude_half = 26 / 110_540
    work_bbox = (
        work_center[0] - longitude_half,
        work_center[1] - latitude_half,
        work_center[0] + longitude_half,
        work_center[1] + latitude_half,
    )
    work_ring = [
        [work_bbox[0], work_bbox[1]],
        [work_bbox[2], work_bbox[1]],
        [work_bbox[2], work_bbox[3]],
        [work_bbox[0], work_bbox[3]],
        [work_bbox[0], work_bbox[1]],
    ]
    work_area = feature_collection(
        [
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [work_ring]},
                "properties": {
                    "project_id": "CIP-2027-014",
                    "project_name": (
                        f"{focal_properties['street_name'].title()} water-main "
                        "rehabilitation"
                    ),
                    "work_type": "modeled water-main rehabilitation",
                    "status": "concept planning",
                    "street_name": focal_properties["street_name"],
                    "failed_edge_id": focal_properties["edge_id"],
                    "data_class": "analyst_defined_modeled_scenario",
                },
            }
        ],
        "excavation_work_area",
    )

    all_lines = feature_collection(
        water_features + gas_features + electric_features,
        "modeled_utility_lines",
    )
    devices = feature_collection(
        water_device_features + other_devices,
        "modeled_utility_devices",
    )
    water_nodes = feature_collection(node_features, "water_network_nodes")
    water_edges = feature_collection(water_features, "water_network_edges")
    connections = feature_collection(service_features, "modeled_service_connections")
    outputs = {
        WEB_DIR / "utility_lines.geojson": all_lines,
        WEB_DIR / "utility_devices.geojson": devices,
        WEB_DIR / "excavation_work_area.geojson": work_area,
        WEB_DIR / "modeled_service_connections.geojson": connections,
        WEB_DIR / "water_network_nodes.geojson": water_nodes,
        WEB_DIR / "water_network_edges.geojson": water_edges,
        PROCESSED_DIR / "water_network_nodes.geojson": water_nodes,
        PROCESSED_DIR / "water_network_edges.geojson": water_edges,
    }
    for path, value in outputs.items():
        write_json(path, value)

    scenario = {
        "project_id": "CIP-2027-014",
        "failed_edge_id": focal_properties["edge_id"],
        "failed_asset_id": focal_properties["asset_id"],
        "street_name": focal_properties["street_name"],
        "source_node": node_ids[source_key],
        "work_center": list(work_center),
        "work_bbox": list(work_bbox),
    }
    write_json(PROCESSED_DIR / "scenario_config.json", scenario)
    write_json(WEB_DIR / "scenario_config.json", scenario)

    edge_rows = [feature["properties"] for feature in water_features]
    node_rows = [feature["properties"] for feature in node_features]
    write_csv(TABLE_DIR / "water_network_edges.csv", edge_rows)
    write_csv(TABLE_DIR / "water_network_nodes.csv", node_rows)
    summary = [
        {
            "metric": "public road centerlines evaluated",
            "value": len(valid_roads),
        },
        {
            "metric": "modeled water mains in connected graph",
            "value": len(water_features),
        },
        {"metric": "modeled gas mains", "value": len(gas_features)},
        {
            "metric": "modeled electric distribution segments",
            "value": len(electric_features),
        },
        {
            "metric": "modeled service connections",
            "value": sum(
                feature["properties"]["estimated_connections"]
                for feature in service_features
                if feature["properties"]["assigned_edge_id"]
            ),
        },
    ]
    write_csv(TABLE_DIR / "modeled_network_summary.csv", summary)
    topology_checks = [
        {
            "check": "water graph uses largest connected road component",
            "passed": len(component_nodes) > 100,
            "detail": f"{len(component_nodes)} connected nodes",
        },
        {
            "check": "every water edge references valid nodes",
            "passed": all(
                feature["properties"]["from_node"] in set(node_ids.values())
                and feature["properties"]["to_node"] in set(node_ids.values())
                for feature in water_features
            ),
            "detail": f"{len(water_features)} valid edges",
        },
        {
            "check": "scenario edge has two modeled endpoint valves",
            "passed": focal_node_ids.issubset(valve_id_by_node),
            "detail": ", ".join(sorted(focal_node_ids)),
        },
        {
            "check": "service assignments are bounded",
            "passed": all(
                feature["properties"]["distance_to_modeled_main_m"] >= 0
                for feature in service_features
            ),
            "detail": "all distances are nonnegative",
        },
    ]
    write_csv(TABLE_DIR / "water_topology_checks.csv", topology_checks)
    if not all(check["passed"] for check in topology_checks):
        raise AssertionError(f"Modeled-network QA failed: {topology_checks}")
    return {
        "scenario": scenario,
        "summary": summary,
        "topology_checks": topology_checks,
    }


def stage_04_isolation_analysis() -> dict:
    water_edges = read_json(PROCESSED_DIR / "water_network_edges.geojson")
    water_nodes = read_json(PROCESSED_DIR / "water_network_nodes.geojson")
    devices = read_json(WEB_DIR / "utility_devices.geojson")
    services = read_json(WEB_DIR / "modeled_service_connections.geojson")
    scenario = read_json(PROCESSED_DIR / "scenario_config.json")

    edge_by_id = {
        feature["properties"]["edge_id"]: feature
        for feature in water_edges["features"]
    }
    failed_edge = edge_by_id[scenario["failed_edge_id"]]
    closure_node_ids = {
        failed_edge["properties"]["from_node"],
        failed_edge["properties"]["to_node"],
    }
    valve_features = [
        feature
        for feature in devices["features"]
        if feature["properties"].get("asset_type") == "water_valve"
        and feature["properties"].get("node_id") in closure_node_ids
    ]
    closure_valve_ids = [
        feature["properties"]["asset_id"] for feature in valve_features
    ]
    affected_edge_ids = {scenario["failed_edge_id"]}
    impacted_services = [
        feature
        for feature in services["features"]
        if feature["properties"].get("assigned_edge_id") in affected_edge_ids
    ]
    impacted_connections = sum(
        feature["properties"]["estimated_connections"]
        for feature in impacted_services
    )
    total_connections = sum(
        feature["properties"]["estimated_connections"]
        for feature in services["features"]
        if feature["properties"].get("assigned_edge_id")
    )
    critical_services = sum(
        1
        for feature in impacted_services
        if feature["properties"]["critical_service"]
    )

    isolation_features = []
    for feature in water_edges["features"]:
        copied = json.loads(json.dumps(feature))
        edge_id = copied["properties"]["edge_id"]
        copied["properties"]["isolation_status"] = (
            "failed" if edge_id == scenario["failed_edge_id"] else "supplied"
        )
        copied["properties"]["targeted_isolation"] = edge_id in affected_edge_ids
        isolation_features.append(copied)
    closures = []
    for feature in valve_features:
        copied = json.loads(json.dumps(feature))
        copied["properties"]["recommended_action"] = "close"
        copied["properties"]["scenario_role"] = "targeted isolation boundary"
        closures.append(copied)

    write_json(
        WEB_DIR / "water_isolation_edges.geojson",
        feature_collection(isolation_features, "water_isolation_edges"),
    )
    write_json(
        WEB_DIR / "recommended_valve_closures.geojson",
        feature_collection(closures, "recommended_valve_closures"),
    )
    write_json(
        WEB_DIR / "affected_service_connections.geojson",
        feature_collection(impacted_services, "affected_service_connections"),
    )

    comparison = [
        {
            "scenario": "targeted two-valve isolation",
            "valves_to_close": len(closure_valve_ids),
            "modeled_edges_out_of_service": len(affected_edge_ids),
            "estimated_connections_affected": impacted_connections,
            "critical_services_affected": critical_services,
        },
        {
            "scenario": "downtown pressure-zone shutdown proxy",
            "valves_to_close": 1,
            "modeled_edges_out_of_service": len(water_edges["features"]),
            "estimated_connections_affected": total_connections,
            "critical_services_affected": sum(
                1
                for feature in services["features"]
                if feature["properties"]["critical_service"]
                and feature["properties"].get("assigned_edge_id")
            ),
        },
    ]
    summary = [
        {
            "project_id": scenario["project_id"],
            "failed_edge_id": scenario["failed_edge_id"],
            "street_name": scenario["street_name"],
            "recommended_closure_valves": ", ".join(closure_valve_ids),
            "estimated_connections_affected": impacted_connections,
            "critical_services_affected": critical_services,
            "modeled_edges_isolated": len(affected_edge_ids),
        }
    ]
    checks = [
        {
            "check": "failed edge exists",
            "passed": scenario["failed_edge_id"] in edge_by_id,
            "detail": scenario["failed_edge_id"],
        },
        {
            "check": "two endpoint valves support targeted isolation",
            "passed": len(closure_valve_ids) == 2,
            "detail": ", ".join(closure_valve_ids),
        },
        {
            "check": "targeted isolation affects fewer connections than zone shutdown",
            "passed": 0 < impacted_connections < total_connections,
            "detail": f"{impacted_connections} versus {total_connections}",
        },
        {
            "check": "affected service records match summary",
            "passed": sum(
                feature["properties"]["estimated_connections"]
                for feature in impacted_services
            )
            == impacted_connections,
            "detail": f"{len(impacted_services)} service-location records",
        },
    ]
    write_csv(TABLE_DIR / "water_isolation_scenario_comparison.csv", comparison)
    write_csv(TABLE_DIR / "water_isolation_summary.csv", summary)
    write_csv(TABLE_DIR / "water_isolation_checks.csv", checks)
    write_csv(
        TABLE_DIR / "water_isolation_affected_assets.csv",
        [feature["properties"] for feature in impacted_services],
    )
    if not all(check["passed"] for check in checks):
        raise AssertionError(f"Isolation QA failed: {checks}")
    return {"comparison": comparison, "summary": summary, "checks": checks}


def stage_05_conflict_analysis() -> dict:
    utility_lines = read_json(WEB_DIR / "utility_lines.geojson")
    work_area = read_json(WEB_DIR / "excavation_work_area.geojson")
    flood_zones = read_json(RAW_DIR / "flood_zones.geojson")
    streams = read_json(RAW_DIR / "streams.geojson")
    work_feature = work_area["features"][0]
    work_bbox = geometry_bbox(work_feature["geometry"])
    work_center = (
        (work_bbox[0] + work_bbox[2]) / 2,
        (work_bbox[1] + work_bbox[3]) / 2,
    )
    screened_rows = []
    conflict_features = []
    evaluated = [
        feature
        for feature in utility_lines["features"]
        if feature["properties"]["utility"] in {"gas", "electric"}
    ]
    for feature in evaluated:
        coordinates = feature["geometry"]["coordinates"]
        direct = line_intersects_bbox(coordinates, work_bbox)
        distance_m = point_line_distance_m(work_center, coordinates)
        result = (
            "direct conflict"
            if direct
            else "nearby coordination"
            if distance_m <= 75
            else "outside screening distance"
        )
        priority = (
            "critical"
            if direct
            else "review"
            if distance_m <= 75
            else "routine"
        )
        row = {
            "asset_id": feature["properties"]["asset_id"],
            "utility": feature["properties"]["utility"],
            "street_name": feature["properties"]["street_name"],
            "distance_m": round(distance_m, 1),
            "direct_intersection": direct,
            "screening_result": result,
            "planning_priority": priority,
            "planning_action": (
                "811 locate request, owner coordination, and field verification"
                if direct
                else "review during 30 percent design"
                if distance_m <= 75
                else "retain in utility coordination register"
            ),
        }
        screened_rows.append(row)
        if direct or distance_m <= 75:
            copied = json.loads(json.dumps(feature))
            copied["properties"].update(row)
            conflict_features.append(copied)

    containing_flood_zones = [
        feature
        for feature in flood_zones["features"]
        if point_in_geometry(work_center, feature["geometry"])
    ]
    in_mapped_flood_zone = bool(containing_flood_zones)
    in_special_flood_hazard = any(
        feature["properties"]["flood_zone"] in {"A", "AE", "1 PCT FUTURE CONDITIONS"}
        or str(feature["properties"].get("special_flood_hazard", "")).upper()
        in {"T", "TRUE", "YES"}
        for feature in containing_flood_zones
    )
    intersecting_flood_zones = sorted(
        {
            feature["properties"]["flood_zone"]
            for feature in flood_zones["features"]
            if bbox_intersects(work_bbox, geometry_bbox(feature["geometry"]))
        }
    )
    nearest_stream_distance = min(
        point_line_distance_m(work_center, coordinates)
        for feature in streams["features"]
        for coordinates in geometry_line_parts(feature["geometry"])
    )
    environmental = [
        {
            "project_id": work_feature["properties"]["project_id"],
            "work_area_inside_mapped_flood_zone": in_mapped_flood_zone,
            "work_area_inside_special_flood_hazard_area": in_special_flood_hazard,
            "containing_flood_zone_labels": ", ".join(
                sorted(
                    {
                        feature["properties"]["flood_zone"]
                        for feature in containing_flood_zones
                    }
                )
            )
            or "none",
            "intersecting_flood_zone_labels": ", ".join(intersecting_flood_zones)
            or "none",
            "nearest_stream_distance_m": round(nearest_stream_distance, 1),
            "environmental_review_flag": (
                in_special_flood_hazard or nearest_stream_distance <= 60
            ),
        }
    ]
    direct_conflicts = [
        row for row in screened_rows if row["direct_intersection"]
    ]
    coordination = [
        row
        for row in screened_rows
        if row["planning_priority"] in {"critical", "review"}
    ]
    checks = [
        {
            "check": "all modeled gas and electric assets evaluated",
            "passed": len(screened_rows) == len(evaluated),
            "detail": f"{len(evaluated)} assets",
        },
        {
            "check": "screening distances are nonnegative",
            "passed": all(row["distance_m"] >= 0 for row in screened_rows),
            "detail": "all results valid",
        },
        {
            "check": "work area produces cross-utility conflicts",
            "passed": {row["utility"] for row in direct_conflicts}
            == {"gas", "electric"},
            "detail": (
                f"{sum(row['utility'] == 'gas' for row in direct_conflicts)} gas; "
                f"{sum(row['utility'] == 'electric' for row in direct_conflicts)} electric"
            ),
        },
        {
            "check": "environmental context evaluated",
            "passed": nearest_stream_distance >= 0,
            "detail": f"nearest mapped stream {nearest_stream_distance:.1f} m",
        },
    ]
    write_csv(TABLE_DIR / "excavation_asset_screening.csv", screened_rows)
    write_csv(TABLE_DIR / "excavation_coordination_list.csv", coordination)
    write_csv(TABLE_DIR / "excavation_conflict_checks.csv", checks)
    write_csv(TABLE_DIR / "environmental_context_summary.csv", environmental)
    write_json(
        WEB_DIR / "excavation_conflict_assets.geojson",
        feature_collection(conflict_features, "excavation_conflict_assets"),
    )
    write_json(
        WEB_DIR / "excavation_screening_results.geojson",
        feature_collection(conflict_features, "excavation_screening_results"),
    )
    if not all(check["passed"] for check in checks):
        raise AssertionError(f"Conflict-analysis QA failed: {checks}")
    return {
        "screened": screened_rows,
        "coordination": coordination,
        "environmental": environmental,
        "checks": checks,
    }


def score_age(install_year: int) -> float:
    asset_age = date.today().year - int(install_year)
    return min(100, max(0, asset_age / 60 * 100))


def stage_06_priority_analysis() -> dict:
    water_edges = read_json(PROCESSED_DIR / "water_network_edges.geojson")
    utility_lines = read_json(WEB_DIR / "utility_lines.geojson")
    flood_zones = read_json(RAW_DIR / "flood_zones.geojson")
    streams = read_json(RAW_DIR / "streams.geojson")
    scenario = read_json(PROCESSED_DIR / "scenario_config.json")
    other_utilities = [
        feature
        for feature in utility_lines["features"]
        if feature["properties"]["utility"] in {"gas", "electric"}
    ]
    stream_segments = [
        (coordinates[index], coordinates[index + 1])
        for stream in streams["features"]
        for coordinates in geometry_line_parts(stream["geometry"])
        for index in range(len(coordinates) - 1)
    ]
    if not stream_segments:
        raise RuntimeError("No stream segments were available near the study area")
    maximum_connections = max(
        feature["properties"]["estimated_service_connections"]
        for feature in water_edges["features"]
    ) or 1
    material_risk = {"cast_iron": 100, "ductile_iron": 55, "pvc": 25}
    road_risk = {
        "Freeway": 100,
        "Major Arterial": 90,
        "Minor Arterial": 75,
        "Major Collector": 60,
        "Secondary Local": 35,
    }
    rows = []
    ranked_features = []
    for index, feature in enumerate(water_edges["features"], start=1):
        properties = feature["properties"]
        midpoint = line_midpoint(feature["geometry"]["coordinates"])
        likelihood = (
            0.35 * score_age(properties["install_year"])
            + 0.25 * material_risk.get(properties["material"], 50)
            + 0.25 * (100 - float(properties["condition_score"]))
            + 0.15 * min(100, properties["break_history_10yr"] / 3 * 100)
        )
        connection_score = (
            properties["estimated_service_connections"] / maximum_connections * 100
        )
        consequence = (
            0.5 * connection_score
            + 0.25 * min(100, properties["critical_service_count"] * 50)
            + 0.25 * road_risk.get(properties["road_class"], 35)
        )
        nearby_utilities = {
            other["properties"]["utility"]
            for other in other_utilities
            if point_line_distance_m(
                midpoint, other["geometry"]["coordinates"]
            )
            <= 18
        }
        flood_exposure = any(
            (
                flood_feature["properties"]["flood_zone"]
                in {"A", "AE", "1 PCT FUTURE CONDITIONS"}
                or str(
                    flood_feature["properties"].get("special_flood_hazard", "")
                ).upper()
                in {"T", "TRUE", "YES"}
            )
            and point_in_geometry(midpoint, flood_feature["geometry"])
            for flood_feature in flood_zones["features"]
        )
        nearest_stream_m = min(
            point_segment_distance_m(midpoint, start, end)
            for start, end in stream_segments
        )
        coordination = min(
            100,
            len(nearby_utilities) * 35
            + (20 if flood_exposure else 0)
            + (15 if nearest_stream_m <= 60 else 0),
        )
        priority_score = (
            0.42 * likelihood + 0.38 * consequence + 0.20 * coordination
        )
        row = {
            "work_order_id": f"WO-{index:04d}",
            "edge_id": properties["edge_id"],
            "asset_id": properties["asset_id"],
            "street_name": properties["street_name"],
            "road_class": properties["road_class"],
            "install_year": properties["install_year"],
            "material": properties["material"],
            "condition": properties["condition"],
            "estimated_service_connections": properties[
                "estimated_service_connections"
            ],
            "critical_service_count": properties["critical_service_count"],
            "cross_utility_count": len(nearby_utilities),
            "flood_exposure": flood_exposure,
            "nearest_stream_m": round(nearest_stream_m, 1),
            "likelihood_score": round(likelihood, 1),
            "consequence_score": round(consequence, 1),
            "coordination_score": round(coordination, 1),
            "priority_score": round(priority_score, 1),
            "scenario_project": properties["edge_id"]
            == scenario["failed_edge_id"],
        }
        rows.append(row)
        copied = json.loads(json.dumps(feature))
        copied["properties"].update(row)
        ranked_features.append(copied)

    rows.sort(key=lambda row: (-row["priority_score"], row["edge_id"]))
    priority_by_edge = {}
    for rank, row in enumerate(rows, start=1):
        row["priority_rank"] = rank
        row["priority_class"] = (
            "emergency"
            if row["priority_score"] >= 75
            else "high"
            if row["priority_score"] >= 60
            else "medium"
            if row["priority_score"] >= 45
            else "routine"
        )
        priority_by_edge[row["edge_id"]] = row
    for feature in ranked_features:
        feature["properties"].update(
            priority_by_edge[feature["properties"]["edge_id"]]
        )

    sensitivity_weights = {
        "balanced": (0.42, 0.38, 0.20),
        "condition_focused": (0.55, 0.30, 0.15),
        "service_focused": (0.30, 0.55, 0.15),
    }
    sensitivity = []
    for name, weights in sensitivity_weights.items():
        scored = [
            (
                weights[0] * row["likelihood_score"]
                + weights[1] * row["consequence_score"]
                + weights[2] * row["coordination_score"],
                row["edge_id"],
            )
            for row in rows
        ]
        top_score, top_edge = max(scored)
        sensitivity.append(
            {
                "weight_scenario": name,
                "top_edge": top_edge,
                "top_score": round(top_score, 1),
            }
        )
    scenario_row = next(
        row for row in rows if row["edge_id"] == scenario["failed_edge_id"]
    )
    checks = [
        {
            "check": "all modeled water edges received a work-order score",
            "passed": len(rows) == len(water_edges["features"]),
            "detail": f"{len(rows)} work orders",
        },
        {
            "check": "all component and priority scores are bounded",
            "passed": all(
                0 <= row[column] <= 100
                for row in rows
                for column in (
                    "likelihood_score",
                    "consequence_score",
                    "coordination_score",
                    "priority_score",
                )
            ),
            "detail": "all scores within 0–100",
        },
        {
            "check": "priority ranks are unique",
            "passed": len({row["priority_rank"] for row in rows}) == len(rows),
            "detail": f"{len(rows)} unique ranks",
        },
        {
            "check": "scenario rehabilitation ranks in the top ten",
            "passed": scenario_row["priority_rank"] <= 10,
            "detail": (
                f"{scenario_row['edge_id']} ranks "
                f"{scenario_row['priority_rank']}"
            ),
        },
    ]
    write_csv(TABLE_DIR / "ranked_work_orders.csv", rows)
    write_csv(TABLE_DIR / "work_order_priority_checks.csv", checks)
    write_csv(TABLE_DIR / "work_order_weight_sensitivity.csv", sensitivity)
    write_json(
        WEB_DIR / "ranked_water_work_orders.geojson",
        feature_collection(ranked_features, "ranked_water_work_orders"),
    )
    if not all(check["passed"] for check in checks):
        raise AssertionError(f"Priority-analysis QA failed: {checks}")
    return {
        "top_ten": rows[:10],
        "scenario": scenario_row,
        "sensitivity": sensitivity,
        "checks": checks,
    }


def run_all() -> dict:
    return {
        "reference": stage_01_download_reference_data(),
        "quality": stage_02_validate_reference_data(),
        "network": stage_03_build_modeled_network(),
        "isolation": stage_04_isolation_analysis(),
        "conflicts": stage_05_conflict_analysis(),
        "priority": stage_06_priority_analysis(),
    }


if __name__ == "__main__":
    result = run_all()
    print(json.dumps({key: "complete" for key in result}, indent=2))
