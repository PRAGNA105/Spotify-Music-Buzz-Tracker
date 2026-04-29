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
4. `python ingestion/batch/combine_twitter_artists.py`
5. `python nlp/sentiment_music.py`
6. `python processing/silver_to_gold/tweets_metrics.py`
7. `streamlit run dashboard/app.py`

For live streaming, run `python infra/kafka/consumer_to_bronze.py` and one producer such as
`python infra/kafka/reddit_producer_no_auth.py` in separate terminals after step 2.

## Active vs legacy paths

- The active default pipeline is the music trends flow (`twitter_music` + Spotify + Gold dashboard tables).
- The older Bollywood/movie cleaning scripts are still available for reference, but they are not the default dashboard setup.
