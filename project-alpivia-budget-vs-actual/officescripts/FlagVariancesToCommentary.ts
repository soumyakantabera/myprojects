// Alpivia BvA pack (fictional company, synthetic data) - Office Script.
// Needs the Automate tab (Microsoft 365 business or education plans; not every personal plan has it).
// It does NOT refresh Power Query; run the VBA macro (desktop) or Data > Refresh All first.
// What it does: every Report line flagged "Explain" is copied to the tCommentary table for the
// controller to fill in, and the run is logged in tRunLog.
function main(workbook: ExcelScript.Workbook) {
  const report = workbook.getWorksheet("Report");
  const lines = report.getRange("B7:H14").getValues();          // P&L line, actual, budget, variance, variance %, type, flag
  const control = workbook.getTable("tControl").getRangeBetweenHeaderAndTotal().getValues();
  const setting = (name: string): string => {
    const row = control.find(r => r[0] === name);
    return row ? String(row[1]) : "";
  };
  const month = setting("Selected_Month");
  const commentary = workbook.getTable("tCommentary");
  const existing = commentary.getRangeBetweenHeaderAndTotal().getValues();
  let added = 0;
  lines.forEach(r => {
    if (r[6] !== "Explain") return;
    const already = existing.some(e => e[0] === month && e[1] === r[0]);
    if (already) return;
    commentary.addRow(-1, [month, r[0], r[3], r[4], "", "", "Open"]);
    added++;
  });
  workbook.getTable("tRunLog").addRow(-1, [new Date().toISOString().slice(0, 16).replace("T", " "), month, "Office Script", 0, `${added} lines sent to Commentary`]);
}
