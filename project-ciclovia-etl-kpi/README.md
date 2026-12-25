# Ciclovia: sales by shop, 2024 and 2025

Ciclovia is a made-up bike retailer with six shops in Lombardy and a web shop. The shop tills, the web shop and the weather data come in different formats, and the files did not agree with each other. This project combines them with Python and SQL and presents the results by shop, by channel and by product.

The [one-pager](one_pager/Ciclovia_One_Pager.pdf) gives a summary, and the [brochure](brochure/Ciclovia_Brochure.pdf) explains the results in three pages. The [dashboard](dashboard/Ciclovia_Dashboard.html) has to be downloaded and opened in a browser, and it also works offline.

## Main findings

Net sales increased from EUR 12.33m to EUR 12.97m, a growth of 5.2%. Five of the six shops grew. Como declined by 4.1% and was below the previous year in 10 months out of 12.

The web shop grew by 10.6%, but it is less profitable than the shops. Its gross margin is 29%, compared with 37% in the shops, and customers return about 10% of what they buy. Among the products, sales of e-bikes increased by 10.9% and sales of traditional bikes decreased by 3.2%.

On Saturday 7 June 2025 the Monza shop sold only 35% of its usual amount. There was very little rain and it was not a public holiday. The data does not explain the drop, so the shop should be asked.

## Notes on the method

**Effect of rain.** A simple average suggests that rain reduced sales by 17% in 2025 and by 11% in 2024. The rainy days fell in different months, however, so the two figures are not comparable. When rainy and dry days are compared for the same shop, month and weekday, the effect is 17% and 16%. The rain effect is part of the made-up data, so this result only shows that the method works.

**Missing data.** As a test, I removed a whole month of sales, and all the checks still passed. I therefore added a check that stops the run if a month is missing or if too many rows cannot be read.

**Data cleaning.** The till files had Italian dates and decimals, 144 duplicated rows, shop codes written in different ways and one amount that could not be read. The web shop file had 60 duplicated orders, 40 test orders and 1,066 orders on the wrong day, because the times were recorded in UTC.

## How to run the project

```
pip install -r requirements.txt
python run_all.py
python tests/test_functional.py
```

The process takes a few seconds. It carries out 12 checks on every run, and there are 18 separate tests.

To obtain the figures shown above, set `CICLOVIA_OFFLINE=1` before running it, so that the saved weather data is used. Without this setting, the script requests the weather from Open-Meteo and uses the saved copy if the request fails.

## Contents

- `one_pager`, `brochure` and `dashboard`: the documents that present the results
- `src`: the Python steps, with the business rules in `config.py`
- `sql`: tables, metrics and some additional queries
- `docs`: requirements, metric definitions, field mapping and test results
- `tests`: the functional tests
- `data`: source files, reference tables and the saved weather
- `powerbi`: formulas only, not yet tested in Power BI

## Limitations

In the saved weather data, Bergamo and Como use the weather recorded in Milan. A complete run with live weather has not been done yet. The hours saved that are mentioned in `docs` are estimates and have not been measured.

The company and its sales are made up. The weather data is real and comes from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
