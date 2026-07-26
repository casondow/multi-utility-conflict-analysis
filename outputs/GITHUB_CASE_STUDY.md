# Buford Multi-Utility Asset Management and Capital Planning

## Executive summary

This portfolio project combines real public geography from downtown Buford,
Georgia, with a responsible planning-grade utility model.

- A modeled 1962 cast-iron water main on East Main Street ranks first in the
  capital backlog at 65.6.
- Closing two modeled endpoint valves isolates the segment and affects 10
  estimated service connections.
- A pressure-zone shutdown proxy would affect all 1,637 modeled connections.
- The work area intersects one modeled gas segment and one modeled electric segment.
- The site falls in mapped Zone X, outside the Special Flood Hazard Area, and
  the nearest mapped stream is approximately 251 meters away.

The project is designed to demonstrate utility GIS and management reasoning
without presenting actual operational infrastructure locations.

## Business problem

Utility managers rarely make a maintenance decision from one layer alone. A
credible rehabilitation decision requires connected answers to several questions:

1. Which source geography and jurisdiction apply?
2. Is the asset record complete and structurally valid?
3. Which valves isolate the failed segment?
4. What modeled service impact follows?
5. Which other utility owners must coordinate?
6. Does flood or stream context create additional review?
7. How should the project rank against the rest of the backlog?

This project connects those decisions in one repeatable workflow.

## Responsible data strategy

The analysis separates four evidence classes:

| Class | Included data |
|---|---|
| Public reference | Roads, generalized parcels, city boundary, flood zones, streams |
| Derived estimate | Parcel-based service equivalents |
| Planning-grade utility model | Water, gas, electric, valves, transformers |
| Modeled decision output | Isolation, conflicts, work orders, priority |

Public-reference data comes from documented Gwinnett County ArcGIS services.
Parcel owner, mailing-address, tax-value, and street-address fields are not
requested. Utility assets and operating conditions are modeled and visibly
labeled as conceptual.

## Study area and source QA

The analyst-defined study envelope covers approximately two square miles around
downtown Buford. The source workflow downloads and normalizes:

- 350 public road-centerline features
- 1,367 generalized public parcel features
- One Buford jurisdiction feature
- 21 flood-zone features
- 151 stream features

Nineteen automated release-gate checks confirm feature count, geometry type,
coordinate range, identifier uniqueness, and parcel-field privacy.

## Modeled utility inventory

The public street graph supports:

- 339 connected modeled water-main segments
- 105 modeled gas segments
- 105 modeled electric distribution segments
- 257 modeled water-network nodes
- 198 modeled valves and transformers
- 1,637 estimated service equivalents derived from generalized parcel land use

The model includes utility-management attributes such as material, diameter,
installation year, condition, operating status, valve operability, inspection
year, electric placement, and location confidence.

## East Main Street isolation

The selected capital project is modeled as a 1962 cast-iron main with poor
condition and three breaks in the previous ten years.

Closing modeled valves `WV-0085` and `WV-0089` isolates one edge and affects 10
estimated service connections. The broad shutdown proxy affects all 1,637
modeled connections.

The result demonstrates how graph topology can convert a generic outage response
into a traceable valve and service-impact decision. It does not represent a
hydraulic model or operating instruction.

## Excavation and environmental coordination

The modeled rehabilitation footprint intersects:

- Gas segment `GM-0034`
- Electric segment `EL-0034`

Both receive a critical coordination flag and a recommended action for 811
notification, owner coordination, and field verification.

The work center is in mapped Zone X but outside the Special Flood Hazard Area.
The nearest mapped stream is approximately 251 meters away, so the demonstration
does not raise an environmental-review flag under its stated screening rules.

## Capital prioritization

Each of the 339 modeled water edges receives a work order. The score is:

```text
Priority = 42% Likelihood + 38% Consequence + 20% Coordination
```

- Likelihood: age, material, condition, and modeled break history
- Consequence: estimated service equivalents, institutional proxies, and road class
- Coordination: nearby modeled utilities, Special Flood Hazard Area exposure,
  and stream proximity

East Main Street ranks first at 65.6. The notebook also exports alternative
condition-focused and service-focused weight scenarios.

## Employer-facing capabilities demonstrated

- Authoritative GIS source discovery and ArcGIS REST ingestion
- Reproducible Jupyter workflow
- Data privacy and source/model separation
- GIS data QA/QC and release gates
- Utility asset schemas and network topology
- Valve-isolation and service-impact modeling
- Cross-utility and environmental screening
- Explainable capital-priority scoring
- Interactive D3 web mapping and responsive dashboard design

## Limitations

- No actual utility, customer, meter, pressure, outage, inspection, or billing
  records are included.
- Modeled lines are not valid for locating or excavation.
- Parcel-based service equivalents are analytical proxies.
- Connectivity does not represent hydraulic behavior.
- Environmental checks are screening indicators, not permitting determinations.
- Priority scores require utility-policy calibration before operational use.
