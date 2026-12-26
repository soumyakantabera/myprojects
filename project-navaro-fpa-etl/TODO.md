# To do

The project can be read as it is, but so far the files have only been opened on Linux. This is what I still want to test, replace or add.

## 1. Test the files

- [ ] Power BI: open `powerbi/Navaro.pbip` in Power BI Desktop and refresh the data. The Summary page should show revenue of 28.21M and EBITDA of 3.15M. Try the product family filter on the Sales page, and fix any label that is cut off.
- [ ] Excel: open `excel/navaro_fpa_pack.xlsx` in desktop Excel, recalculate it, and see if the nine checks still say OK.
- [ ] Word and PowerPoint: look through the one-pagers, the brochure and the presentation. The line breaks may move, and the one-pagers have to stay on one page.
- [ ] Python: run `python run_all.py` and `python tests/audit_project.py` on Windows.

## 2. Take the screenshots and export the report

The page images in `powerbi/preview` are drawings made with Python. They go as soon as there are real ones.

- [ ] Take one screenshot of each page, as PNG. Only the report page should be visible, without the Power BI menus, and the window should be as large as possible so that the numbers stay sharp.
- [ ] Save them in `powerbi/preview` with the names of the drawings: `1_Summary.png`, `2_Sales.png`, `3_Production_and_margin.png`, `4_Stock_and_customers.png`, `5_Data_quality.png`.
- [ ] Export all the pages to one PDF (File, Export, Export to PDF) and save it as `powerbi/Navaro_Power_BI.pdf`.
- [ ] Save a copy of the report as `powerbi/Navaro.pbix`, for people who prefer a single file.

## 3. Add them to the documents

The Word and PowerPoint files have a grey box for each chart and screenshot. The PDFs show the same boxes until they are exported again.

- [ ] Charts: open `excel/Navaro_Charts.xlsx`, copy the chart with the number written in the box, and paste it in.
- [ ] Screenshots: save them with the file name written in the box, then insert them.
- [ ] Check that the one-pagers still fit on one page, then save each file as PDF again.
- [ ] README: say that the images are now real screenshots.
- [ ] Take out the sentence that says the Power BI report has not yet been opened in Power BI Desktop. It is in the README, the one-pagers, the brochure and the presentation.
- [ ] Update `tests/audit_project.py`, which looks for that sentence and counts the pages and slides.

## 4. Later

- [ ] Time one full monthly update. The three hours a month in the process map are an estimate.
- [ ] Go back over the payment times and tax amounts in the cash forecast, because the December shortfall depends on them.
