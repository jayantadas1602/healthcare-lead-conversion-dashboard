// =============================================================================
// Power Query (M) - paste each block into a NEW BLANK QUERY
// (Home > Transform data > New Source > Blank Query > Advanced Editor).
// Name the queries EXACTLY as the headers below so the DAX measures work.
// =============================================================================


// -----------------------------------------------------------------------------
// 0) PARAMETER:  DataFolder
//    Home > Manage Parameters > New Parameter
//    Name: DataFolder   Type: Text   Current value: C:\path\to\repo\data\
//    (keep the trailing backslash)
//    Or paste this into a blank query named DataFolder:
// -----------------------------------------------------------------------------
// "C:\Users\YOU\healthcare-lead-conversion-dashboard\data\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]


// -----------------------------------------------------------------------------
// 1) leads   (fact table)
// -----------------------------------------------------------------------------
let
    Source   = Csv.Document(File.Contents(DataFolder & "leads.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(
        Promoted,
        {
            {"lead_id", type text},
            {"created_at", type datetime},
            {"created_date", type date},
            {"channel", type text},
            {"service_line", type text},
            {"branch", type text},
            {"age_group", type text},
            {"agent_id", type text},
            {"first_response_minutes", Int64.Type},
            {"follow_up_attempts", Int64.Type},
            {"contacted", Int64.Type},
            {"first_contact_at", type datetime},
            {"appointment_booked", Int64.Type},
            {"appointment_booked_at", type datetime},
            {"appointment_date", type date},
            {"reminder_sent", Int64.Type},
            {"appointment_attended", Int64.Type},
            {"converted", Int64.Type},
            {"converted_at", type datetime},
            {"revenue_inr", Int64.Type},
            {"final_stage", type text},
            {"lost_reason", type text},
            {"phase", type text}
        },
        "en-US"
    ),
    AddDaysToConvert = Table.AddColumn(
        Typed, "days_to_convert",
        each if [converted_at] = null then null else Duration.TotalDays([converted_at] - [created_at]),
        type number
    ),
    AddResponseBucket = Table.AddColumn(
        AddDaysToConvert, "response_bucket",
        each
            if      [first_response_minutes] < 5    then "1) <5 min"
            else if [first_response_minutes] < 15   then "2) 5-15 min"
            else if [first_response_minutes] < 30   then "3) 15-30 min"
            else if [first_response_minutes] < 60   then "4) 30-60 min"
            else if [first_response_minutes] < 180  then "5) 1-3 h"
            else if [first_response_minutes] < 480  then "6) 3-8 h"
            else if [first_response_minutes] < 1440 then "7) 8-24 h"
            else "8) >24 h",
        type text
    ),
    AddCreatedHour = Table.AddColumn(AddResponseBucket, "created_hour", each Time.Hour(DateTime.Time([created_at])), Int64.Type),
    AddDayPart = Table.AddColumn(
        AddCreatedHour, "business_hours",
        each if [created_hour] >= 9 and [created_hour] < 19 then "Business hours" else "After hours",
        type text
    )
in
    AddDayPart


// -----------------------------------------------------------------------------
// 2) dim_date
// -----------------------------------------------------------------------------
let
    Source   = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(
        Promoted,
        {
            {"date", type date}, {"year", Int64.Type}, {"month_num", Int64.Type}, {"month_name", type text},
            {"month_start", type date}, {"quarter", type text}, {"week_num", Int64.Type},
            {"day_name", type text}, {"is_weekend", Int64.Type}, {"phase", type text}
        },
        "en-US"
    )
in
    Typed


// -----------------------------------------------------------------------------
// 3) agents
// -----------------------------------------------------------------------------
let
    Source   = Csv.Document(File.Contents(DataFolder & "agents.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(
        Promoted,
        {{"agent_id", type text}, {"agent_name", type text}, {"branch", type text}, {"tenure_months", Int64.Type}},
        "en-US"
    )
in
    Typed


// -----------------------------------------------------------------------------
// 4) channel_spend
// -----------------------------------------------------------------------------
let
    Source   = Csv.Document(File.Contents(DataFolder & "channel_spend.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(
        Promoted,
        {{"month", type date}, {"channel", type text}, {"marketing_spend_inr", Int64.Type}},
        "en-US"
    )
in
    Typed


// -----------------------------------------------------------------------------
// 5) dim_channel   (distinct channel list, one row per channel)
//    Reference the 'leads' query: right-click leads > Reference, then paste:
// -----------------------------------------------------------------------------
let
    Source   = leads,
    Selected = Table.SelectColumns(Source, {"channel"}),
    Distinct = Table.Distinct(Selected),
    Sorted   = Table.Sort(Distinct, {{"channel", Order.Ascending}})
in
    Sorted


// -----------------------------------------------------------------------------
// 6) dim_response_bucket  (sort helper so buckets order correctly on charts)
// -----------------------------------------------------------------------------
let
    Source = #table(
        type table [response_bucket = text, sort_order = Int64.Type],
        {
            {"1) <5 min", 1}, {"2) 5-15 min", 2}, {"3) 15-30 min", 3}, {"4) 30-60 min", 4},
            {"5) 1-3 h", 5}, {"6) 3-8 h", 6}, {"7) 8-24 h", 7}, {"8) >24 h", 8}
        }
    )
in
    Source
