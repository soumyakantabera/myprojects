# Sales report for a bike shop: Ciclovia, 2024-2025

This is a practice project to refresh my data and reporting skills. Ciclovia is a made-up bike retailer with 6 stores in Lombardy and a web shop. The sales are not real. The weather is: it comes from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).

One Python command reads three messy sources, cleans them, loads them into a small database and works out 10 business metrics.

**Short on time?** Read the [one-pager](one_pager/Ciclovia_One_Pager.pdf).

**Want to click around?** Download the [dashboard](dashboard/Ciclovia_Dashboard.html) (use the download button on that page) and open it in any browser. It works without internet.

## What the numbers say
| | 2024 | 2025 |
|---|---|---|
| Net sales | EUR 12.33m | EUR 12.97m (+5.2%) |
| Online share | 13.5% | 14.2% |
| Gross margin | 36.1% | 35.9% |
| Average basket | EUR 122.0 | EUR 124.1 |

- Stores grew 5.0% like-for-like. Como is the only one that fell, by 4.1%.
- Online sales grew 10.6%. E-bikes grew 10.9%, while traditional bikes fell 3.2%.
- Monza sold only 35% of its normal amount on Saturday 7 June 2025. It was dry and not a holiday, so the report says to ask the store.
- Rainy days sold 16-17% less than dry days of the same store, month and weekday. I put this effect into the made-up data, so it only shows that the method works.

## What was wrong with the data
| Source | Problems |
|---|---|
| Store tills, 24 CSV files | Italian dates and decimals, 144 duplicated rows, store codes written in different ways, one unreadable amount |
| Web shop, JSON | 60 orders sent twice, 40 test orders, cancelled and unpaid orders, refunds, 1,066 orders on the wrong day because the times were in UTC |
| Weather, live API | It can be down or refuse requests, so the pipeline falls back to saved weather |

## Run it
```
pip install -r requirements.txt
python run_all.py
python tests/test_functional.py
```
Set `CICLOVIA_OFFLINE=1` first to use the saved weather. The results above come from that run, where Bergamo and Como use Milan's weather.

The run takes a few seconds. It creates the database in `data/warehouse`, the files for Power BI in `exports/powerbi`, and a validation report in `logs`. If one of the 12 checks fails, for example because a month is missing, the run ends with an error.

## What is in the folder
| Folder | What it holds |
|---|---|
| `src` | The Python steps: extract, transform, load and validate. The business rules are in `config.py` |
| `sql` | The tables, the metrics and a few queries of my own |
| `tests` | 18 tests |
| `docs` | Requirements, process, source-to-target mapping, metric definitions and test results |
| `dashboard` | A dashboard in one HTML file, with filters by year and shop |
| `powerbi` | Formulas for a Power BI version, not tested in Power BI yet |
| `data` | The source files, stores, holidays and saved weather |

## Still to do
- Build the Power BI version and test its formulas.
- Run it with live weather for all five cities.
- Time one month by hand and one with the pipeline. The times in `docs` are estimates.
