<h1><picture><source media="(max-width: 640px)" srcset="../images/banner_ciclovia_mobile.svg"><img src="../images/banner_ciclovia.svg" width="100%" alt="Ciclovia: Sales by shop, 2024 and 2025. Python/SQL pipeline on 24 till files and over 41,000 sales records: 12 checks, 18 tests, 10 metrics in Power BI. Monthly report by hand: 3 hours. With this project: 15 minutes. 1 command runs in 2 seconds. The other times are estimates."></picture></h1>

<a href="reports/Ciclovia_One_Pager.pdf"><img src="../images/button_one_pager.svg" height="36" alt="View one-pager (PDF)"></a>
<a href="reports/Ciclovia_One_Pager_IT.pdf"><img src="../images/button_one_pager_it.svg" height="36" alt="View one-pager in Italian (PDF)"></a>
<a href="reports/Ciclovia_Brochure.pdf"><img src="../images/button_brochure.svg" height="36" alt="View brochure (PDF)"></a>
<a href="reports/Ciclovia_Deck.pdf"><img src="../images/button_presentation.svg" height="36" alt="View presentation (PDF)"></a>
<a href="https://htmlpreview.github.io/?https://github.com/soumyakantabera/myprojects/blob/main/project-ciclovia-etl-kpi/reports/Ciclovia_Dashboard.html"><img src="../images/button_dashboard.svg" height="36" alt="View dashboard (HTML)"></a>
<a href="../README.md"><img src="../images/button_all_projects.svg" height="36" alt="All projects"></a>

Ciclovia is a made-up bike retailer with six shops in Lombardy and a web shop. The tills, the web shop and the weather data come in different formats and do not agree with each other. I use Python and SQL to turn them into one set of figures by shop, channel and product. One command does all the work, and stops if a check fails.

The one-pager is the short version. The brochure (5 pages) and the presentation (21 slides) give the details. The dashboard is one HTML file: the button shows it in the browser through htmlpreview.github.io, or you can download the [file](reports/Ciclovia_Dashboard.html) and open it offline.

## The monthly work, step by step

| Step by hand | Minutes a month | In the project |
|---|---|---|
| Export the till data and open it in Excel | 15 | Save the exports in the folder (2 minutes) |
| Correct dates, decimal commas and shop codes, delete duplicates | 40 | `python run_all.py` (seconds) |
| Export the web orders, delete test and cancelled orders, convert the times | 35 | The same command |
| Copy the daily rain for five cities | 25 | The same command |
| Combine shops and web shop, compare with the year before | 40 | The same command |
| Compare the totals with the two systems | 25 | Read the result of the 12 checks (3 minutes), then refresh Power BI and review the list of exceptions (10 minutes) |
| **Total** | **180** | **About 15** |

These minutes are estimates, explained in the [process document](reports/docs/as_is_to_be.md). Only the run was measured: two years of data take about two seconds.

The limits for a rainy day, a comparable month or an unusual result are all in `src/config.py`, and Python and SQL read the same values. A row that cannot be read goes to a separate list, with the reason. If one check fails, the old tables for Power BI stay as they are.

## Rain, weak days and missing data

**Effect of rain.** With a simple average, shop sales were 8% lower on rainy days in 2024 and 14% lower in 2025. The comparison is misleading, because the rainy days fell in different months. When I compare rainy and dry days of the same shop, month and weekday, the effect is 13% and 14%. The rain effect is part of the made-up data, so this shows only that the method works.

**Weak days.** In two years, 26 shop days sold less than half of their normal level. A public holiday explains 17 of them and rain explains 8. One has no explanation in the data: Monza, Saturday 7 June 2025, at 35% of a normal Saturday. The sales data does not show the reason, so I would ask the shop.

**Missing data.** I removed a whole month of sales as a test, and the first checks still passed. So I added a check that stops the run if a month is missing, or if too many rows cannot be read.

**Average basket.** The till files count a receipt once for each product category in it, so the real number of receipts is not known. So the report shows sales per category purchase, and I do not call it an average basket.

## Main findings

