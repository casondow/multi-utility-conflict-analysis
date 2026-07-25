# Multi-Utility Asset Risk and Excavation Conflict Analysis

An end-to-end GIS portfolio project that models a fictional water network alongside
generalized gas and underground electric infrastructure. It demonstrates asset
inventory, network topology, valve isolation, excavation-conflict screening, and
risk-based maintenance planning.

> **Important:** All assets, locations, attributes, and operational conditions in
> this repository are synthetic and were created solely for portfolio demonstration.

![Multi-utility operations dashboard](outputs/figures/dashboard_preview.png)

**[Open the live operations dashboard](https://casondow.github.io/multi-utility-conflict-analysis/)**

## Interactive features

- Switch among system overview, valve isolation, excavation-conflict, and capital-planning scenarios
- Filter the overview by water, gas, or electric utility
- Pan, zoom, and reset the network map
- Select lines, valves, transformers, and work areas to inspect their attributes
- Review ranked work orders in a coordinated chart and table

## Project results

- 21 water-network nodes, 24 analysis edges, and nine matched valves
- Two-valve isolation affecting 31 synthetic customers versus 434 under a
  one-valve alternative
- Four direct excavation conflicts: two gas and two electric
- 24 scored work orders, with the scenario repair ranked first at 76.4
- Passing data-quality, topology, isolation, conflict, and scoring checks

## Portfolio deliverables

- [Interactive operations dashboard](outputs/utility_operations_dashboard.html)
- [Employer-facing case study](outputs/GITHUB_CASE_STUDY.md)
- [Data dictionary](docs/data_dictionary.md)

## Reproduce the analysis

Open `notebooks/01_build_synthetic_utility_network.ipynb` and run all cells from
top to bottom. The notebook requires Python 3.12, pandas, and Jupyter.

Then run `notebooks/02_validate_network_data.ipynb`. It stops automatically if a
required field, asset ID, geometry, coordinate, or controlled-value check fails.

Run `notebooks/03_build_water_network_connectivity.ipynb` to split the original
water mains at junctions, attach valves, create graph edges, and verify topology.

Run `notebooks/04_run_water_isolation_analysis.ipynb` to simulate a break, compare
feasible closure sets, and export affected assets and recommended valve actions.

Run `notebooks/05_analyze_excavation_conflicts.ipynb` to screen the proposed work
area against gas and electric lines and create a pre-excavation coordination list.

Run `notebooks/06_calculate_work_order_priority.ipynb` to combine likelihood,
service consequence, and coordination complexity into a ranked work-order backlog.

Rebuild the interactive dashboard with:

```powershell
python src/site/build_site.py
```

Generated data is written to:

- `data/interim/`
- `outputs/web_layers/`
- `outputs/figures/`
- `outputs/tables/`

## Analysis workflow

1. Build and validate the synthetic utility inventory.
2. Create the water-network graph and verify connectivity.
3. Compare valve-isolation scenarios and service impacts.
4. Identify gas and electric excavation conflicts.
5. Rank work orders using likelihood, consequence, and coordination scores.
6. Package the results in a portable operations dashboard.

## Tools demonstrated

- Python and pandas
- Jupyter notebooks
- GeoJSON and graph modeling
- GIS data QA/QC
- Network tracing logic
- Spatial conflict screening
- Asset-risk prioritization
- Portable HTML dashboard design
