# Ciclovia: which bike shops are growing?

Ciclovia is a made-up bike retailer with six shops in Lombardy and a web shop. The tills, the web shop and the weather each come in their own format, and they don't agree. This project puts them together with Python and SQL and then asks the simple questions: is it growing, where, and what looks odd?

In a hurry? Read the [one-pager](one_pager/Ciclovia_One_Pager.pdf). The [brochure](brochure/Ciclovia_Brochure.pdf) explains more, in three pages. To click around, download the [dashboard](dashboard/Ciclovia_Dashboard.html) (there's a download button on that page) and open it in a browser. It works offline.

## What I found
- Sales went from EUR 12.33m to EUR 12.97m, up 5.2%.
- Five shops grew. Como fell 4.1%, and it was down in 10 months out of 12.
- The web shop grew 10.6%, but it earns less: 29% gross margin against 37% in the shops. People also send back a lot more.
- E-bikes are up 10.9% and normal bikes are down 3.2%.
- On Saturday 7 June 2025 Monza sold about a third of what it normally does. It hardly rained and it wasn't a holiday. The data can't explain it, so someone has to ask the shop.

## Two things that can fool you
**Rain.** A simple average says rain hurt sales much more in 2025 than in 2024 (17% against 11%). It didn't. The rainy days just fell in different months. Comparing the same shop, month and weekday gives 16% and 17%. I built the rain effect into the data myself, so this only shows that the method works.

**A missing month.** I took a whole month of sales out to see what would happen, and every check still passed. That was not good. Now the run stops if a month is missing or too many rows can't be read.

## Cleaning up
The tills had Italian dates and decimals, 144 rows in there twice, shop codes written in different ways and one amount nobody can read. The web shop had 60 orders sent twice, 40 test orders, and 1,066 orders on the wrong day because the times were in UTC.

## Run it
```
pip install -r requirements.txt
python run_all.py
python tests/test_functional.py
```
It takes a few seconds. There are 12 checks on every run and 18 tests.

To get the same numbers as above, set `CICLOVIA_OFFLINE=1` first. That uses the saved weather. Without it, the script asks Open-Meteo for the weather and goes back to the saved copy if that doesn't work.

## Where things are
- `one_pager`, `brochure` and `dashboard`: start here
- `src`: the Python steps. The business rules are all in `config.py`
- `sql`: tables, metrics, and a few extra queries
- `docs`: requirements, metric definitions, field mapping, test results
- `tests`, `data`: what the names say
- `powerbi`: formulas only, never tried in Power BI

## What's not done
- Bergamo and Como use Milan's weather in the saved copy. A full run with live weather is still to do.
- The hours saved in `docs` are estimates. I haven't timed it.

The company and its sales are made up. The weather is real, from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
