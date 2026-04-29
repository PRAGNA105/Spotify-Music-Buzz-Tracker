# 🎵 Spotify Music Trends + Twitter Buzz Tracker

> Track which artists are going viral on Twitter-style CSV replay and Reddit buzz, and whether that drives Spotify streams.
> Predict chart toppers and analyse genre shifts over time.

## 🎯 Project Goal

Correlate Twitter CSV and Reddit social buzz with Spotify streaming performance across artists like
Taylor Swift, Ed Sheeran, Rihanna, and Justin Bieber. Build a full data engineering
pipeline from local CSV/public API data to an interactive live dashboard.

## 🏗️ Architecture
Artist Twitter CSVs / Reddit live buzz ──┐
Spotify CSVs ────────────────────────────┼──► Bronze ──► Silver ──► Gold ──► Dashboard
Twitter CSV replay stream ───────────────┘                           ↑
                                                        HuggingFace NLP
                                                        (sentiment analysis)

## 📊 What the Dashboard Shows

### Descriptive
- Top 10 trending tracks by stream count + tweet volume
- Most mentioned artists on Twitter (leaderboard)
- Genre popularity breakdown (Pop, Hip-Hop, K-Pop, Indie)
- Audio feature radar chart per track (energy, danceability, valence, tempo)
- Tweet volume timeline per artist

### Diagnostic
- Why is this song trending? Correlate tweet spikes with events
- Do high-energy songs get more positive tweets than slow songs?
- Identify "buzz without streams" — artists talked about but not yet charting

### Predictive
- Predict next week's top 5 trending artists using tweet velocity + stream growth
- Predict a song's peak chart position from audio features + early Twitter buzz
- Forecast which genre will dominate next month

### Prescriptive
- Artists with rising Twitter buzz but low streams — invest attention here now
- Best day/time to release a song for maximum Twitter engagement
- Recommend audio feature targets for breaking into a specific market
- Alert: "This artist is going viral — 3x tweet spike in last 2 hours"

### Sentiment Analysis
- Twitter sentiment per artist (positive / neutral / negative)
- Sentiment trend over time — does hype build or crash after album drops?
- Detect controversy spikes (sudden negative sentiment surge)

## 🛠️ Tech Stack

| Layer | Tool |
|---|---|
| Streaming | Apache Kafka (Docker) |
| Storage | Delta Lake (parquet) |
| Processing | Pandas + PyArrow |
| NLP | HuggingFace Transformers (twitter-roberta) |
| ML | XGBoost, scikit-learn, Prophet |
| Dashboard | Streamlit + Plotly |
| APIs / Data | Arctic Shift Reddit, Kaggle, local Twitter CSV replay |

## 👥 Team Modules

| Module | Description | Owner | Status |
|---|---|---|---|
| `infra/kafka/` | Kafka + Docker setup | — | ✅ done |
| `ingestion/batch/` | Kaggle CSV ingestion | — | ✅ done |
| `ingestion/streaming/` | Twitter CSV replay + Reddit stream producers | — | 🔄 in progress |
| `processing/` | Bronze → Silver → Gold | — | ✅ done |
| `nlp/` | Sentiment pipeline | — | ✅ done |
| `models/` | Chart rank predictor | — | ⬜ todo |
| `dashboard/` | Streamlit dashboard | — | 🔄 in progress |

## 🚀 Quick Start

# 1. Clone the repo
git clone <repo-url>
cd spotify-buzz-tracker

# 2. Set up Python environment
python -m venv venv
source venv/bin/activate      # Mac/Linux
venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy env file and fill in any optional keys
cp .env.example .env

# 5. Start Kafka
cd infra/kafka && docker-compose up -d
cd ../..

# 6. Create Kafka topics
python infra/kafka/topics.py

# 7. Run batch ingestion
python ingestion/batch/ingest_kaggle.py
python ingestion/batch/combine_twitter_artists.py

# 8. Run sentiment analysis (~20 mins)
python nlp/sentiment_music.py
python nlp/sentiment_live_buzz.py   # optional when live Reddit/CSV replay data is present

# 9. Build Gold tables
python processing/silver_to_gold/tweets_metrics.py

