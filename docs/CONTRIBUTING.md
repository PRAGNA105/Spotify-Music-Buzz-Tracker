# Contributing

## Branching
- `feature/<your-module>` e.g. `feature/nlp-sentiment`
- `fix/<what>` for bug fixes
- Always branch off `dev`, never off `main`

## Pull Request checklist
- [ ] Tests pass locally (`pytest tests/`)
- [ ] No secrets committed (only `.env.example`, never `.env`)
- [ ] Docstring added/updated in your module

## Pipeline execution order
Run these in order when setting up from scratch:

1. `cd infra/kafka && docker-compose up -d`
2. `python infra/kafka/topics.py`
3. `python ingestion/batch/ingest_kaggle.py`
4. `python processing/bronze_to_silver/tweets_cleaner.py`
5. `python nlp/sentiment_pipeline.py`
6. `python processing/silver_to_gold/tweet_metrics.py`
7. `python models/chart_predictor.py`   ← train once
8. `streamlit run dashboard/app.py`

For live streaming, run `ingestion/streaming/twitter_producer.py` in a separate terminal after step 2.