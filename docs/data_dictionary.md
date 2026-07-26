# Data Dictionary

## Data classifications

| Value | Meaning |
|---|---|
| `public_reference` | Normalized public government GIS feature |
| `public_reference_no_owner_or_address` | Public parcel geometry with owner, mailing, address, tax, and valuation fields excluded |
| `modeled_service_estimate_from_public_parcel` | Estimated service equivalent derived from generalized parcel land use |
| `planning_grade_modeled_asset` | Conceptual utility feature aligned to public street geography |
| `modeled_network_topology` | Analytical graph node or edge |
| `analyst_defined_modeled_scenario` | Modeled work area, failure, valve action, conflict, or work order |

No modeled utility feature is valid for locating, excavation, engineering design,
operations, or emergency response.

## Public-reference roads

| Field | Meaning |
|---|---|
| `road_id` | Normalized road-segment identifier |
| `street_name` | Public street name |
| `road_class` | Road functional classification |
| `owned_by` | Public source ownership attribute |
| `maintained_by` | Public source maintenance attribute |
| `speed_limit_mph` | Published speed limit when populated |
| `status` | Public road-record status |
| `data_class` | `public_reference` |

## Generalized public-reference parcels

| Field | Meaning |
|---|---|
| `parcel_id` | Project-generated sequential identifier |
| `land_use_group` | Residential, commercial, industrial, institutional, vacant, or other |
| `land_use_description` | Generalized public property-class description |
| `zoning` | Public zoning code when populated |
| `calculated_acres` | Public calculated acreage |
| `inside_buford_city` | Whether the derived centroid falls inside the public Buford boundary |
| `data_class` | `public_reference_no_owner_or_address` |

Source parcel IDs, owner names, mailing addresses, street addresses, tax values,
and property values are not retained.

## Public-reference flood zones and streams

| Field | Meaning |
|---|---|
| `flood_zone` | Published flood-zone label |
| `floodway` | Published floodway attribute |
| `special_flood_hazard` | Published Special Flood Hazard Area indicator |
| `stream_name` | Published stream name or `Unnamed stream` |
| `stream_order` | Published stream-order attribute |
| `basin` | Published basin name |
| `strahler_order` | Published Strahler order |

Mapped Zone X is not treated as a Special Flood Hazard Area unless the source
attribute explicitly indicates otherwise.

## Modeled utility lines

| Field | Meaning |
|---|---|
| `asset_id` | Stable modeled utility-asset identifier |
| `utility` | Water, gas, or electric |
| `street_name` | Public street corridor used for model alignment |
| `road_class` | Public road class used in consequence scoring |
| `owner` | `City of Buford (modeled)` |
| `status` | Modeled operating status |
| `install_year` | Modeled installation year |
| `condition_score` | Modeled condition score from 0 to 100 |
| `condition` | Good, fair, or poor |
| `length_m` | Geodesic length of the modeled line |
| `location_confidence` | Explicit conceptual-location warning |
| `diameter_in` | Modeled water or gas diameter |
| `material` | Modeled pipe material |
| `pressure_zone` | Modeled water pressure zone |
| `break_history_10yr` | Modeled water-main break count |
| `pressure_class` | Modeled gas pressure class |
| `modeled_depth_ft` | Modeled gas depth |
| `placement` | Modeled electric placement |
| `voltage_class` | Modeled electric voltage category |
| `modeled_voltage_kv` | Modeled nominal voltage |

## Modeled utility devices

| Field | Meaning |
|---|---|
| `asset_id` | Stable modeled device identifier |
| `asset_type` | Water valve, gas valve, or transformer |
| `utility` | Water, gas, or electric |
| `node_id` | Associated modeled water-graph node when applicable |
| `status` | Modeled operating status |
| `operable` | Modeled valve operability |
| `last_inspection_year` | Modeled inspection year |
| `capacity_kva` | Modeled transformer capacity |

## Modeled service estimates

| Field | Meaning |
|---|---|
| `service_id` | Project-generated service-location identifier |
| `land_use_group` | Generalized parcel land-use category |
| `estimated_connections` | Modeled service equivalents |
| `critical_service` | Institutional land-use proxy |
| `assigned_edge_id` | Nearest modeled water edge within the assignment distance |
| `distance_to_modeled_main_m` | Calculated distance to the assigned model line |
| `inside_buford_city` | Derived jurisdiction flag |

These are not customer, billing, meter, occupancy, or population records.

## Water-network topology

| Field | Meaning |
|---|---|
| `node_id` | Stable modeled graph-node identifier |
| `node_role` | Source, valve, or junction |
| `valve_id` | Associated modeled valve |
| `degree` | Number of incident modeled edges |
| `edge_id` | Stable modeled graph-edge identifier |
| `from_node` | Starting graph node |
| `to_node` | Ending graph node |
| `estimated_service_connections` | Modeled service equivalents assigned to the edge |
| `critical_service_count` | Institutional service proxies assigned to the edge |

The graph represents connectivity, not hydraulic pressure, flow, demand, water
quality, or transient behavior.

## Excavation screening

| Field | Meaning |
|---|---|
| `distance_m` | Calculated distance from the work-area center |
| `direct_intersection` | Whether modeled utility geometry intersects the work envelope |
| `screening_result` | Direct conflict, nearby coordination, or outside screening distance |
| `planning_priority` | Critical, review, or routine |
| `planning_action` | Generalized pre-design coordination action |

Results do not replace 811 notification, utility-owner records, field locating,
survey, subsurface utility engineering, permitting, or engineering review.

## Ranked work orders

| Field | Meaning |
|---|---|
| `work_order_id` | Stable modeled work-order identifier |
| `likelihood_score` | Age, material, condition, and break-history proxy |
| `consequence_score` | Service, critical-use, and road-class proxy |
| `coordination_score` | Modeled cross-utility and public environmental complexity |
| `priority_score` | `42% likelihood + 38% consequence + 20% coordination` |
| `priority_class` | Emergency, high, medium, or routine |
| `priority_rank` | Ordered position in the modeled backlog |
| `flood_exposure` | Whether the edge midpoint falls in a Special Flood Hazard Area |
| `nearest_stream_m` | Distance to the nearest mapped stream |

The score is a comparative planning aid, not a probability-of-failure estimate.
