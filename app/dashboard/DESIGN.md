# Dashboard Design Contract

## Audience

GIS hiring managers, utility asset managers, and engineering consultants reviewing
an applicant portfolio.

## Primary decision

Understand the simulated incident, verify why the repair is prioritized, and see
which operational and coordination actions drive that priority.

## Visual hierarchy

1. Incident and network KPIs.
2. Ranked work-order comparison.
3. Score-component and cross-utility diagnostics.
4. Exact work-order and conflict lookup tables.
5. Methodology and safety caveats.

## Chart map

| Section | Question | Form | Fields | Palette |
|---|---|---|---|---|
| Work-order ranking | Which repairs rank highest? | Horizontal bar | edge, score | Blue single-root |
| Score components | Why is WE-0018 first? | Horizontal bar | component, score | Orange single-root |
| Utility conflicts | Which systems require coordination? | Bar | utility, count | Gold single-root |

## Accessibility

Charts use direct axis labels and exact-value tables so meaning does not depend on
color. Layout must stack cleanly at narrow widths. All infrastructure is labeled
as synthetic.
