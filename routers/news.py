from fastapi import APIRouter, HTTPException, Query
from services.news_fetcher import fetch_indian_news
from services.ai_classifier import classify_article
from services.impact_engine import calculate_impact_score
from db.supabase_client import supabase
from models.schemas import UserProfile, FeedResponse
import asyncio

router = APIRouter(prefix="/news", tags=["News"])


@router.get("/feed", response_model=FeedResponse)
async def get_feed(
    user_id: str = Query(..., description="User ID to personalise the feed"),
    query: str = Query("India", description="Search query for news"),
):
    """
    Main feed endpoint.
    1. Fetches user profile from Supabase
    2. Fetches raw news from NewsData.io
    3. Classifies each article via Groq (Llama 3)
    4. Calculates Impact Score for each article
    5. Returns articles sorted by Impact Score (highest first)
    """

    # Step 1 — Get user profile
    try:
        profile_resp = supabase.table("user_profiles").select("*").eq("user_id", user_id).execute()
        if not profile_resp.data:
            raise HTTPException(status_code=404, detail="User profile not found. Please complete onboarding first.")
        profile = UserProfile(**profile_resp.data[0])
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching profile: {str(e)}")

    # Step 2 — Fetch raw news
    try:
        raw_articles = await fetch_indian_news(query=query)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error fetching news: {str(e)}")

    print(f"DEBUG: raw_articles count = {len(raw_articles)}")
    if not raw_articles:
        print("DEBUG: No articles returned from fetcher")
        return FeedResponse(articles=[], total=0)

    # Step 3 — Classify articles via Groq (run concurrently for speed)
    try:
        classified = await asyncio.gather(
            *[classify_article(article) for article in raw_articles],
            return_exceptions=True
        )
        print(f"DEBUG: classified count = {len(classified)}")
        for i, c in enumerate(classified):
            if isinstance(c, Exception):
                print(f"DEBUG: article {i} failed with: {c}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error classifying articles: {str(e)}")

    # Step 4 — Calculate Impact Score for each article
    scored_articles = []
    for article in classified:
        if isinstance(article, Exception):
            continue  # skip failed classifications
        article.impact_score = calculate_impact_score(article, profile)
        scored_articles.append(article)

    # Step 5 — Sort by Impact Score (highest first)
    scored_articles.sort(key=lambda x: x.impact_score or 0, reverse=True)

    return FeedResponse(articles=scored_articles, total=len(scored_articles))


@router.get("/article/{article_id}")
async def get_article(article_id: str):
    """
    Fetches a single article's details from Supabase if it was previously processed.
    """
    try:
        response = supabase.table("articles").select("*").eq("article_id", article_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Article not found")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/cache/stats")
async def cache_stats():
    """Shows how many articles are currently cached."""
    from services.ai_classifier import get_cache_stats
    return get_cache_stats()
