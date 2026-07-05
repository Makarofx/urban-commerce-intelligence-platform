from pathlib import Path


def test_github_actions_runs_lint_and_tests():
    workflow = Path(".github/workflows/tests.yml").read_text(encoding="utf-8")

    assert "python -m ruff check ." in workflow
    assert "python -m pytest" in workflow
    assert 'python-version: "3.11"' in workflow


def test_python_target_is_documented_consistently():
    readme = Path("README.md").read_text(encoding="utf-8")
    plan = Path("IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")
    dockerfile = Path("Dockerfile").read_text(encoding="utf-8")
    workflow = Path(".github/workflows/tests.yml").read_text(encoding="utf-8")
    pyproject = Path("pyproject.toml").read_text(encoding="utf-8")

    assert "Use Python 3.11 for the portfolio environment" in readme
    assert "py -3.11 -m venv .venv" in readme
    assert "Python 3.11 is the portfolio target" in plan
    assert "Standardize final portfolio environment" not in plan
    assert "FROM python:3.11-slim" in dockerfile
    assert 'python-version: "3.11"' in workflow
    assert 'requires-python = ">=3.11,<3.13"' in pyproject


def test_docker_artifacts_define_api_and_dashboard_runtime():
    dockerfile = Path("Dockerfile").read_text(encoding="utf-8")
    compose = Path("docker-compose.yml").read_text(encoding="utf-8")
    dockerignore = Path(".dockerignore").read_text(encoding="utf-8")

    assert "EXPOSE 8000 8501" in dockerfile
    assert "COPY data/README.md data/source_manifest.json ./data/" in dockerfile
    assert "COPY sql ./sql" in dockerfile
    assert (
        "COPY notebooks/README.md notebooks/01_portfolio_walkthrough.ipynb ./notebooks/"
        in dockerfile
    )
    assert "urban_commerce.api.main:app" in compose
    assert "streamlit run streamlit_app/app.py" in compose
    assert "http://127.0.0.1:8000/health" in compose
    assert "http://127.0.0.1:8501/_stcore/health" in compose
    assert "data/raw/**" in dockerignore
    assert "data/processed/**" in dockerignore
    assert "models/**" in dockerignore


def test_demo_outputs_are_ignored():
    gitignore = Path(".gitignore").read_text(encoding="utf-8")

    assert "reports/demo/" in gitignore


def test_finalization_script_documents_portfolio_workflow():
    script = Path("scripts/finalize_portfolio.ps1").read_text(encoding="utf-8")
    readme = Path("README.md").read_text(encoding="utf-8")
    plan = Path("IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")

    assert "write-data-checklist" in script
    assert "validate-raw-data" in script
    assert "run-pipeline" in script
    assert "--m5-item-limit" in script
    assert "write-business-report" in script
    assert "write-business-metrics" in script
    assert "audit-readiness" in script
    assert "CheckRuntimeUrls" in script
    assert "CheckDockerRuntime" in script
    assert ".\\scripts\\finalize_portfolio.ps1" in readme
    assert ".\\scripts\\finalize_portfolio.ps1 -CheckRuntimeUrls -CheckDockerRuntime" in plan
