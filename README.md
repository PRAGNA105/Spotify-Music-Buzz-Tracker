# 🎵 Spotify Music Trends & Social Buzz Pipeline

> **An Enterprise-Grade Lambda Architecture for Music Analytics**
> Track streaming dominance, analyze semantic tone across social platforms, and forecast future artist attention using Delta Lake, Kafka, and Machine Learning.

---

## 🎯 Executive Summary
The **Spotify Music Buzz Tracker** is a comprehensive data engineering and machine learning pipeline designed to answer a central business question: *How does real-time social conversation correlate with, and predict, passive streaming behavior on Spotify?*

Rather than simply displaying static metrics, this project implements a **Lambda Architecture**—combining historical batch processing with real-time Kafka streaming. It leverages a **Medallion Data Architecture (Bronze ➔ Silver ➔ Gold)** built on Delta Lake to ensure ACID compliance, schema enforcement, and seamless integration with HuggingFace NLP models and predictive Gradient Boosting algorithms.

---

## 🏗️ The Data Pipeline: End-to-End Architecture

The system is engineered into four distinct operational phases:

### 1. Data (Ingestion Layer)
*   **Batch Ingestion (Kaggle):** Historical baseline data containing Spotify track audio features and ~50,000 baseline tweets for top-tier artists (Taylor Swift, Ed Sheeran, Justin Bieber, Rihanna).
*   **Stream Ingestion (Apache Kafka):** A simulated high-throughput message broker designed to ingest continuous API payloads (Reddit Live / Twitter Firehose). Kafka producers push unstructured JSON payloads to the `music-buzz` topic.

### 2. Storage (Medallion Architecture on Delta Lake)
Instead of flat CSVs, the pipeline persists data using the robust **Delta Lake** framework:
*   **🥉 Bronze (Raw):** Immutable append-only tables storing raw JSON Kafka payloads and unprocessed Kaggle CSV dumps.
*   **🥈 Silver (Enriched & Scored):** Cleaned data enhanced with **HuggingFace Transformers (`twitter-roberta`)**. Every social post is scored for semantic tone (Positive, Neutral, Negative).
*   **🥇 Gold (Aggregated):** Highly optimized, star-schema business-level tables designed for sub-second dashboard rendering (e.g., `artist_forecast_panel`, `daily_artist_buzz`).

### 3. Processing (Analytics & Machine Learning)
*   **Descriptive & Diagnostic Processing:** Aggregates sentiment volatility and calculates streaming benchmarks using `pandas` and `pyarrow`.
*   **Predictive Processing:** A **Gradient Boosting Regressor** (`scikit-learn`) trains on lagged temporal features (3-day/7-day rolling windows, sentiment momentum, audio characteristics) to forecast each artist's next 7-day social volume.

### 4. Visualization (Streamlit BI Dashboard)
The visualization layer abandons "vanity metrics" in favor of strict Business Intelligence standards. Every chart strictly adheres to the **T.O.R.A. Framework**:
*   **T (Title):** Insight-driven (e.g., "High-Energy Tracks Generate 30% More Positive Sentiment").
*   **O (Observation):** What the data literally shows.
*   **R (Reason):** The diagnostic explanation for the pattern.
*   **A (Action):** The prescriptive business recommendation (e.g., "Allocate PR spend here").

---

## 📊 Dashboard Modules

1. **Trending Overview:** Market baseline metrics identifying which artists hold raw streaming dominance vs. conversational hype.
2. **Audience Tone (Sentiment):** Stacked polarization metrics and time-series drill-downs to monitor brand safety and toxic engagement.
3. **Diagnostic Analytics:** Scatter plots explicitly correlating Twitter volume against Spotify streams to uncover "undervalued assets" (high buzz, low streams).
4. **Predictive Analytics:** 7-Day machine-learning forecasts and 30-day velocity momentum tracking.
5. **Prescriptive Action Items:** Triage cards for PR risk, optimal weekly release scheduling, and immediate next steps.

---

## 🛠️ Tech Stack

| Operational Layer | Technologies Utilized |
| :--- | :--- |
| **Stream Broker** | Apache Kafka (Containerized via Docker) |
| **Data Lake** | Delta Lake (Parquet-backed ACID storage) |
| **Data Processing** | Python, Pandas, PyArrow |
| **NLP (Sentiment)** | HuggingFace `twitter-roberta` |
| **Machine Learning** | Scikit-Learn (Gradient Boosting Regressor) |
| **Visualization UI** | Streamlit, Plotly Express |

---

## 🚀 Quick Start & Deployment Guide

Follow these steps to deploy the local pipeline without Docker:

### 1. Environment Setup
```bash
git clone <repo-url>
cd Spotify-Music-Buzz-Tracker

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
cp .env.example .env
```

### 2. Ensure Data is Present
Ensure your `data/` directory (containing `data/raw/` and `data/delta_lake/`) is pasted directly into the root folder.

### 3. Run the Processing Pipeline (Bronze ➔ Silver ➔ Gold)
```bash
# Generate the Gold-level aggregation tables
python processing/silver_to_gold/tweets_metrics.py
```

### 4. Train the Predictive Machine Learning Model
```bash
# Train the Gradient Boosting Regressor for the 7-day forecast
python models/chart_predictor.py
```

### 5. Launch the Business Intelligence Dashboard
```bash
streamlit run dashboard/app.py
```
Navigate to `http://localhost:8501` to view the T.O.R.A-driven interactive interface.

---

## 📁 Repository Structure
```text
Spotify-Music-Buzz-Tracker/
├── infra/kafka/               ← Docker Compose & Producer configurations
├── ingestion/                 ← Batch & Streaming ingestion scripts
├── processing/                ← Bronze-to-Silver & Silver-to-Gold ETl logic
├── nlp/                       ← HuggingFace semantic scoring pipelines
├── models/                    ← Machine Learning (Chart Predictor)
├── dashboard/                 
│   ├── pages/                 ← Streamlit UI Pages (T.O.R.A Framework)
│   └── components/            ← Theming and data loading utilities
└── data/                      ← (Not tracked) Delta Lake & Raw storage
```
