#!/usr/bin/env bash
# scripts/run_pipeline.sh
# Execute this daily or via cron to close the feedback loop

set -e

echo "🎵 Running Bollywood Buzz Tracker full pipeline"

# 1. Backfill sentiment scores for recent live inputs
echo "⌛ Running NLP Sentiment Backfill..."
source venv/bin/activate
python nlp/sentiment_music.py
python nlp/sentiment_live_buzz.py

# 2. Generate updated Gold tables including the rolling windows and live data
echo "⌛ Aggregating Gold tables..."
python processing/silver_to_gold/tweets_metrics.py

# 3. Retrain predictor dynamically with actual growth/velocity
echo "⌛ Retraining chart predictor..."
python models/chart_predictor.py

echo "✅ Pipeline loop complete and model retrained!"
