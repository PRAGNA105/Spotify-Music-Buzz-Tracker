"""
Download real datasets from Kaggle into data/raw/.
Replaces synthetic sample data with actual Kaggle datasets.

Usage:
    export KAGGLE_API_TOKEN=<your_token>
    python scripts/download_kaggle_data.py
"""
import os
import sys
import shutil
import zipfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure Kaggle credentials are available
# ---------------------------------------------------------------------------
# The Kaggle library looks for KAGGLE_USERNAME + KAGGLE_KEY  *or*
# the newer KAGGLE_API_TOKEN env-var.  We also support reading from .env.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Support both old-style (USERNAME+KEY) and new-style (API_TOKEN)
if not os.environ.get("KAGGLE_API_TOKEN"):
    username = os.environ.get("KAGGLE_USERNAME", "")
    key = os.environ.get("KAGGLE_KEY", "")
    if username and key:
        os.environ["KAGGLE_USERNAME"] = username
        os.environ["KAGGLE_KEY"] = key
    else:
        print("❌ No Kaggle credentials found.")
        print("   Set KAGGLE_API_TOKEN  or  KAGGLE_USERNAME + KAGGLE_KEY")
        sys.exit(1)

# Now safe to import kaggle (it reads env-vars at import time)
from kaggle.api.kaggle_api_extended import KaggleApi   # noqa: E402

api = KaggleApi()
api.authenticate()
print("✅ Kaggle API authenticated\n")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
RAW_PATH = Path("data/raw")
TWITTER_MUSIC_PATH = RAW_PATH / "twitter_music"
TMP_PATH = Path("data/_kaggle_tmp")

RAW_PATH.mkdir(parents=True, exist_ok=True)
TWITTER_MUSIC_PATH.mkdir(parents=True, exist_ok=True)
TMP_PATH.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Dataset registry
# Each entry: (kaggle_slug, target_filename_or_dir, description)
# ---------------------------------------------------------------------------
DATASETS = [
    # 1. Spotify Top Songs 2023  (~953 tracks)
    {
        "slug": "nelgiriyewithana/top-spotify-songs-2023",
        "target": RAW_PATH / "spotify-2023.csv",
        "source_file": "spotify-2023.csv",
        "description": "Spotify Top Songs 2023",
    },
    # 2. Bollywood Twitter buzz (Kabir Singh)
    {
        "slug": "shiri5h/tweets-bollywood-movie-kabir-singh",
        "target": RAW_PATH / "twitter_kabir_singh_bollywood_movie.csv",
        "source_file": None,
        "description": "Twitter Bollywood buzz (Kabir Singh)",
    },
    # 3. Taylor Swift tweets
    {
        "slug": "thedevastator/taylor-swift-s-social-media-performance-tweet-en",
        "target": TWITTER_MUSIC_PATH / "TaylorSwift13.csv",
        "source_file": None,
        "description": "Taylor Swift tweets",
    },
    # 4. Justin Bieber tweets
    {
        "slug": "thedevastator/justin-bieber-twitter-engagement-metrics",
        "target": TWITTER_MUSIC_PATH / "justinbieber.csv",
        "source_file": None,
        "description": "Justin Bieber tweets",
    },
    # 5. Rihanna tweets
    {
        "slug": "thedevastator/analyzing-rihanna-s-twitter-engagement-statistic",
        "target": TWITTER_MUSIC_PATH / "Rihanna.csv",
        "source_file": None,
        "description": "Rihanna tweets",
    },
    # 6. Ed Sheeran tweets
    {
        "slug": "thedevastator/ed-sheeran-s-twitter-engagement-data",
        "target": TWITTER_MUSIC_PATH / "edsheeran.csv",
        "source_file": None,
        "description": "Ed Sheeran tweets",
    },
    # 7. Bollywood box office
    {
        "slug": "sugandhkhobragade/bollywood-box-office-20172020",
        "target": RAW_PATH / "movie_data.csv",
        "source_file": None,
        "description": "Bollywood box office data",
    },
]


def download_dataset(entry: dict) -> bool:
    """Download a single Kaggle dataset and place the CSV at target path."""
    slug = entry["slug"]
    target: Path = entry["target"]
    source_file = entry.get("source_file")
    desc = entry["description"]

    print(f"⬇️  Downloading: {desc}")
    print(f"   Kaggle slug : {slug}")
    print(f"   Target      : {target}")

    tmp_dir = TMP_PATH / slug.replace("/", "_")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        api.dataset_download_files(slug, path=str(tmp_dir), unzip=True)
    except Exception as e:
        print(f"   ⚠️  Failed to download {slug}: {e}")
        print(f"   ↳ The dataset slug may have changed. Search kaggle.com manually.")
        return False

    # Find the right CSV in the downloaded files
    csv_files = list(tmp_dir.rglob("*.csv"))
    if not csv_files:
        print(f"   ⚠️  No CSV files found in download for {slug}")
        return False

    if source_file:
        # Look for specific filename
        match = [f for f in csv_files if f.name == source_file]
        chosen = match[0] if match else csv_files[0]
    else:
        # Pick the largest CSV (most likely the main data file)
        chosen = max(csv_files, key=lambda f: f.stat().st_size)

    shutil.copy2(chosen, target)
    size_mb = target.stat().st_size / (1024 * 1024)
    print(f"   ✅ Saved → {target}  ({size_mb:.2f} MB)")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    print("=" * 60)
    print("  Kaggle Dataset Downloader – Bollywood Buzz Tracker")
    print("=" * 60)
    print()

    success = 0
    failed = []

    for entry in DATASETS:
        ok = download_dataset(entry)
        if ok:
            success += 1
        else:
            failed.append(entry["description"])
        print()

    # Cleanup tmp
    shutil.rmtree(TMP_PATH, ignore_errors=True)

    print("=" * 60)
    print(f"  Done: {success}/{len(DATASETS)} datasets downloaded")
    if failed:
        print(f"  ⚠️  Failed: {', '.join(failed)}")
        print("  → You can search for alternate dataset slugs on kaggle.com")
        print("  → Or keep the synthetic data for those files")
    print("=" * 60)


if __name__ == "__main__":
    main()
