# As-is and to-be process

The minutes here are estimates. Only the run of the program was measured, on 28 December 2026: about two seconds.

```mermaid
flowchart LR
  subgraph A["As-is: by hand"]
    direction LR
    a1["Export till data, fix dates and codes"] --> a2["Export web orders, delete tests, fix times"] --> a3["Copy rain for 5 cities"] --> a4["Pivot and combine"] --> a5["Check totals"]
  end
  subgraph B["To-be: one command"]
    direction LR
    b1["Drop files in the folders"] --> b2["python run_all.py"] --> b3["Read the validation report"] --> b4["Refresh Power BI, review exceptions"]
  end
```

## As-is (estimate: about 3 hours a month)
1. Log in to the POS back office, export the month, open it in Excel (15 min)
2. Fix dates, decimal commas and store codes by hand; delete duplicate lines if noticed (40 min)
3. Export web orders from the shop admin, delete test and cancelled orders, convert times (35 min)
4. Copy daily rain from a weather website for 5 cities (25 min)
5. Pivot both sources, combine stores and online, compare with last year (40 min)
6. Check totals against the POS report and the shop admin; chase differences (25 min)

Problems: manual steps differ every month; duplicates and test orders slip through; online days are wrong around midnight; no record of what changed.

## To-be (target: under 20 minutes including review)
1. Save the month's POS export in data/pos_exports and the shop API export in data/web_orders (2 min)
2. Run `python run_all.py`: extract, clean, validate, load, KPI views, Power BI export (seconds)
3. Read data/logs/validation_report.md: every check must PASS (3 min)
4. Refresh the Power BI report and review the exception page (10 min)
