FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY data/README.md data/source_manifest.json ./data/
COPY notebooks/README.md notebooks/01_portfolio_walkthrough.ipynb ./notebooks/
COPY sql ./sql
COPY src ./src
COPY streamlit_app ./streamlit_app

RUN python -m pip install --upgrade pip && pip install -e .

EXPOSE 8000 8501

CMD ["uvicorn", "urban_commerce.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
