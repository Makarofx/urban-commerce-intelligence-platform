# Pipeline Run Report

Generated at: `2026-07-05T06:35:49+00:00`

| Status | Count |
|---|---:|
| Passed | 12 |
| Failed | 0 |

| Step | Status | Detail |
|---|---:|---|
| write_data_checklist | passed | Raw data download checklist written to D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\reports\raw_data_download_checklist.md. Datasets ready: 5/5. |
| validate_raw_data | passed | Raw data validation complete. Passed: 20; warnings: 1; failed: 0; report: D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\reports\raw_data_validation_report.md. |
| build_warehouse | passed | WarehouseBuildResult(summary='Warehouse built at D:\\RATTANUNT\\Project\\Urban Commerce Intelligence Platform\\data\\processed\\urban_commerce.duckdb. Loaded datasets: m5, olist, marketing_ab, inside_airbnb_bangkok, osm.', db_path=WindowsPath('D:/RATTANUNT/Project/Urban Commerce Intelligence Platform/data/processed/urban_commerce.duckdb'), report_path=WindowsPath('D:/RATTANUNT/Project/Urban Commerce Intelligence Platform/reports/data_quality_report.md'), validations=[ValidationResult(dataset='m5', status='loaded', detail='Loaded sales_train_evaluation.csv.', row_count=970500), ValidationResult(dataset='olist', status='loaded', detail='Loaded Olist marketplace tables.', row_count=99441), ValidationResult(dataset='marketing_ab', status='loaded', detail='Loaded marketing_AB.csv.', row_count=588101), ValidationResult(dataset='inside_airbnb_bangkok', status='loaded', detail='Loaded Bangkok listing data.', row_count=17396), ValidationResult(dataset='osm', status='loaded', detail='Loaded poi_features.csv.', row_count=50)]) |
| train_forecast | passed | Forecast training complete. Best model: exponential_smoothing; validation MAPE: 1.0525; forecast rows: 560. |
| train_growth | passed | Growth model complete. Model: random_forest_repeat_purchase; scored customers: 87008; validation metric: 0.6165. |
| evaluate_experiment | passed | Experiment marketing_ab evaluated. Decision: ship; absolute uplift: 0.0077; p-value: 0.0000. |
| score_locations | passed | Location scoring complete. Scored locations: 25; top location: Khlong Toei. |
| run_monitoring | passed | Monitoring refresh complete. Metric rows written: 27. |
| export_bi_tables | passed | BI export complete. Files written: 19; manifest: D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\data\exports\bi\BI_EXPORT_MANIFEST.md. |
| write_business_report | passed | Business summary written to D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\reports\business_summary.md. Sections: 9. |
| write_business_metrics | passed | Business metrics report written to D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\reports\business_metrics_report.md. Queries executed: 9. |
| audit_readiness | passed | Readiness audit complete. Passed: 64; warnings: 0; missing: 0; report: D:\RATTANUNT\Project\Urban Commerce Intelligence Platform\reports\portfolio_readiness_report.md. |
