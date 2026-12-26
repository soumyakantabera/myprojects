# Ciclovia: sales by shop, 2024 and 2025

Ciclovia is a made-up bike retailer with six shops in Lombardy and a web shop. The tills, the web shop and the weather data come in different formats and don't agree with each other. Python and SQL turn them into one set of figures by shop, channel and product.

Start with the [one-pager](one_pager/Ciclovia_One_Pager.pdf), or the [brochure](brochure/Ciclovia_Brochure.pdf) if you have five minutes. The [presentation](deck/Ciclovia_Deck.pdf) has 17 slides. For the [dashboard](dashboard/Ciclovia_Dashboard.html), download the file and open it in a browser. It works offline.

## Main findings

Net sales increased from EUR 12.33m to EUR 12.97m, a growth of 5.2%. Five of the six shops grew. Como declined by 4.1% and was below the previous year in 10 months out of 12.

The web shop grew by 10.6%, but it is less profitable than the shops. Its gross margin is 29%, compared with 37% in the shops, and customers return about 10% of what they buy. Among the products, sales of e-bikes increased by 10.9% and sales of traditional bikes decreased by 3.2%.

On Saturday 7 June 2025 the Monza shop sold only 35% of its usual amount. There was very little rain and it was not a public holiday. Nothing in the data explains it. Someone has to ask the shop.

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

## Notes on the method

**Effect of rain.** A simple average suggests that rain reduced sales by 14% in 2025 and by 8% in 2024. The rainy days fell in different months, however, so the two figures are not comparable. When rainy and dry days are compared for the same shop, month and weekday, the effect is 14% and 13%. The rain effect is part of the made-up data, so this result only shows that the method works.

**Missing data.** With a whole month of sales removed, the original checks still passed. There is now a check that stops the run if a month is missing or too many rows can't be read.

**Data cleaning.** The till files had Italian dates and decimals, 144 duplicated rows, shop codes written in different ways and one amount that could not be read. The web shop file had 60 duplicated orders, 40 test orders and 1,066 orders on the wrong day, because the times were recorded in UTC.

## How to run the project

```
pip install -r requirements.txt
python run_all.py
python tests/test_functional.py
```

The process takes a few seconds. It carries out 12 checks on every run, and there are 18 separate tests.

To get the figures above, set `CICLOVIA_OFFLINE=1` first so it uses the saved weather. Otherwise the script asks Open-Meteo, and falls back to the saved copy if that fails.

## Screenshots

![Dashboard](screenshots/1_dashboard.png)

![SQL query](screenshots/3_sql_query.png)

All of them are in [screenshots](screenshots/README.md).

## Contents

- `one_pager`, `brochure`, `deck` and `dashboard`: the documents that present the results
- `charts`: the charts used in the documents, drawn by `src/make_charts.py`
- `screenshots`: pictures of the dashboard and the code, still to be added
- `src`: the Python steps, with the business rules in `config.py`
- `sql`: tables, metrics and some additional queries
- `docs`: requirements, metric definitions, field mapping and test results
- `tests`: the functional tests
- `data`: source files, reference tables and the saved weather
- `powerbi`: formulas only, not yet tested in Power BI

## Limitations

In the saved weather data, Bergamo and Como use the weather recorded in Milan. A complete run with live weather has not been done yet. The hours saved that are mentioned in `docs` are estimates and have not been measured.

The company and its sales are made up. The weather data is real and comes from Open-Meteo.

## References

1. Zippenfenig, P. (2023). Open-Meteo.com Weather API [Computer software]. Zenodo. [doi.org/10.5281/zenodo.7970649](https://doi.org/10.5281/zenodo.7970649)
2. Open-Meteo. [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api): daily precipitation for Milan, Monza and Brescia. Licence CC BY 4.0.
