# Power BI Build Guide (≈ 60-90 minutes)

A `.pbix` binary can't be generated outside Power BI Desktop, so this guide gives you everything needed to rebuild the dashboard exactly: data load, model, measures, theme and a page-by-page layout.

**Requirements:** Power BI Desktop (free, Windows). The `data/*.csv` files from this repo.

---

## Step 1: Load the data
1. Open Power BI Desktop > **Home > Transform data** to open Power Query.
2. Create the `DataFolder` parameter and the 6 queries exactly as shown in [`power_query.m`](power_query.m).
3. **Close & Apply.**

## Step 2: Build the model
1. Open **Model view** and create the relationships listed at the bottom of [`dax_measures.md`](dax_measures.md).
2. Mark `dim_date` as the date table.
3. Hide technical columns from Report view (`lead_id`, timestamps you don't chart, helper columns).
4. Set data categories / sorting:
   - `dim_date[month_name]` > sort by `dim_date[month_num]`
   - `leads[response_bucket]` sorts correctly already because of the `1) … 8)` prefixes.

## Step 3: Add measures and helper tables
Copy every block from [`dax_measures.md`](dax_measures.md) into the `_Measures` table. Create the two calculated tables (`Funnel Stages`, `Cohort Window`) via **Modeling > New table**.

## Step 4: Apply the theme
**View > Themes > Browse for themes** > select [`theme.json`](theme.json).
Set canvas size **16:9 (1280 × 720)** under *Format page > Canvas settings*.

---

## Step 5: Build the pages

### Page 1: Executive Overview
Purpose: *Did the changes work, and how much is it worth?*

| Position | Visual | Fields |
|---|---|---|
| Top-left, 4 KPI cards | Card | `Total Leads`, `Lead-to-Conversion %`, `Revenue (INR)`, `Median Response (min)` |
| Top banner | Card (callout) | `Uplift Headline` |
| Left-middle | Clustered column | Axis: `dim_date[phase]` / Values: `Contact Rate %`, `Booking Rate %`, `Show Rate %`, `Close Rate %` |
| Right-middle | Line chart | Axis: `dim_date[month_start]` / Values: `Lead-to-Conversion %` / add a **constant line** (x-axis) at 1 Jul 2025 labelled "Process changes go live" |
| Bottom-left | Card pair | `Baseline Conversion %` vs `Optimised Conversion %` with `Conversion Uplift (pp)` as a subtitle |
| Right column | Slicers | `dim_date[phase]`, `leads[service_line]`, `leads[branch]` |

### Page 2: Funnel & Drop-off
| Visual | Fields |
|---|---|
| Funnel chart | Group: `Funnel Stages[Stage]` / Values: `Funnel Value` / Tooltip: `Funnel % of Leads`, `Funnel Step Conversion %` |
| Table | Phase × stage-to-stage rates (the four `…Rate %` measures) with **conditional formatting** (data bars) |
| Slicers | `phase`, `channel`, `service_line` |
| Smart narrative (optional) | Auto summary of the biggest leak |

### Page 3: Channel Performance
| Visual | Fields |
|---|---|
| Bar chart | Axis: `leads[channel]` / Values: `Lead-to-Conversion %` (sorted desc) |
| Scatter | X: `Cost per Lead` / Y: `Lead-to-Conversion %` / Size: `Total Leads` / Legend: `channel` |
| Bar | `Cost per Converted Patient` by channel |
| Matrix | Rows: `channel` / Columns: `phase` / Values: `Total Leads`, `Lead-to-Conversion %`, `Cost per Converted Patient` |
| Cards | `Marketing Spend (INR)`, `Revenue per ₹1 Spent` |

> The scatter is the headline visual: low-cost + high-conversion channels sit top-left (scale them), high-cost + low-conversion channels sit bottom-right (fix or cut).

### Page 4: Speed-to-Lead & Operations
| Visual | Fields |
|---|---|
| Column + line combo | Axis: `leads[response_bucket]` / Columns: `Total Leads` / Line: `Contact Rate %` |
| Clustered bars | Axis: `leads[business_hours]`, Legend: `phase` / Values: `Median Response (min)` |
| Column | Axis: `leads[follow_up_attempts]` / Values: `Contact Rate %` |
| Card pair | `Show Rate %` where `reminder_sent` = 0 vs 1 (use a simple table with `reminder_sent` as rows) |
| Gauge | `% Responded Within 30 Min` (target 90%) |

### Page 5: Cohorts & Lost Leads
| Visual | Fields |
|---|---|
| Matrix (heat-map style) | Rows: `dim_date[month_name]` / Columns: `Cohort Window[Window]` / Values: `Converted Within Window %` / Conditional format: background colour scale |
| Stacked bar | Axis: `leads[lost_reason]` / Values: `Total Leads` filtered to `converted = 0` / Legend: `phase` |
| Donut | `leads[final_stage]` share |
| Footnote text box | "Cohorts from Nov-Dec 2025 are still maturing (right-censored)." |

### Page 6: Team & Branch
| Visual | Fields |
|---|---|
| Bar | `agents[agent_name]` × `Lead-to-Conversion %`, colour by `Conversion Status` |
| Table | agent, branch, leads, conversion, `Agent Gap vs Team (pp)`, avg response |
| Clustered column | `leads[branch]` × `Lead-to-Conversion %` by phase |
| Treemap | `service_line` sized by `Revenue (INR)` |

---

## Step 6: Polish
- **Sync slicers** across pages (View > Sync slicers) for `phase`, `service_line`, `branch`.
- Add **page navigation buttons** (Insert > Buttons > Navigator > Page navigator).
- Add **tooltips pages** for the funnel and channel bar visuals.
- Add **bookmarks**: "Baseline only", "Optimised only", "Full year".
- Turn on **alt text** for every visual (accessibility).
- Set the **default page** to *Executive Overview*.

## Step 7: Export screenshots for the README
1. For each page: *File > Export > Export to PDF*, or use Windows Snipping Tool.
2. Save PNGs in `images/dashboard/` named `page1_overview.png`, `page2_funnel.png`, and so on.
3. Reference them in the README under **Dashboard preview**.
4. Save the finished file as `powerbi/Healthcare_Lead_Conversion.pbix`. It is a small file (~1 MB) and fine to commit.

## Troubleshooting
| Symptom | Fix |
|---|---|
| Dates show as text | Re-apply `type date` in Power Query; check locale `en-US` |
| `Marketing Spend` blank | Make sure `channel_spend[month]` is `date` type and the `dim_date[month_start]` column exists |
| Funnel stages out of order | Sort `Funnel Stages[Stage]` by `Order` |
| Baseline/Optimised cards both show same value | The `ALL ( dim_date )` filter was removed; restore it |