# 10. Launch dashboard
streamlit run dashboard/app.py

# Optional: start live buzz ingestion in separate terminals
python infra/kafka/consumer_to_bronze.py
python infra/kafka/reddit_producer_no_auth.py
python ingestion/streaming/twitter_producer.py
python scripts/live_gold_refresh.py


## 📁 Folder Structure
spotify-buzz-tracker/
├── infra/kafka/               ← Docker Compose + topic setup
├── ingestion/
│   ├── batch/                 ← Kaggle CSV ingestion + artist tweet combine
│   └── streaming/             ← Twitter CSV replay producer
├── processing/
│   ├── bronze_to_silver/      ← Cleaning + deduplication
│   └── silver_to_gold/        ← Aggregation for dashboard
├── nlp/                       ← HuggingFace sentiment pipeline
├── models/                    ← ML chart rank predictor
├── dashboard/
│   ├── pages/                 ← Streamlit pages
│   └── components/            ← Shared utilities
├── tests/                     ← Unit + integration tests
├── docs/                      ← Contributing guide
└── .github/                   ← CI/CD workflows

## 🌿 Branching Convention
main         ← stable, protected
dev          ← integration branch
feature/<n>  ← your feature branch

## 📝 Commit Format
feat(dashboard): add audio feature radar chart
fix(nlp): handle empty tweets in sentiment pipeline
docs(readme): update quick start steps

## 🔑 API Keys Required

| Service | Where to get it |
|---|---|
| Twitter CSV replay | No API key required; uses `data/raw/twitter_music/*.csv` |
| Kaggle | kaggle.com → Settings → API |

## 📦 Datasets Used

| Dataset | Source | Rows |
|---|---|---|
| Spotify Top Songs 2023 | Kaggle | 953 tracks |
| Taylor Swift tweets | Kaggle | 756 tweets |
| Justin Bieber tweets | Kaggle | 17,975 tweets |
| Rihanna tweets | Kaggle | 9,540 tweets |
| Ed Sheeran tweets | Kaggle | 21,233 tweets |
| **Total tweets** | | **49,504** |

## Gold Tables Built

artist_buzz        —    4 rows (one per artist)
trending_tracks    —   20 rows (top Spotify tracks)
buzz_vs_streams    —    4 rows (Twitter vs Spotify correlation)
audio_sentiment    —  953 rows (all tracks with sentiment)
daily_artist_buzz  — 6,381 rows (daily tweet counts)
genre_breakdown    —    9 rows (genre stats)
artist_forecast_panel — artist-day temporal ML training panel with future buzz targets

## Current Default Flow

The active pipeline in this repository is the music trends flow:

- `data/raw/twitter_music/*.csv` → [ingestion/batch/combine_twitter_artists.py](/Users/tanishka/bollywood-buzz-tracker/ingestion/batch/combine_twitter_artists.py:1)
- `bronze/twitter_music` → [nlp/sentiment_music.py](/Users/tanishka/bollywood-buzz-tracker/nlp/sentiment_music.py:1)
- `silver/twitter_music_sentiment` + `bronze/spotify_charts` → [processing/silver_to_gold/tweets_metrics.py](/Users/tanishka/bollywood-buzz-tracker/processing/silver_to_gold/tweets_metrics.py:1)
- Gold tables → Streamlit dashboard

Legacy Bollywood/movie files remain in the repo as older experiments, but they are not the recommended default dashboard path.

## Live Refresh

When Kafka, the Reddit producer, the Bronze consumer, and `scripts/live_gold_refresh.py` are running together, new Reddit buzz batches can flow into Gold automatically:

- Reddit posts/comments are produced into Kafka topic `music-buzz`
- Kafka consumer lands them into `bronze/live_buzz`
- live refresh worker scores sentiment into `silver/live_buzz_sentiment`
- Gold tables are rebuilt automatically so the dashboard can reflect new live buzz
- the worker also captures forecast snapshots for dashboard tracking and can retrain the temporal model on a schedule

Set `LIVE_REFRESH_SECONDS` in `.env` to control how frequently the worker checks for new Bronze batches.
Set `MODEL_RETRAIN_SECONDS` to control how often the worker retrains `models/chart_predictor.py`.
