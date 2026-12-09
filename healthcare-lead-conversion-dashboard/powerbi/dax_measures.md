# DAX Measures & Calculated Tables

Create a dedicated empty table called **`_Measures`** (Home > Enter Data > name it `_Measures`, delete the dummy column afterwards) and put every measure below in it. Organise them into **display folders** as shown in the headings.

> Table names used: `leads`, `dim_date`, `agents`, `channel_spend`, `dim_channel`.

---

## 1. Volume (display folder: `1 Volume`)

```dax
Total Leads = COUNTROWS ( leads )

Contacted Leads = SUM ( leads[contacted] )

Appointments Booked = SUM ( leads[appointment_booked] )

Appointments Attended = SUM ( leads[appointment_attended] )

Converted Patients = SUM ( leads[converted] )

Revenue (INR) = SUM ( leads[revenue_inr] )
```

## 2. Conversion rates (display folder: `2 Rates`)

```dax
Lead-to-Conversion % = DIVIDE ( [Converted Patients], [Total Leads] )

Contact Rate % = DIVIDE ( [Contacted Leads], [Total Leads] )

Booking Rate % = DIVIDE ( [Appointments Booked], [Contacted Leads] )

Show Rate % = DIVIDE ( [Appointments Attended], [Appointments Booked] )

Close Rate % = DIVIDE ( [Converted Patients], [Appointments Attended] )
```

## 3. Speed & activity (display folder: `3 Speed`)

```dax
Avg Response (min) = AVERAGE ( leads[first_response_minutes] )

Median Response (min) = MEDIAN ( leads[first_response_minutes] )

% Responded Within 30 Min =
DIVIDE (
    CALCULATE ( COUNTROWS ( leads ), leads[first_response_minutes] <= 30 ),
    [Total Leads]
)

Avg Follow-ups per Lead = AVERAGE ( leads[follow_up_attempts] )

Reminder Coverage % =
DIVIDE (
    CALCULATE ( COUNTROWS ( leads ), leads[appointment_booked] = 1, leads[reminder_sent] = 1 ),
    [Appointments Booked]
)
```

## 4. Money (display folder: `4 Economics`)

```dax
Avg Revenue per Conversion =
DIVIDE ( [Revenue (INR)], [Converted Patients] )

Revenue per Lead = DIVIDE ( [Revenue (INR)], [Total Leads] )

-- Marketing spend is stored monthly by channel. We link it to the date filter with
-- TREATAS so no extra relationship to dim_date is needed.
Marketing Spend (INR) =
CALCULATE (
    SUM ( channel_spend[marketing_spend_inr] ),
    TREATAS ( VALUES ( dim_date[month_start] ), channel_spend[month] )
)

Cost per Lead = DIVIDE ( [Marketing Spend (INR)], [Total Leads] )

Cost per Converted Patient = DIVIDE ( [Marketing Spend (INR)], [Converted Patients] )

Revenue per ₹1 Spent = DIVIDE ( [Revenue (INR)], [Marketing Spend (INR)] )
```

## 5. Before vs after (display folder: `5 Impact`)

These ignore the date slicer on purpose (`ALL ( dim_date )`) so the comparison card always shows the two phases side by side. Keep the Channel / Service / Branch slicers working by leaving the other tables' filters intact.

```dax
Baseline Conversion % =
CALCULATE (
    [Lead-to-Conversion %],
    ALL ( dim_date ),
    dim_date[phase] = "Baseline (Jan-Jun)"
)

Optimised Conversion % =
CALCULATE (
    [Lead-to-Conversion %],
    ALL ( dim_date ),
    dim_date[phase] = "Optimised (Jul-Dec)"
)

Conversion Uplift (relative) =
DIVIDE ( [Optimised Conversion %] - [Baseline Conversion %], [Baseline Conversion %] )

Conversion Uplift (pp) =
( [Optimised Conversion %] - [Baseline Conversion %] ) * 100

Baseline Median Response =
CALCULATE ( [Median Response (min)], ALL ( dim_date ), dim_date[phase] = "Baseline (Jan-Jun)" )

Optimised Median Response =
CALCULATE ( [Median Response (min)], ALL ( dim_date ), dim_date[phase] = "Optimised (Jul-Dec)" )

Uplift Headline =
"+" & FORMAT ( [Conversion Uplift (relative)], "0%" ) & " lead-to-conversion"
```

