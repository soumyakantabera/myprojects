# To do

The project can be read as it is, but so far the files have only been opened on Linux. This is what I still want to check or replace.

## Power BI

The report is written as project files and has never been opened in Power BI. The page images in `powerbi/preview` are drawings made with Python, so they go as soon as there are real screenshots.

- [ ] Open `powerbi/Navaro.pbip` in Power BI Desktop and refresh the data. The Summary page should show revenue of 28.21M and EBITDA of 3.15M.
- [ ] Try the product family filter on the Sales page, and fix any label that is cut off.
- [ ] Take a screenshot of each of the five pages and replace the drawings, also in the README.
- [ ] Put a Power BI page back in the brochure, this time with the real screenshots.
- [ ] Save a copy as `.pbix`, for people who prefer a single file.
- [ ] Correct the sentence "The Power BI report has not yet been opened in Power BI Desktop" in the README, the one-pagers, the brochure and the presentation. `tests/audit_project.py` looks for it, so the test has to change too.

## Excel, Word and PowerPoint

- [ ] Open `excel/navaro_fpa_pack.xlsx` in desktop Excel, recalculate it, and see if the nine checks still say OK.
- [ ] Look through the Word and PowerPoint files in Microsoft Office. The line breaks may move, and the one-pagers have to stay on one page.

## Later

- [ ] Time one full monthly update. The three hours a month in the process map are an estimate.
- [ ] Go back over the payment times and tax amounts in the cash forecast, because the December shortfall depends on them.
