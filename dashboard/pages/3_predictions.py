"""Page 3: Predictive chart — artists to watch this week."""
import streamlit as st
from models.chart_predictor import predict
from dashboard.components.data_loader import load_gold_table

st.title("🔮 Artists to Watch This Week")
st.markdown("Predicted chart rank based on tweet velocity + audio features.")

df = load_gold_table("artist_daily_buzz")

if df is not None and not df.empty:
    # TODO: join with audio features from Spotify Gold table
    # preds = predict(df)
    st.info("Connect chart_predictor.predict() here once audio features are in Gold.")
else:
    st.warning("Run models/chart_predictor.py train first.")