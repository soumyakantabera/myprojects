<h1><picture><source media="(max-width: 640px)" srcset="../images/banner_thesis_mobile.svg"><img src="../images/banner_thesis.svg" width="100%" alt="Master's thesis: Inventory growth and future margins. Statistical study of 279 listed companies in 14 countries: 3,055 company-years and 13 sector tests. Effect in semiconductors, 6 companies: strong. The same test with 15 companies: about 9 times smaller. I rejected the idea: 0 of 13 sector tests are significant."></picture></h1>

<a href="reports/Thesis_Brochure.pdf"><img src="../images/button_brochure.svg" height="36" alt="View brochure (PDF)"></a>
<a href="reports/Thesis_Brochure_IT.pdf"><img src="../images/button_brochure_it.svg" height="36" alt="View brochure in Italian (PDF)"></a>
<a href="https://doi.org/10.2139/ssrn.7082778"><img src="../images/button_paper.svg" height="36" alt="Read the paper on SSRN"></a>
<a href="../README.md"><img src="../images/button_all_projects.svg" height="36" alt="All projects"></a>

When a company's inventory grows faster than its sales, and more than at similar companies, do its margin, cash flow and share return decline? This is the question of my master's thesis at the University of Florence (2025/2026, supervisor Prof. Alessandro Giannozzi).

The brochure is the short version, in three pages. The paper on SSRN has the full method and all the tests.

<img src="../images/preview_thesis.png" width="100%" alt="Two charts from the thesis: change in gross margin by industry, and share of large margin declines by number of warning flags">

## Main findings

| Hypothesis: when the signal is high | Result | Main figure |
|---|---|---|
| H1: gross margin declines the following year | Supported, small effect | -0.24 points when the signal rises by one standard deviation, p-value 0.0135 |
| H2: operating cash flow is weaker that same year | Supported | -1.87 points of operating cash margin, also for one standard deviation |
| H3: shares return less than peers over 12 months | Supported in part | -4.7% a year with equal weights, not significant when weighted by company size |
| H4: a large margin decline is more likely | Supported | A large decline in 17.1% of cases with three or four warning flags, and in 12.6% with no flag or one |
| Extension: semiconductors and apparel react most | Rejected | 0 of 13 tests significant |

## A first result that did not hold

The first phase of the research found a strong effect in semiconductors, but with only six companies. With 15 companies the effect was about nine times smaller, and none of the 13 tests was significant. I rejected the hypothesis and reported it in the thesis.

## Method

1. Sample: 297 large companies from US and European indices. 279 of them met the size and data criteria, with 3,055 company-years.
2. Signal: inventory growth minus sales growth, compared with similar companies in the same year.
3. Test: panel regressions with company and year fixed effects.
4. Check: 17 versions of the main test, and placebo tests.

## Limitations

- The H1 result comes mainly from the European companies. For the US companies alone it is not significant.
- H1 narrowly misses the corrected threshold for four tests (p-value 0.0135 against 0.0125).
- Companies that failed or were delisted are not in the sample, so the actual risk is probably higher.
- The data is annual. Quarterly data could show the problem earlier.
- The results show prediction, not cause.
- The accounts come from FactSet, which needs a licence. For this reason the data is not in this repository, and the calculation cannot be repeated from here.

## The same idea in the other projects

- [Interpump](../project-listed-company-model): the model compares inventory growth with sales growth, in a simple form without the comparison with peers.
- [Navaro Casa](../project-navaro-fpa-etl): in this made-up company, the stock of three slow products goes from EUR 198k to EUR 761k in a year, while they sell less.

## Contents

- `reports`: the brochure in English and in Italian, each in PDF and in Word

## References

- Bera, S. (2026). Inventory Buildup as an Early-Warning Signal: Working-Capital Overhang, Margin Compression, and the Limits of a Sector Signal. SSRN. [doi.org/10.2139/ssrn.7082778](https://doi.org/10.2139/ssrn.7082778)

© 2026 Soumyakanta Bera, [github.com/soumyakantabera](https://github.com/soumyakantabera), [MIT License](https://github.com/soumyakantabera/myprojects/blob/main/LICENSE). The licence does not cover the paper on SSRN.
