# Alpivia: why was 2025 profit 26% below plan?

Alpivia is a made-up IT company in Milan. It planned an EBITDA of EUR 2.77m for 2025 and ended up with EUR 2.05m. This project looks for the EUR 716k in between.

In a hurry? The [one-pager](one_pager/Alpivia_One_Pager.pdf) has the whole story. The [brochure](brochure/Alpivia_Brochure.pdf) explains it in three pages, and the [deck](deck/Alpivia_Deck.pdf) goes deeper (13 slides).

## What I found
- Until June it was roughly on budget, even EUR 14k ahead.
- Then Northwind, a big client, paused some projects. It finished EUR 674k short. All the other revenue together was EUR 201k over budget.
- Consulting kept paying for subcontractors: EUR 480k more than planned, against EUR 109k saved on salaries.
- The bad part is that 2025 only had six bad months. A full year like that would cost about EUR 1.46m.

So before anyone signs the 2026 budget, I'd call Northwind.

## The data was a bit of a mess (on purpose)
March was saved twice. EUR 69k of recruiting fees sat on an account nobody had mapped. October had its columns in a different order, and some cost-centre codes were typed any old way.

The first two matter most. With both left in, the miss would have looked like EUR 350k, about half the real one, and it would have looked believable. There are seven checks for this now, and the macro won't save a PDF if one of them fails.

## Where things are
- `one_pager`, `brochure` and `deck`: start here
- `output`: the September and December reports as PDFs
- `excel`: the workbook. `September_2025_Manual_Pack.xlsx` is the same month done with formulas only
- `data`: ledger files, budget, billing, headcount, exchange rates
- `powerquery`, `vba`, `officescripts`: the code behind the workbook
- `powerbi`: formulas only, there's no report
- `tests`: expected results and the test list

To refresh the workbook, put this folder at `C:\Alpivia`. The queries look there. The macro has to be imported from `vba` first.

## What's not done
I haven't run the refresh or the macro in desktop Excel yet. The numbers do match a separate calculation in Python, but that isn't the same thing. The Power BI formulas are untested too.

The company is made up. The exchange rates are real (ECB monthly averages for 2025), and so are the 2024 results of the companies I compare it with: Reply, Sesa, WIIT, Capgemini and Accenture. The sources are on the `Benchmarks_Peers` sheet.
