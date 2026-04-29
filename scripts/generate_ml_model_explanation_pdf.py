"""Generate a PDF explanation of the live pipeline and ML model."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "ml_model_and_pipeline_explanation.pdf"


class SectionRule(Flowable):
    """A thin accent rule used between report sections."""

    def __init__(self, width: float = 460, color=colors.HexColor("#ff4d6d")):
        super().__init__()
        self.width = width
        self.height = 6
        self.color = color

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(1.1)
        self.canv.line(0, 3, self.width, 3)


def make_styles():
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=29,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#111827"),
            spaceAfter=12,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#4b5563"),
            spaceAfter=18,
        ),
        "h1": ParagraphStyle(
            "Heading1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#111827"),
            spaceBefore=12,
            spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "Heading2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=16,
            textColor=colors.HexColor("#1f2937"),
            spaceBefore=8,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor("#374151"),
            spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=13,
            leftIndent=14,
            firstLineIndent=-9,
            textColor=colors.HexColor("#374151"),
            spaceAfter=4,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["BodyText"],
            fontName="Courier",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#111827"),
            backColor=colors.HexColor("#f3f4f6"),
            borderPadding=5,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=11,
            textColor=colors.HexColor("#6b7280"),
        ),
    }
    return styles


def p(text: str, style: str = "body"):
    return Paragraph(text, STYLES[style])


def bullet(text: str):
    return Paragraph(f"- {text}", STYLES["bullet"])


def add_section(story, title: str):
    story.append(Spacer(1, 6))
    story.append(p(title, "h1"))
    story.append(SectionRule())
    story.append(Spacer(1, 6))


def data_table(rows, widths=None):
    table = Table(rows, colWidths=widths, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("LEADING", (0, 0), (-1, -1), 11),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#374151")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f9fafb")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def build_story():
    story = []

    story.append(p("Spotify Buzz Tracker", "title"))
    story.append(p("Live Pipeline and Machine Learning Model Explanation", "title"))
    story.append(
        p(
            "Prepared for the current local project state on 29 April 2026. "
            "This report explains what was fixed, how live Reddit data flows through the system, "
            "and how the ML model predicts next-week artist buzz.",
            "subtitle",
        )
    )

    add_section(story, "1. What We Did In This Project")
    for item in [
        "Rebuilt the Streamlit dashboard UI with a dark command-center style, stronger headings, and shared chart/table styling across all pages.",
        "Fixed the live Reddit pipeline so data actually flows into the local Delta-style parquet folders used by the dashboard.",
        "Started Kafka, created the music-buzz topic, and ran the no-auth Reddit producer, Kafka consumer, live refresh worker, and Streamlit server.",
        "Updated the Reddit producer because the Arctic Shift API now uses the query parameter instead of q and accepts one subreddit per request.",
        "Aligned live Reddit artists with the dashboard artists: Taylor Swift, Ed Sheeran, Justin Bieber, and Rihanna.",
        "Fixed the Bronze consumer so small batches flush by time interval instead of waiting indefinitely for more messages.",
        "Fixed live refresh imports, startup behavior, and timezone handling so live sentiment, Gold tables, and monitoring tables rebuild correctly.",
        "Verified live data: 523 Reddit rows were scored, 5 Bronze batches were written, and Gold artist counts updated.",
        "Retrained the ML model on the current live-updated Gold data and captured a fresh prediction snapshot for the dashboard.",
    ]:
        story.append(bullet(item))

    story.append(Spacer(1, 8))
    story.append(
        data_table(
            [
                ["Verified Item", "Current Value"],
                ["Bronze live batches", "5 parquet files"],
                ["Live sentiment rows", "523"],
                ["Model training rows", "6,351"],
                ["Model data window", "2009-07-09 to 2026-04-22"],
                ["Last forecast capture", "2026-04-29T18:24:20+00:00"],
                ["Live worker status", "idle, no error"],
            ],
            widths=[2.2 * inch, 3.8 * inch],
        )
    )

    add_section(story, "2. Current Live Data Flow")
    story.append(
        p(
            "The project now has a working live path. Reddit records are fetched, pushed into Kafka, stored as Bronze parquet batches, scored for sentiment, merged with historical sentiment, and rebuilt into Gold tables. The dashboard reads the Gold tables.",
        )
    )
    story.append(
        p(
            "Reddit producer -> Kafka topic music-buzz -> consumer_to_bronze.py -> "
            "data/delta_lake/bronze/live_buzz -> sentiment_live_buzz.py -> "
            "data/delta_lake/silver/live_buzz_sentiment -> tweets_metrics.py -> Gold tables -> dashboard",
            "code",
        )
    )

    add_section(story, "3. What The ML Model Predicts")
    story.append(
        p(
            "The ML model predicts future social buzz, not Spotify streams directly. Its target is future_7d_tweets, which means the expected number of artist buzz posts over the next 7 days. The dashboard then ranks artists by that predicted future buzz volume.",
        )
    )
    for item in [
        "Prediction target: next 7-day tweet/social-post volume for each artist.",
        "Prediction output: predicted_future_7d_tweets.",
        "Ranking output: predicted_buzz_rank, where rank 1 means the strongest predicted next-week buzz.",
        "Not predicted directly: Spotify streams, exact chart position, or sentiment label.",
        "How to read it: it is a momentum signal for who is likely to be talked about most next, not a guarantee.",
    ]:
        story.append(bullet(item))

    story.append(Spacer(1, 8))
    story.append(
        data_table(
            [
                ["Artist", "Predicted Next 7-Day Buzz", "Predicted Rank"],
                ["Taylor Swift", "78.6 posts", "1"],
                ["Justin Bieber", "53.0 posts", "2"],
                ["Rihanna", "23.4 posts", "3"],
                ["Ed Sheeran", "14.9 posts", "4"],
            ],
            widths=[2.2 * inch, 2.2 * inch, 1.4 * inch],
        )
    )

    add_section(story, "4. Which ML Model Is Used")
    story.append(
        p(
            "The model is a HistGradientBoostingRegressor from scikit-learn. It is a gradient boosted decision tree model for regression problems. In simple terms, it builds many small decision trees one after another. Each new tree tries to correct the mistakes made by the previous trees. The final prediction is the combined output of the whole boosted tree ensemble.",
        )
    )
    for item in [
        "Library: scikit-learn.",
        "Model class: HistGradientBoostingRegressor.",
        "Task type: regression.",
        "Model artifact: models/chart_predictor.pkl.",
        "Metrics artifact: models/chart_predictor_metrics.json.",
        "Training entrypoint: python models/chart_predictor.py.",
    ]:
        story.append(bullet(item))

    story.append(p("Why this model fits the project:", "h2"))
    for item in [
        "The data is tabular: each row is one artist on one snapshot date.",
        "The relationship is probably non-linear: momentum, sentiment, engagement, and streams interact in complicated ways.",
        "Gradient boosted trees handle feature interactions without requiring us to manually write every rule.",
        "It works well with medium-sized datasets and mixed feature types such as counts, ratios, sentiment scores, and audio features.",
    ]:
        story.append(bullet(item))

    story.append(PageBreak())

    add_section(story, "5. Step-By-Step: What Happens Inside The ML Model")
    story.append(p("Step 1: Build the training frame", "h2"))
    story.append(
        p(
            "The model starts from Gold tables, especially daily_artist_buzz, buzz_vs_streams, and audio_sentiment. It creates one training row per artist per date. Each row represents what was known at the end of that day.",
        )
    )

    story.append(p("Step 2: Create historical buzz features", "h2"))
    for item in [
        "tweets_sum_3d, tweets_sum_7d, tweets_sum_14d, tweets_sum_28d: how much recent attention the artist has had.",
        "tweets_mean_7d and tweets_mean_28d: average daily buzz over short and longer windows.",
        "tweets_std_7d: volatility of recent buzz.",
        "tweet_momentum_7v28: whether short-term buzz is rising or falling compared with the longer-term baseline.",
    ]:
        story.append(bullet(item))

    story.append(p("Step 3: Create engagement features", "h2"))
    for item in [
        "likes_sum_7d and retweets_sum_7d: recent engagement volume.",
        "likes_per_tweet_7d and retweets_per_tweet_7d: engagement quality per post, not just raw volume.",
    ]:
        story.append(bullet(item))

    story.append(p("Step 4: Create sentiment features", "h2"))
    for item in [
        "sentiment_mean_7d: recent tone of the conversation.",
        "sentiment_mean_28d: longer-term tone.",
        "sentiment_trend_7d: whether recent sentiment is improving or worsening compared with the longer-term baseline.",
    ]:
        story.append(bullet(item))

    story.append(p("Step 5: Add calendar and music context", "h2"))
    for item in [
        "day_of_week_sin and day_of_week_cos: encode weekly patterns without treating Sunday and Monday as far apart.",
        "energy, danceability, valence, and tempo: average audio profile for each artist's tracked songs.",
        "artist_streams_log and artist_avg_streams_per_track_log: streaming scale, compressed with log transforms so very large artists do not dominate too aggressively.",
        "track_count: how much tracked Spotify catalog exists for that artist.",
    ]:
        story.append(bullet(item))

    story.append(p("Step 6: Create the target", "h2"))
    story.append(
        p(
            "For each artist-day row, the target is calculated by looking ahead and summing the artist's tweet/social buzz count over the next 7 days. That becomes future_7d_tweets. This is what the model learns to predict.",
        )
    )

    story.append(p("Step 7: Train and evaluate with time order", "h2"))
    for item in [
        "The model uses a time-based split, so older dates train the model and later dates test it.",
        "This is important because time-series style forecasting should not randomly mix future rows into training.",
        "After evaluation, the final saved model is trained on all available rows so it can use the full history for current forecasts.",
    ]:
        story.append(bullet(item))

    story.append(p("Step 8: Predict the next window", "h2"))
    story.append(
        p(
            "forecast_next_window() loads the saved model, finds the latest available feature row for each artist, predicts future_7d_tweets, computes predicted_buzz_rank, and returns the sorted forecast table used by the dashboard.",
        )
    )

    add_section(story, "6. Current Model Evaluation")
    story.append(
        p(
            "The model was retrained after live Reddit data was added. These are the current verified metrics from models/chart_predictor_metrics.json.",
        )
    )
    story.append(
        data_table(
            [
                ["Metric", "Value", "Meaning"],
                ["RMSE", "15.39", "Typical error size with larger mistakes penalized more heavily."],
                ["MAE", "9.54", "Average absolute error in predicted next-7-day buzz volume."],
                ["Rank MAE", "0.096", "Average ranking error; lower means artist ordering is close to actual order."],
                ["Train rows", "6,351", "Artist-day rows available after feature engineering."],
                ["Artists", "4", "Taylor Swift, Ed Sheeran, Justin Bieber, Rihanna."],
                ["Holdout rows", "1,038", "Rows used for the latest time-based holdout evaluation."],
            ],
            widths=[1.25 * inch, 1.0 * inch, 3.8 * inch],
        )
    )

    story.append(p("Top feature signals from the latest evaluation:", "h2"))
    for item in [
        "retweets_per_tweet_7d",
        "tweets_sum_14d",
        "sentiment_mean_28d",
        "tweets_std_7d",
        "likes_sum_7d",
        "sentiment_mean_7d",
        "tweets_sum_3d",
        "tweets_sum_28d",
        "tweets_sum_7d",
        "tweet_momentum_7v28",
    ]:
        story.append(bullet(item))

    add_section(story, "7. How The Dashboard Uses The Model")
    for item in [
        "The predictions page imports forecast_next_window() from models/chart_predictor.py.",
        "forecast_next_window() loads models/chart_predictor.pkl from disk.",
        "The latest feature row for each artist is passed to the model.",
        "The model outputs predicted_future_7d_tweets.",
        "Artists are ranked by predicted_future_7d_tweets.",
        "capture_prediction_snapshot() stores the forecast in data/delta_lake/monitoring/prediction_history/data.parquet.",
        "Monitoring Gold tables track model performance, drift, and feature importance over time.",
    ]:
        story.append(bullet(item))

    add_section(story, "8. Important Limitations")
    for item in [
        "The model currently covers only four dashboard artists, so it is useful for this project scope but not a universal music market model.",
        "The target is social buzz volume, not Spotify streams. Streaming impact is shown elsewhere in the dashboard but is not the direct prediction target.",
        "Recent live data comes from Reddit, while much of the historical training data is Twitter-style data. That source mix is useful but not perfectly identical.",
        "The forecast should be interpreted as a planning signal: who may deserve attention next, not a promise of exact future counts.",
        "More artists, more recent live history, and more event metadata would make the model more robust.",
    ]:
        story.append(bullet(item))

    add_section(story, "9. Key Files")
    story.append(
        data_table(
            [
                ["File", "Purpose"],
                ["models/chart_predictor.py", "Builds features, trains the model, saves artifacts, and produces forecasts."],
                ["models/chart_predictor.pkl", "Saved trained scikit-learn model bundle."],
                ["models/chart_predictor_metrics.json", "Current training and evaluation metrics."],
                ["processing/silver_to_gold/tweets_metrics.py", "Builds dashboard Gold tables and forecast panel."],
                ["scripts/live_gold_refresh.py", "Processes live batches, refreshes sentiment and Gold tables, captures forecast snapshots."],
                ["infra/kafka/reddit_producer_no_auth.py", "Pulls public Reddit posts and publishes them to Kafka."],
                ["infra/kafka/consumer_to_bronze.py", "Consumes Kafka records and writes Bronze live parquet batches."],
                ["dashboard/pages/5_predictions.py", "Displays predictions, model monitoring, and forecast tracking."],
            ],
            widths=[2.35 * inch, 3.65 * inch],
        )
    )

    add_section(story, "10. Simple Summary")
    story.append(
        p(
            "Yes, the project is using an ML model and predicting. It predicts which tracked artist is likely to receive the most social buzz over the next 7 days. The model is a scikit-learn HistGradientBoostingRegressor trained on artist-day history, rolling buzz features, engagement, sentiment, audio traits, and streaming scale. The latest verified forecast ranks Taylor Swift first, followed by Justin Bieber, Rihanna, and Ed Sheeran.",
        )
    )

    story.append(Spacer(1, 12))
    story.append(
        p(
            "Generated file: docs/ml_model_and_pipeline_explanation.pdf",
            "small",
        )
    )
    return story


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawRightString(A4[0] - 0.65 * inch, 0.45 * inch, f"Page {doc.page}")
    canvas.restoreState()


if __name__ == "__main__":
    STYLES = make_styles()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="Spotify Buzz Tracker ML Model Explanation",
        author="Codex",
    )
    doc.build(build_story(), onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(OUTPUT)
