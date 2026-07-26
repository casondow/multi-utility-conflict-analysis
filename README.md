# Buford Multi-Utility Asset Management and Capital Planning

An end-to-end GIS portfolio project using real public geography from Buford,
Georgia, with a clearly labeled planning-grade utility model. The workflow
demonstrates source ingestion, data QA, network topology, valve isolation,
excavation coordination, environmental screening, and explainable capital
prioritization.

> **Responsible-use notice:** Roads, generalized parcels, city limits, flood
> zones, and streams are authoritative public-reference layers. All utility
> lines, devices, service connections, conditions, failures, conflicts, and work
> orders are modeled for portfolio demonstration. They are not valid for field
> locating, excavation, engineering design, or emergency response.

![Buford modeled utility operations map](outputs/figures/dashboard_preview.png)

**[Open the live Buford utility-planning dashboard](https://casondow.github.io/multi-utility-conflict-analysis/)**

## Project results

- 1,890 public-reference features across roads, generalized parcels, the Buford
  boundary, flood zones, and streams
- 549 modeled utility segments: 339 water, 105 gas, and 105 electric
- A connected 257-node modeled water graph with 1,637 estimated service connections
- Two-valve East Main Street isolation affecting 10 estimated connections,
  compared with 1,637 under the pressure-zone shutdown proxy
- Two direct modeled excavation conflicts: one gas and one electric
- Work area in mapped Zone X, outside the Special Flood Hazard Area, with the
  nearest mapped stream approximately 251 meters away
- East Main Street ranked first in the modeled backlog at 65.6 (`high`)
- Passing source-data, topology, isolation, conflict, environmental, and scoring checks

## Why the data design matters

| Data class | Examples | Portfolio use |
|---|---|---|
| Public reference | Roads, generalized parcel land use, city boundary, flood zones, streams | Establish authentic geography and environmental context |
| Derived estimate | Parcel-based service equivalents | Compare modeled service impacts without customer data |
| Planning-grade model | Water, gas, electric, valves, transformers | Demonstrate utility GIS schemas and topology |
| Modeled operating scenario | Main break, work area, valve actions, work orders | Demonstrate decision-support analysis |

Parcel owner, mailing-address, tax-value, and street-address fields are not
requested or retained.

## Interactive dashboard

- Five management views: reference context, inventory, isolation, excavation
  coordination, and capital planning
- Public-reference overlays for parcels, streams, and flood zones
- Water, gas, and electric filters
- Pan, zoom, reset, hover, keyboard focus, and feature inspection
- Explainable priority chart and top-work-order register
- Visible data-class and responsible-use language

## Reproduce the workflow

Create the environment:

```powershell
conda env create -f environment.yml
conda activate multi-utility-gis
```

Run these notebooks in order:

1. `notebooks/01_download_buford_reference_data.ipynb`
2. `notebooks/02_validate_buford_gis_data.ipynb`
3. `notebooks/03_build_planning_grade_utility_network.ipynb`
4. `notebooks/04_model_water_main_isolation.ipynb`
5. `notebooks/05_analyze_excavation_and_environmental_conflicts.ipynb`
6. `notebooks/06_prioritize_capital_improvements.ipynb`

The complete pipeline can also be run with:

```powershell
python src/buford_pipeline.py
python src/site/build_site.py
```

## Authoritative reference sources

- [Gwinnett County GIS](https://www.gwinnettcounty.com/government/departments/information-technology-services/geographic-systems)
- [Gwinnett County street centerlines](https://gis3.gwinnettcounty.com/mapvis/rest/services/GISDataBrowser/GC_Roads/MapServer/2)
- [Gwinnett County parcels](https://gis3.gwinnettcounty.com/mapvis/rest/services/GISDataBrowser/GC_Parcel/MapServer/6)
- [Gwinnett County background-data service](https://dwrarcgis.gwinnettcounty.com/server/rest/services/Gwinnett_Services/BackgroundData/MapServer)
- [City of Buford utilities](https://www.cityofbuford.com/utilities)
- [City of Buford water and sewer specifications](https://www.cityofbuford.com/sites/default/files/uploads/forms/water.andsewer.standard-specifications.8.18.2016.pdf)

Exact source URLs, requested fields, query filters, feature counts, and the
download date are saved in `data/raw/buford/source_manifest.json`.

## Portfolio deliverables

- [Interactive operations dashboard](outputs/utility_operations_dashboard.html)
- [Employer-facing case study](outputs/GITHUB_CASE_STUDY.md)
- [Data dictionary](docs/data_dictionary.md)
- QA and decision tables in `outputs/tables/`
- Map-ready GeoJSON in `outputs/web_layers/`

## Tools demonstrated

- Python and pandas
- Jupyter notebooks
- ArcGIS REST and GeoJSON
- GIS data privacy and QA/QC
- Network topology and valve-isolation logic
- Spatial conflict and environmental screening
- Explainable capital-priority scoring
- D3 interactive web mapping
