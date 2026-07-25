# Multi-Utility Incident Response and Capital Planning

## Executive Summary

- **A simulated water-main break was isolated with two valve closures.** The
  least-disruptive option affects two pipe segments and 31 synthetic customer
  connections, compared with 434 customers under the simplest one-valve option.
- **The repair requires cross-utility coordination.** Two gas mains and two
  underground electric lines intersect the synthetic excavation footprint.
- **The repair ranks first in the modeled backlog.** Work order `WO-0018` scores
  76.4 out of 100 and remains first under balanced, condition-focused, and
  service-focused weighting.

All infrastructure, customers, facilities, and operating conditions are synthetic.
The project demonstrates GIS analysis and decision-support methods; it does not
provide engineering instructions or excavation authorization.

## Business Problem

Utility managers need to connect several questions that are often handled in
different systems:

1. Where is the failed asset?
2. Which valves can isolate it?
3. Who loses service?
4. Which other utilities conflict with the repair?
5. How should the work rank against the existing backlog?

This project combines those questions into one reproducible GIS workflow.

## Solution

The analysis builds a fictional water-distribution graph and adds generalized gas
and electric infrastructure for coordination screening. Six notebooks move from
data creation through operational decision support:

| Stage | Output |
|---|---|
| Synthetic inventory | Water, gas, electric, device, and excavation GeoJSON |
| Data quality | Schema, identifier, geometry, domain, and length checks |
| Water connectivity | 21 graph nodes, 24 edges, nine valves, and four loops |
| Isolation analysis | Recommended valve closures and service-impact estimate |
| Conflict screening | Gas and electric coordination list |
| Work prioritization | Ranked 24-item synthetic backlog |

## The Network Is Connected and Traceable

The original six water mains are split at intersections and endpoints. The
resulting graph contains 21 nodes and 24 edges, with every node reachable from the
synthetic supply source. Nine valve assets match graph nodes, and four independent
loops create alternate supply paths.

![Synthetic multi-utility network](figures/synthetic_multi_utility_network.svg)

**Why it matters:** A looped system cannot be analyzed by selecting the nearest
valve alone. Alternate paths must be tested before a failed segment is considered
isolated.

## Two Closures Minimize Service Disruption

For the simulated failure on edge `WE-0018`, closing valves `WV-0002` and
`WV-0005` disconnects both failed-edge endpoints from the supply. That choice
affects two pipe segments, 31 customer connections, and one synthetic community
clinic.

A one-valve alternative exists, but it interrupts 434 customer connections.
Therefore, the optimization prioritizes service impact first and valve count
second.

![Water-main isolation scenario](figures/water_isolation_scenario.svg)

**Operational implication:** The geographically or procedurally simplest closure
is not necessarily the least disruptive closure.

## Four Assets Require Excavation Coordination

The proposed repair footprint is screened against six gas and six electric lines.
Four assets intersect the footprint:

- Gas mains `GM-0002` and `GM-0005`
- Electric lines `EL-0002` and `EL-0005`

![Excavation conflict screening](figures/excavation_conflict_screening.svg)

All four assets receive a critical planning priority in the demonstration. The
15-meter distance used by the notebook is an analytical screening parameter, not
a legal or engineering clearance.

## The Scenario Repair Ranks First

Each water edge receives a synthetic work order. Priority is calculated as:

```text
Priority = 45% Likelihood + 35% Consequence + 20% Coordination
```

Likelihood combines age, material, and modeled break history. Consequence combines
customer connections, critical facilities, and diameter. Coordination reflects
cross-utility conflicts.

`WE-0018` scores 76.4 and ranks first. It also remains first when the model shifts
toward asset condition or service consequence.

![Ranked work-order backlog](figures/ranked_work_order_backlog.svg)

## Recommended Next Steps

1. Publish the dashboard with GitHub Pages.
2. Add a true interactive map using ArcGIS Maps SDK for JavaScript or Leaflet.
3. Add work-order status, assigned crew, inspection dates, and repair-cost fields.
4. Replace the simple local projection with an appropriate projected coordinate
   reference system when moving beyond synthetic demonstration data.
5. Calibrate scoring factors with documented utility policy before using the model
   in any operational setting.

## Further Questions

- How would hydraulic pressure and directional devices change the isolation result?
- Which valves are inoperable or overdue for inspection?
- How sensitive are customer impacts to service-connection placement?
- How should repair cost and road-restoration complexity affect priority?

## Caveats and Assumptions

- All infrastructure and customer data are synthetic.
- The water graph represents connectivity, not hydraulic behavior.
- Customer counts and break histories are deterministic demonstration values.
- Mapped conflicts do not replace field locating, engineering review, owner
  coordination, permitting, or applicable safety procedures.
- Priority scores are decision-support indicators, not failure probabilities.
