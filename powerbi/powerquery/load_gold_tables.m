// Power Query (M) - load gold Parquet tables produced by `hma`.
//
// 1. In Power BI Desktop: Home > Transform data > Manage Parameters > New parameter
//      Name: DataFolder   Type: Text   Current value: C:\path\to\homeland-mission-analytics\data\gold\
// 2. For each table: New Source > Blank Query > Advanced Editor, paste ONE block below,
//    change the file name, and name the query exactly like the file (e.g. fact_pa_project).
//
// Parquet keeps the column types set in Python, so no "Changed Type" steps are needed.

// ---- P1 FEMA ---------------------------------------------------------------
let
    Source = Parquet.Document(File.Contents(DataFolder & "fema\fact_pa_project.parquet"))
in
    Source

// Repeat for: fema\dim_disaster, fema\dim_applicant, fema\dim_damage_category,
//             fema\dim_date, fema\obligation_pace

// ---- P2 TSA ----------------------------------------------------------------
// tsa\forecast_daily, tsa\backtest_predictions, tsa\backtest_folds, tsa\staffing_forecast,
// tsa\peak_heatmap, tsa\reconciliation, tsa\dim_date

// ---- P3 Budget -------------------------------------------------------------
// budget\fact_execution_period, budget\execution_scorecard, budget\fact_federal_account,
// budget\fact_component, budget\dim_date

// ---- Shared: Data Health page (all three reports) ---------------------------
let
    Source = Parquet.Document(File.Contents(DataFolder & "quality\dq_results.parquet")),
    Latest = Table.Group(Source, {"dataset", "rule"}, {{"run_ts", each List.Max([run_ts]), type datetime}}),
    Joined = Table.NestedJoin(Source, {"dataset", "rule", "run_ts"}, Latest, {"dataset", "rule", "run_ts"}, "L", JoinKind.Inner),
    Result = Table.RemoveColumns(Joined, {"L"})
in
    Result
