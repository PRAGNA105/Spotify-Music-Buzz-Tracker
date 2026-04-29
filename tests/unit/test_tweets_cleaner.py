"""
Unit tests for the Bronze → Silver tweet cleaning step.
Run: pytest tests/ -v
"""
import pytest
from processing.bronze_to_silver.tweets_cleaner import clean_text

def test_clean_text_removes_urls():
    result = clean_text("Check this out https://t.co/abc123")
    assert "http" not in result

def test_clean_text_removes_mentions():
    result = clean_text("@SRK is amazing!")
    assert "@" not in result