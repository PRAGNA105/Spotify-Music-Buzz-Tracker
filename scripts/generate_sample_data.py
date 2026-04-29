"""
Generate realistic sample data for the Spotify Buzz Tracker pipeline.
Creates CSV files matching the exact schemas expected by the ingestion scripts.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import random

np.random.seed(42)

# --- 1. Spotify 2023 data (spotify-2023.csv) ---
ARTISTS = [
    "Taylor Swift", "Ed Sheeran", "Justin Bieber", "Rihanna",
    "The Weeknd", "BTS", "Bad Bunny", "Harry Styles",
    "SZA", "Drake", "Kendrick Lamar", "Doja Cat",
    "Billie Eilish", "Olivia Rodrigo", "Morgan Wallen",
    "Arctic Monkeys", "Eminem", "NewJeans", "Karol G", "Feid",
]

TRACKS = {
    "Taylor Swift": ["Anti-Hero", "Lavender Haze", "Karma", "Cruel Summer", "Shake It Off"],
    "Ed Sheeran": ["Shape of You", "Perfect", "Shivers", "Bad Habits", "Thinking Out Loud"],
    "Justin Bieber": ["Stay", "Peaches", "Ghost", "Baby", "Sorry"],
    "Rihanna": ["Umbrella", "Diamonds", "We Found Love", "Work", "Don't Stop the Music"],
    "The Weeknd": ["Blinding Lights", "Starboy", "Save Your Tears", "Die For You", "The Hills"],
    "BTS": ["Dynamite", "Butter", "Boy With Luv", "Spring Day", "Fake Love"],
    "Bad Bunny": ["Titi Me Pregunto", "Me Porto Bonito", "Ojitos Lindos", "Dakiti", "Yonaguni"],
    "Harry Styles": ["As It Was", "Watermelon Sugar", "Adore You", "Late Night Talking", "Matilda"],
    "SZA": ["Kill Bill", "Shirt", "Snooze", "Good Days", "Kiss Me More"],
    "Drake": ["One Dance", "God's Plan", "Hotline Bling", "In My Feelings", "Nice For What"],
    "Kendrick Lamar": ["HUMBLE.", "DNA.", "Swimming Pools", "Money Trees", "All The Stars"],
    "Doja Cat": ["Say So", "Kiss Me More", "Need to Know", "Woman", "Paint The Town Red"],
    "Billie Eilish": ["bad guy", "Happier Than Ever", "Lovely", "Therefore I Am", "Ocean Eyes"],
    "Olivia Rodrigo": ["drivers license", "good 4 u", "vampire", "deja vu", "brutal"],
    "Morgan Wallen": ["Last Night", "You Proof", "Thought You Should Know", "Whiskey Glasses", "Wasted On You"],
    "Arctic Monkeys": ["Do I Wanna Know?", "505", "R U Mine?", "Why'd You Only Call Me When You're High?", "Arabella"],
    "Eminem": ["Lose Yourself", "Love The Way You Lie", "Without Me", "Mockingbird", "Stan"],
    "NewJeans": ["Ditto", "Hype Boy", "OMG", "Super Shy", "Attention"],
    "Karol G": ["TQG", "Provenza", "BICHOTA", "Tusa", "Mamiii"],
    "Feid": ["Normal", "Feliz Cumpleaños Ferxxo", "Pantysito", "Porfa", "REMIX"],
}

spotify_rows = []
for artist, tracks in TRACKS.items():
    for track in tracks:
        spotify_rows.append({
            "track_name": track,
            "artist(s)_name": artist,
            "artist_count": random.randint(1, 3),
            "released_year": random.randint(2018, 2023),
            "released_month": random.randint(1, 12),
            "released_day": random.randint(1, 28),
            "in_spotify_playlists": random.randint(500, 50000),
            "in_spotify_charts": random.randint(0, 100),
            "streams": str(random.randint(100_000_000, 3_500_000_000)),
            "in_apple_playlists": random.randint(10, 1000),
            "in_apple_charts": random.randint(0, 200),
            "in_deezer_playlists": random.randint(10, 5000),
            "in_deezer_charts": random.randint(0, 50),
            "in_shazam_charts": random.randint(0, 1000),
            "bpm": random.randint(80, 180),
            "key": random.choice(["C", "C#", "D", "E", "F", "G", "A", "B"]),
            "mode": random.choice(["Major", "Minor"]),
            "danceability_%": random.randint(30, 95),
            "valence_%": random.randint(10, 95),
            "energy_%": random.randint(20, 98),
            "acousticness_%": random.randint(1, 80),
            "instrumentalness_%": random.randint(0, 30),
            "liveness_%": random.randint(5, 40),
            "speechiness_%": random.randint(2, 50),
        })

# Add more tracks for other artists to reach ~953
extra_artists = ["Ariana Grande", "Post Malone", "Travis Scott", "Miley Cyrus",
                 "Selena Gomez", "Imagine Dragons", "Coldplay", "Dua Lipa",
                 "Sam Smith", "Lizzo", "Lana Del Rey", "Metro Boomin"]
for artist in extra_artists:
    for i in range(random.randint(5, 10)):
        spotify_rows.append({
            "track_name": f"Track {i+1} by {artist}",
            "artist(s)_name": artist,
            "artist_count": random.randint(1, 3),
            "released_year": random.randint(2018, 2023),
            "released_month": random.randint(1, 12),
            "released_day": random.randint(1, 28),
            "in_spotify_playlists": random.randint(500, 50000),
            "in_spotify_charts": random.randint(0, 100),
            "streams": str(random.randint(50_000_000, 2_000_000_000)),
            "in_apple_playlists": random.randint(10, 1000),
            "in_apple_charts": random.randint(0, 200),
            "in_deezer_playlists": random.randint(10, 5000),
            "in_deezer_charts": random.randint(0, 50),
            "in_shazam_charts": random.randint(0, 1000),
            "bpm": random.randint(80, 180),
            "key": random.choice(["C", "C#", "D", "E", "F", "G", "A", "B"]),
            "mode": random.choice(["Major", "Minor"]),
            "danceability_%": random.randint(30, 95),
            "valence_%": random.randint(10, 95),
            "energy_%": random.randint(20, 98),
            "acousticness_%": random.randint(1, 80),
            "instrumentalness_%": random.randint(0, 30),
            "liveness_%": random.randint(5, 40),
            "speechiness_%": random.randint(2, 50),
        })

spotify_df = pd.DataFrame(spotify_rows)

# --- 2. Bollywood Twitter data (twitter_kabir_singh_bollywood_movie.csv) ---
# The tweets_cleaner expects columns: text, time (ms), author
tweet_templates = [
    "Just watched {movie}, absolutely loved it! 🎬",
    "{movie} is the best Bollywood movie of the year!",
    "Can't stop thinking about {movie}. What a masterpiece!",
    "Disappointing performance in {movie}. Expected better.",
    "{movie} has amazing music and stunning cinematography!",
    "Box office hit! {movie} crosses 100 crore mark 🔥",
    "The soundtrack of {movie} is on repeat all day 🎵",
    "{movie} review: Must watch for every Bollywood fan!",
    "Not a fan of {movie}, the plot was too predictable.",
    "Shahid Kapoor killed it in {movie}! What acting! 🌟",
    "Going to watch {movie} again this weekend! Love it!",
    "{movie} is overrated, change my mind.",
    "The dance sequences in {movie} are incredible 💃",
    "{movie} broke all records at the box office today!",
    "Mixed feelings about {movie}. Some scenes were great, some not.",
]

movies = ["Kabir Singh", "RRR", "Pathaan", "Jawan", "Animal",
          "Brahmastra", "Gangubai Kathiawadi", "Rocky Aur Rani"]

twitter_buzz_rows = []
dates = pd.date_range("2022-01-01", "2023-12-31", freq="h")
for i in range(800):
    movie = random.choice(movies)
    twitter_buzz_rows.append({
        "id": float(i + 1000000000),
        "text": random.choice(tweet_templates).format(movie=movie),
        "time": int(random.choice(dates).timestamp() * 1000),
        "author": f"user_{random.randint(1000, 9999)}",
        "likes": random.randint(0, 500),
        "retweets": random.randint(0, 200),
    })

twitter_buzz_df = pd.DataFrame(twitter_buzz_rows)

# --- 3. Artist Twitter data (per-artist CSVs) ---
artist_tweet_templates = {
    "Taylor Swift": [
        "OMG @TaylorSwift13 new album is EVERYTHING! 🎵",
        "Taylor Swift concert was the best night of my life!",
        "Anti-Hero is stuck in my head all day @TaylorSwift13",
        "The Eras Tour is absolutely magical! ✨",
        "Taylor Swift's songwriting is unmatched. Period.",
        "Midnights is album of the year, no debate!",
        "Just got tickets to the Eras Tour! I'm screaming!!! 😭",
        "Cruel Summer finally getting the recognition it deserves",
    ],
    "Justin Bieber": [
        "Justin Bieber's new track is fire 🔥 @justinbieber",
        "Stay by @justinbieber is SUCH a vibe",
        "Missing Justin's live performances so much 😢",
        "Peaches is the summer anthem we needed!",
        "Justin Bieber proved everyone wrong with this album",
        "Ghost by @justinbieber makes me cry every time",
        "Baby was the beginning of a legend 👑",
        "Hope Justin drops new music soon!",
    ],
    "Rihanna": [
        "Rihanna at the Super Bowl was ICONIC 🌟",
        "We need new Rihanna music ASAP! @Rihanna",
        "Umbrella is still one of the greatest songs ever",
        "Rihanna's fashion line is taking over the world 💅",
        "Work by Rihanna is my workout anthem 💪",
        "The queen is back! Rihanna performing again!",
        "Diamonds will forever be a masterpiece ✨",
        "Rihanna's impact on music is immeasurable",
    ],
    "Ed Sheeran": [
        "Shape of You is STILL the most played song ever @edsheeran",
        "Ed Sheeran's acoustic performances give me chills",
        "Perfect is the wedding song of the decade 💕",
        "Bad Habits era Ed Sheeran hits different",
        "Ed Sheeran just casually drops another hit 🎸",
        "Thinking Out Loud makes me emotional every time",
        "Ed Sheeran collab album is everything we needed!",
        "His loop station performances are mind-blowing 🤯",
    ],
}

artist_files = {
    "Taylor Swift": "TaylorSwift13.csv",
    "Justin Bieber": "justinbieber.csv",
    "Rihanna": "Rihanna.csv",
    "Ed Sheeran": "edsheeran.csv",
}

artist_dfs = {}
for artist, filename in artist_files.items():
    n_tweets = random.randint(700, 22000)
    templates = artist_tweet_templates[artist]
    rows = []
    dates = pd.date_range("2021-06-01", "2023-12-31", periods=n_tweets)
    for i in range(n_tweets):
        rows.append({
            "id": i + 1,
            "content": random.choice(templates),
            "created_at": str(dates[i]),
            "date": str(dates[i].date()),
            "likeCount": random.randint(0, 10000),
            "retweetCount": random.randint(0, 5000),
            "quoteCount": random.randint(0, 500),
            "replyCount": random.randint(0, 1000),
        })
    artist_dfs[filename] = pd.DataFrame(rows)

# --- 4. Bollywood box office data (movie_data.csv) ---
box_office_rows = []
for movie in movies:
    box_office_rows.append({
        "movie_name": movie,
        "release_date": f"2023-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
        "genre": random.choice(["Action", "Drama", "Romance", "Thriller", "Comedy"]),
        "director": random.choice(["Sandeep Reddy Vanga", "S.S.Rajamouli", "Siddharth Anand", "Atlee"]),
        "lead_actor": random.choice(["Shahid Kapoor", "Shah Rukh Khan", "Ranbir Kapoor", "Alia Bhatt"]),
        "budget_crore": random.randint(50, 300),
        "box_office_crore": random.randint(100, 1000),
        "imdb_rating": round(random.uniform(5.0, 9.0), 1),
    })
box_office_df = pd.DataFrame(box_office_rows)

# --- Save all data ---
raw_path = Path("data/raw")
raw_path.mkdir(parents=True, exist_ok=True)

twitter_music_path = raw_path / "twitter_music"
twitter_music_path.mkdir(parents=True, exist_ok=True)

# Spotify
spotify_df.to_csv(raw_path / "spotify-2023.csv", index=False)
print(f"✅ Spotify data: {len(spotify_df)} tracks → data/raw/spotify-2023.csv")

# Twitter buzz (Bollywood)
twitter_buzz_df.to_csv(raw_path / "twitter_kabir_singh_bollywood_movie.csv", index=False)
print(f"✅ Twitter buzz: {len(twitter_buzz_df)} tweets → data/raw/twitter_kabir_singh_bollywood_movie.csv")

# Box office
box_office_df.to_csv(raw_path / "movie_data.csv", index=False)
print(f"✅ Box office: {len(box_office_df)} movies → data/raw/movie_data.csv")

# Artist Twitter CSVs
for filename, df in artist_dfs.items():
    df.to_csv(twitter_music_path / filename, index=False)
    print(f"✅ {filename}: {len(df)} tweets → data/raw/twitter_music/{filename}")

print("\n🎉 All sample data generated successfully!")
