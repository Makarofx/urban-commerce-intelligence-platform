from pathlib import Path

from fastapi.testclient import TestClient

from urban_commerce.config import ProjectPaths
from urban_commerce.exports.bi import export_bi_tables
from urban_commerce.ingestion.warehouse import build_warehouse
from urban_commerce.models.experiment import evaluate_experiment
from urban_commerce.models.forecasting import train_forecast_models
from urban_commerce.models.growth import train_growth_model
from urban_commerce.models.location import score_locations
from urban_commerce.monitoring.metrics import refresh_monitoring_metrics
from urban_commerce.reports.business_summary import generate_business_summary
from urban_commerce.utils.duckdb import connect

FIXTURE_RAW = Path(__file__).parent / "fixtures" / "raw"


def test_full_fixture_pipeline_and_api(tmp_path, monkeypatch):
    db_path = tmp_path / "urban_commerce.duckdb"
    report_dir = tmp_path / "reports"
    model_dir = tmp_path / "models"

    build_warehouse(
        raw_root=FIXTURE_RAW,
        db_path=db_path,
        report_dir=report_dir,
        m5_item_limit=3,
    )
    forecast = train_forecast_models(
        db_path=db_path,
        model_dir=model_dir,
        horizon=7,
        max_series=3,
    )
    growth = train_growth_model(db_path=db_path, model_dir=model_dir, holdout_days=90)
    experiment = evaluate_experiment(db_path=db_path, report_dir=report_dir)
    location = score_locations(db_path=db_path, model_dir=model_dir, top_n=3)
    monitoring = refresh_monitoring_metrics(db_path=db_path)
    bi_export = export_bi_tables(db_path=db_path, export_dir=tmp_path / "exports")
    business_summary = generate_business_summary(
        paths=ProjectPaths(
            raw_root=FIXTURE_RAW,
            processed_dir=tmp_path,
            export_dir=tmp_path / "exports",
            report_dir=report_dir,
            model_dir=model_dir,
            db_path=db_path,
        )
    )

    assert forecast.forecast_rows == 21
    assert growth.scored_customers > 0
    assert experiment.decision in {"ship", "do not ship", "inconclusive"}
    assert location.scored_locations == 3
    assert monitoring.metric_rows > 0
    assert bi_export.files_written >= 5
    assert bi_export.manifest_path.exists()
    assert (bi_export.export_dir / "model_forecast_output.csv").exists()
    assert (bi_export.export_dir / "model_growth_feature_importance.csv").exists()
    assert business_summary.report_path.exists()
    business_summary_text = business_summary.report_path.read_text(encoding="utf-8")
    assert "Business Summary Report" in business_summary_text
    assert "Growth feature drivers" in business_summary_text

    import urban_commerce.api.main as api_main

    monkeypatch.setattr(api_main, "DB_PATH", db_path)
    monkeypatch.setattr(api_main, "MODEL_DIR", model_dir)
    client = TestClient(api_main.app)

    con = connect(db_path)
    try:
        forecast_row = con.execute(
            """
            select item_id, store_id, forecast_date
            from model_forecast_output
            limit 1
            """
        ).fetchone()
        churn_customer = con.execute(
            """
            select customer_id
            from model_churn_scores
            limit 1
            """
        ).fetchone()[0]
        growth_importance_count = con.execute(
            """
            select count(*)
            from model_growth_feature_importance
            """
        ).fetchone()[0]
        drift_metric_count = con.execute(
            """
            select count(*)
            from model_monitoring_metrics
            where metric_name like 'feature_drift_%'
            """
        ).fetchone()[0]
        location_row = con.execute(
            """
            select neighbourhood, avg_latitude, avg_longitude
            from model_location_scores
            order by rank
            limit 1
            """
        ).fetchone()
    finally:
        con.close()

    assert growth_importance_count >= 5
    assert drift_metric_count > 0
    location_name = location_row[0]

    health_response = client.get("/health")
    assert health_response.status_code == 200
    assert health_response.json()["db_exists"] is True

    demand_response = client.post(
        "/predict/demand",
        json={
            "item_id": forecast_row[0],
            "store_id": forecast_row[1],
            "date": str(forecast_row[2]),
        },
    )
    assert demand_response.status_code == 200
    assert demand_response.json()["forecast_demand"] >= 0
    assert demand_response.json()["prediction_source"] == "model_forecast_output"

    feature_fallback_response = client.post(
        "/predict/demand",
        json={
            "item_id": "UNKNOWN_ITEM",
            "store_id": "UNKNOWN_STORE",
            "date": "2016-03-01",
            "lag_1": 10,
            "lag_7": 12,
            "rolling_mean_7": 11,
            "sell_price": 4.5,
        },
    )
    assert feature_fallback_response.status_code == 200
    assert feature_fallback_response.json()["forecast_demand"] >= 0
    assert feature_fallback_response.json()["prediction_source"] in {
        "model_artifact",
        "api_feature_heuristic",
    }
    assert feature_fallback_response.json()["matched_forecast_date"] is None

    churn_response = client.post("/predict/churn", json={"customer_id": churn_customer})
    assert churn_response.status_code == 200
    assert 0 <= churn_response.json()["churn_probability"] <= 1
    assert churn_response.json()["prediction_source"] == "model_churn_scores"

    churn_feature_response = client.post(
        "/predict/churn",
        json={
            "recency_days": 45,
            "tenure_days": 120,
            "order_count": 3,
            "monetary_value": 450,
            "avg_order_value": 150,
        },
    )
    assert churn_feature_response.status_code == 200
    assert 0 <= churn_feature_response.json()["churn_probability"] <= 1
    assert churn_feature_response.json()["prediction_source"] in {
        "model_artifact",
        "api_rfm_heuristic",
    }
    assert churn_feature_response.json()["lifecycle_segment"] == "repeat_active"

    location_response = client.post("/score/location", json={"neighbourhood": location_name})
    assert location_response.status_code == 200
    assert location_response.json()["rank"] == 1
    assert location_response.json()["match_method"] == "neighbourhood_exact"

    location_coordinate_response = client.post(
        "/score/location",
        json={"latitude": location_row[1], "longitude": location_row[2]},
    )
    assert location_coordinate_response.status_code == 200
    assert location_coordinate_response.json()["rank"] == 1
    assert location_coordinate_response.json()["match_method"] == "nearest_coordinates"
    assert location_coordinate_response.json()["distance_km"] <= 0.01

    invalid_coordinate_response = client.post(
        "/score/location",
        json={"latitude": 95, "longitude": location_row[2]},
    )
    assert invalid_coordinate_response.status_code == 422

    metrics_response = client.get("/metrics/model")
    assert metrics_response.status_code == 200
    metrics_payload = metrics_response.json()
    assert metrics_payload["metrics"]
    assert metrics_payload["model_metrics"]
    assert metrics_payload["data_quality_metrics"]
    assert metrics_payload["summary"]["model_metric_count"] > 0
    assert metrics_payload["summary"]["data_quality_metric_count"] > 0
    assert any(
        metric["metric_name"] == "missing_value_rate"
        for metric in metrics_payload["data_quality_metrics"]
    )