Net sales went from EUR 12.33m to EUR 12.97m, up 5.2%. The six shops together grew by 4.4%, or 5.0% like-for-like, and five of them grew. Como declined by 4.1%, and it was below the year before in 10 months out of 12.

The web shop grew by 10.6%, but it earns less than the shops. Its gross margin is 29%, against 37% in the shops, and customers return about 10% of what they buy. E-bike sales rose by 10.9%, and traditional bikes fell by 3.2%. E-bikes have the lowest margin in percent, 26%, but they brought EUR 143k of the EUR 217k of additional gross profit.

## Method

```mermaid
flowchart LR
    A[Till files, web orders] --> B[Python: read and clean]
    W[Daily weather] --> B
    B --> C[(SQLite)]
    C --> D[Twelve checks]
    D --> E[SQL: metrics]
    E --> F[Dashboard and tables]
```

**Data cleaning.** The till files had Italian dates and decimals, 144 duplicated rows, shop codes written in different ways and one amount that I could not read. The web shop file had 60 duplicated orders, 40 test orders and 1,066 orders on the wrong day, because the times were in UTC. Refunds are counted on the day they are made, and the returned goods go back to stock.

## How to run the project

```
pip install -r requirements.txt
python run_all.py
python src/test_functional.py
```

It takes a few seconds. Every run does 12 checks, and there are 18 separate tests. If a check fails, the run stops and the tables for Power BI are not changed.

The scripts use the saved weather, so you get the figures above. To download the weather again from Open-Meteo, first type `set CICLOVIA_LIVE=1` on Windows, or `export CICLOVIA_LIVE=1` on Mac and Linux. The rain figures then change a little.

## Screenshots

![Dashboard](reports/pictures/dashboard.png)

![SQL query](reports/pictures/sql_query.png)

## Contents

- `reports`: the one-pager, the brochure and the presentation, each in PDF and in an editable version, the dashboard, pictures, and in `docs` the requirements, metric definitions and field mapping
- `src`: the Python steps, the SQL and the tests. The business rules are in `config.py`
- `data`: till files, web orders, saved weather, and in `export` the tables for Power BI
- `powerbi`: the report (`Ciclovia.pbip`) and its formulas

## Power BI report

![Products page](reports/pictures/power_bi_3_products.png)

![Formula for like-for-like growth](reports/pictures/power_bi_formula.png)

The report has four pages: summary, shops, products, rain and points to check. You choose the year with the filter at the top of each page.

To open it, you need Power BI Desktop on Windows:

1. Open `powerbi/Ciclovia.pbip`.
2. Go to Transform data, Edit parameters, and type the full path of the `data/export` folder. It must end with a backslash.
3. Click Apply changes, or Refresh.

## Limitations

The Power BI report was tested in Power BI Desktop on 27 December 2026, and its figures match the dashboard. Two measures (Category Purchases and Sales per Category Purchase) were changed later and tested on 28 December.

In the saved weather data, Bergamo and Como use the weather of Milan. On 27 December 2026 the scripts were also run on Windows with live weather, and all 12 checks and 18 tests passed. I generated the sales of all six shops with the rain of Milan. With the weather of their own city, the measured rain effect in 2025 is therefore a little smaller, 13.1% instead of 13.7%, and one more weak day has no explanation (Como, 2 January 2025). The documents use the saved weather. The hours saved in `reports/docs` are estimates, not measured.

The company and its sales are made up. I put the decline in Como and the weak Saturday in Monza in the data on purpose, to test whether the analysis finds them. The weather is real and comes from Open-Meteo.

## References

1. Zippenfenig, P. (2023). Open-Meteo.com Weather API [Computer software]. Zenodo. [doi.org/10.5281/zenodo.7970649](https://doi.org/10.5281/zenodo.7970649)
2. Open-Meteo. [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api): daily precipitation for Milan, Monza and Brescia. Licence CC BY 4.0.

© 2026 Soumyakanta Bera, [github.com/soumyakantabera](https://github.com/soumyakantabera), [MIT License](https://github.com/soumyakantabera/myprojects/blob/main/LICENSE).
