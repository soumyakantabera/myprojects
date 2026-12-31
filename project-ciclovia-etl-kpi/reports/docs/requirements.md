# Business and functional requirements - Ciclovia ETL and KPI dashboard

**Fictional company, synthetic data.** Ciclovia Sport S.r.l. sells bikes, e-bikes, components, apparel, accessories and workshop services in 6 stores in Lombardy and online.

## 1. Business problem
Every month the commercial controller downloads the POS export, the web-shop orders and the weather, cleans them in Excel and builds the sales pack. It takes an estimated 3 hours, totals do not always agree between the two sales systems, and nobody can say whether a bad week was the weather or the store.

## 2. Stakeholders
| Stakeholder | Need |
|---|---|
| Commercial director | One view of stores and online, monthly and like-for-like |
| Store managers | Their store vs last year; which days went wrong |
| E-commerce manager | Online growth, sales per category purchase, returns |
| Finance controller | Numbers that reconcile to both source systems |

## 3. Scope
In: POS daily sales by store and category (2024-2025), web-shop orders from the shop API export, daily weather per store city from the Open-Meteo API, store master, Italian public holidays. Out: stock, staff hours, marketing spend.

## 4. Functional requirements
| ID | Requirement | Where | Test |
|---|---|---|---|
| FR01 | Read every monthly POS export in the folder without manual steps | src/extract.py | FT01 |
| FR02 | Parse Italian dates and numbers; map store-code variants to the master | src/transform.py | FT02, FT04 |
| FR03 | Remove duplicated POS rows and quarantine unreadable rows with a reason | src/transform.py | FT01, FT03 |
| FR04 | Keep only the latest event per web order; exclude test, cancelled and pending orders | src/transform.py | FT05-FT07 |
| FR05 | Convert web timestamps from UTC to the Rome business date | src/transform.py | FT08 |
| FR06 | Book refunds on the refund date and put returned goods back to stock | src/transform.py | FT09 |
| FR07 | Enrich every store-day with that city's weather (live API, cache fallback) | src/extract.py | FT14 |
| FR08 | Calculate the 10 metrics monthly and yearly by channel | src/kpi_views.sql | FT11 |
| FR09 | Show like-for-like growth only for comparable store-months | v_lfl_store_month | FT10 |
| FR10 | List exceptions: weak like-for-like, abnormal days with likely cause, margin drops, data quality | v_exceptions | FT12 |
| FR11 | Reconcile source totals to the warehouse every run and stop if a check fails | src/validate.py | FT13 |

## 5. Non-functional requirements
- One command (`python run_all.py`), target under 20 minutes including review (not timed yet); the pipeline itself runs in seconds.
- Business rules live in src/config.py, not in the code.
- Every run writes data/logs/run_log.csv (seconds per step) and data/logs/validation_report.md.
