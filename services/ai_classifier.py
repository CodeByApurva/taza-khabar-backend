import os
import json
import time
import asyncio
from groq import Groq
from dotenv import load_dotenv
from models.schemas import RawArticle, ProcessedArticle

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# --- In-memory cache ---
# Structure: { article_id: { "data": ProcessedArticle, "cached_at": timestamp } }
_cache: dict = {}
CACHE_TTL_SECONDS = 3600  # 1 hour

def _get_from_cache(article_id: str) -> ProcessedArticle | None:
    entry = _cache.get(article_id)
    if not entry:
        return None
    age = time.time() - entry["cached_at"]
    if age > CACHE_TTL_SECONDS:
        del _cache[article_id]  # expired, remove it
        return None
    return entry["data"]

def _save_to_cache(article_id: str, article: ProcessedArticle):
    _cache[article_id] = {
        "data": article,
        "cached_at": time.time()
    }

def get_cache_stats() -> dict:
    return {
        "cached_articles": len(_cache),
        "oldest_entry_age_seconds": round(time.time() - min(
            (v["cached_at"] for v in _cache.values()), default=time.time()
        ))
    }

SYSTEM_PROMPT = """
You are a news classifier for an Indian news app called Taza Khabar.
Given a news article title and description, you must return ONLY a valid JSON object with these fields:

{
  "role_target": "one of: Student, Software Engineer, Business Owner, UPSC Aspirant, General",
  "domain_tag": "one of: AI/Tech, Fintech, Manufacturing, Civil Services, Healthcare, Politics, General",
  "geo_scope": "Indian state or city name if article is location-specific, else 'National' or 'International'",
  "severity_level": <integer 1-10, how impactful is this news>,
  "why_this_matters": "one sentence explaining how this news affects the role_target person's daily life or career"
}

Rules:
- Prioritize Indian context: RBI, SEBI, UPSC, GST, Budget, Placement seasons, JEE, NEET
- severity_level 8+ means urgent/high impact
- why_this_matters must be specific, not generic. Bad: "This is important news." Good: "This RBI rate hike may increase your student loan EMI by 5-8%."
- Return ONLY the JSON. No explanation, no markdown, no extra text.
"""

async def classify_article(article: RawArticle) -> ProcessedArticle:
    """
    Classifies an article using Groq Llama 3.3.
    Returns cached result if article was classified in the last hour.
    """

    # Check cache first
    cached = _get_from_cache(article.article_id)
    if cached:
        print(f"CACHE HIT: {article.article_id[:20]}...")
        return cached

    print(f"CACHE MISS — calling Groq for: {article.title[:40]}...")

    user_message = f"""
Title: {article.title}
Description: {article.description or 'No description available'}
"""

    try:
        # Groq's Python client is sync, run in thread to avoid blocking async server
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message}
                ],
                temperature=0.3,
                max_tokens=300,
            )
        )

        raw = response.choices[0].message.content.strip()
        parsed = json.loads(raw)

        result = ProcessedArticle(
            article_id=article.article_id,
            title=article.title,
            description=article.description,
            link=article.link,
            source_name=article.source_name,
            pubDate=article.pubDate,
            role_target=parsed.get("role_target"),
            domain_tag=parsed.get("domain_tag"),
            geo_scope=parsed.get("geo_scope"),
            severity_level=parsed.get("severity_level"),
            why_this_matters=parsed.get("why_this_matters"),
            impact_score=None
        )

        # Save to cache
        _save_to_cache(article.article_id, result)
        return result

    except json.JSONDecodeError:
        print(f"Groq returned non-JSON for: {article.article_id}")
        return ProcessedArticle(
            article_id=article.article_id,
            title=article.title,
            description=article.description,
            link=article.link,
            source_name=article.source_name,
            pubDate=article.pubDate,
            role_target="General",
            domain_tag="General",
            geo_scope="National",
            severity_level=5,
            why_this_matters="Could not generate impact summary.",
            impact_score=None
        )

    except Exception as e:
        print(f"Groq API error: {e}")
        raise