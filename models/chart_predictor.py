''' XGBoost predicts next weeks chart rank '''"""
Predict next week's chart rank for artists.

Features (from Gold layer):
  tweet_velocity_7d  — average tweets/hour over the past 7 days
  stream_growth_7d   — % growth in streams
  avg_sentiment      — average sentiment score
  energy             — Spotify audio feature (0–1)
  danceability       — Spotify audio feature (0–1)
  valence            — Spotify audio feature: musical positivity (0–1)
  tempo              — BPM

Target: chart_rank_next_week (lower = better charted)
"""
import pandas as pd
import xgboost as xgb
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error
from loguru import logger

MODEL_PATH = "./models/chart_predictor.pkl"

FEATURE_COLS = [
    "tweet_velocity_7d",
    "stream_growth_7d",
    "avg_sentiment",
    "energy",
    "danceability",
    "valence",
    "tempo",
]
TARGET = "chart_rank_next_week"


def train(df: pd.DataFrame):
    """Train the model. df must contain FEATURE_COLS + TARGET."""
    X = df[FEATURE_COLS].fillna(0)
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = xgb.XGBRegressor(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=5,
        random_state=42,
    )
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

    mae = mean_absolute_error(y_test, model.predict(X_test))
    logger.success(f"Model trained — MAE: {mae:.2f} rank positions")

    joblib.dump(model, MODEL_PATH)
    logger.info(f"Saved to {MODEL_PATH}")
    return model


def predict(df: pd.DataFrame):
    """Load saved model and predict chart ranks."""
    model = joblib.load(MODEL_PATH)
    return model.predict(df[FEATURE_COLS].fillna(0))