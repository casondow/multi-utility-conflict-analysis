# Data Dictionary

All records in this project are synthetic.

## Utility lines

| Field | Meaning |
|---|---|
| `asset_id` | Stable unique asset identifier |
| `utility` | Water, gas, or electric system |
| `street_name` | Fictional corridor name |
| `status` | Current operational status |
| `install_year` | Synthetic installation year |
| `condition` | Good, fair, or poor |
| `diameter_in` | Nominal line diameter where applicable |
| `material` | Synthetic pipe material where applicable |
| `pressure_zone` | Water pressure-zone identifier |
| `pressure_class` | Gas distribution pressure class |
| `placement` | Aboveground or underground electric placement |
| `voltage_class` | Generalized electric voltage category |

## Utility devices

| Field | Meaning |
|---|---|
| `asset_id` | Stable unique asset identifier |
| `asset_type` | Water valve or transformer |
| `status` | Current operational status |
| `operable` | Whether a valve can be operated |
| `last_inspection_year` | Synthetic inspection year |
| `capacity_kva` | Synthetic transformer capacity |

## Proposed excavation

| Field | Meaning |
|---|---|
| `asset_id` | Stable work-area identifier |
| `work_type` | Planned utility activity |
| `status` | Proposed, scheduled, active, or complete |
| `priority` | Operational work priority |

## Water-network nodes

| Field | Meaning |
|---|---|
| `node_id` | Stable graph-node identifier |
| `node_role` | Source, valve, or endpoint |
| `valve_id` | Associated valve asset when present |
| `degree` | Number of incident graph edges |

## Water-network edges

| Field | Meaning |
|---|---|
| `edge_id` | Stable analysis-edge identifier |
| `parent_asset_id` | Original water-main asset |
| `segment_number` | Edge order within the parent main |
| `from_node` | Starting graph-node identifier |
| `to_node` | Ending graph-node identifier |
| `status` | Operational edge status |
| `diameter_in` | Parent-main diameter |
| `material` | Parent-main material |
| `install_year` | Parent-main installation year |

## Excavation screening results

| Field | Meaning |
|---|---|
| `distance_m` | Minimum mapped distance from the work area in local meters |
| `direct_intersection` | Whether the asset intersects the planning footprint |
| `screening_result` | Direct conflict, nearby asset, or outside screening distance |
| `planning_priority` | Portfolio-demo coordination priority |
| `planning_action` | Generalized next step for planning review |

The screening distance is an analytical portfolio parameter and must not be treated
as a legal or engineering clearance requirement.

## Ranked work orders

| Field | Meaning |
|---|---|
| `work_order_id` | Stable synthetic work-order identifier |
| `likelihood_score` | Age, material, and modeled break-history score |
| `consequence_score` | Customer, critical-facility, and diameter score |
| `coordination_score` | Cross-utility conflict burden |
| `priority_score` | Weighted composite from 0 to 100 |
| `priority_class` | Emergency, high, medium, or routine |
| `priority_rank` | Ordered position in the synthetic backlog |

The score is a portfolio decision aid, not a probability-of-failure estimate or
engineering operating standard.