## 6. Funnel visual helper (display folder: `6 Funnel`)

Power BI's funnel chart needs one measure and one category column. Create a **disconnected** table, then a SWITCH measure.

**Calculated table:**
```dax
Funnel Stages =
DATATABLE (
    "Stage", STRING,
    "Order", INTEGER,
    {
        { "1. Leads", 1 },
        { "2. Contacted", 2 },
        { "3. Appointment booked", 3 },
        { "4. Attended", 4 },
        { "5. Converted", 5 }
    }
)
```
Select the `Stage` column > Column tools > **Sort by column** > `Order`.

**Measures:**
```dax
Funnel Value =
SWITCH (
    SELECTEDVALUE ( 'Funnel Stages'[Order] ),
    1, [Total Leads],
    2, [Contacted Leads],
    3, [Appointments Booked],
    4, [Appointments Attended],
    5, [Converted Patients]
)

Funnel % of Leads = DIVIDE ( [Funnel Value], [Total Leads] )

-- Drop-off vs previous stage, for the tooltip
Funnel Step Conversion % =
VAR _ord = SELECTEDVALUE ( 'Funnel Stages'[Order] )
VAR _prev =
    SWITCH (
        _ord - 1,
        1, [Total Leads],
        2, [Contacted Leads],
        3, [Appointments Booked],
        4, [Appointments Attended]
    )
RETURN IF ( _ord = 1, 1, DIVIDE ( [Funnel Value], _prev ) )
```

## 7. Cohort windows (display folder: `7 Cohort`)

Rows = month of enquiry (`dim_date[month_name]`), columns = the window table below, values = the measure.

**Calculated table:**
```dax
Cohort Window =
DATATABLE (
    "Window", STRING,
    "Days", INTEGER,
    { { "≤ 7 days", 7 }, { "≤ 14 days", 14 }, { "≤ 30 days", 30 }, { "≤ 60 days", 60 } }
)
```
Sort `Window` by `Days`.

**Measure:**
```dax
Converted Within Window % =
VAR _days = SELECTEDVALUE ( 'Cohort Window'[Days] )
VAR _conv =
    CALCULATE (
        COUNTROWS ( leads ),
        leads[converted] = 1,
        leads[days_to_convert] <= _days
    )
RETURN DIVIDE ( _conv, [Total Leads] )
```

> **Heads-up:** cohorts from the last 1-2 months are *right-censored*: they haven't had a full 30/60 days to convert yet by the data's end date. Add a footnote on the visual.

## 8. Ranking & flags (display folder: `8 Ranking`)

```dax
Channel Rank (Conversion) =
RANKX ( ALL ( dim_channel[channel] ), [Lead-to-Conversion %], , DESC, DENSE )

Agent Gap vs Team (pp) =
VAR _team = CALCULATE ( [Lead-to-Conversion %], ALL ( agents ) )
RETURN ( [Lead-to-Conversion %] - _team ) * 100

-- Conditional-format helper: red / amber / green
Conversion Status =
VAR _c = [Lead-to-Conversion %]
RETURN SWITCH ( TRUE (), _c >= 0.14, "Strong", _c >= 0.09, "Average", "Weak" )
```

## 9. Dynamic titles (display folder: `9 Labels`)

```dax
Title - Funnel =
"Funnel for " & IF ( ISFILTERED ( dim_date[phase] ), SELECTEDVALUE ( dim_date[phase], "selected period" ), "all periods" )

Title - Channel =
"Conversion & cost by channel (" & FORMAT ( [Total Leads], "#,0" ) & " leads)"
```

---

### Formatting cheat-sheet
| Measure group | Format |
|---|---|
| Counts | Whole number, thousands separator |
| `%` rates | Percentage, 1 decimal |
| Revenue / spend | Currency ₹, 0 decimals (set format string `"₹"#,0`) |
| Response minutes | Whole number |

### Model relationships
| From (many) | To (one) | Direction |
|---|---|---|
| `leads[created_date]` | `dim_date[date]` | Single |
| `leads[channel]` | `dim_channel[channel]` | Single |
| `leads[agent_id]` | `agents[agent_id]` | Single |
| `channel_spend[channel]` | `dim_channel[channel]` | Single |

Mark `dim_date` as a **date table** (Table tools > Mark as date table > `date`).
