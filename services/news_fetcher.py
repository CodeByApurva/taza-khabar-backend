import os
import httpx
from dotenv import load_dotenv
from models.schemas import RawArticle
from typing import List

load_dotenv()

NEWSDATA_API_KEY = os.getenv("NEWSDATA_API_KEY")
NEWSDATA_BASE_URL = "https://newsdata.io/api/1/news"

async def fetch_indian_news(query: str = "India", language: str = "en") -> List[RawArticle]:
    """
    Fetches latest Indian news from NewsData.io
    Returns a list of RawArticle objects
    """
    params = {
        "apikey": NEWSDATA_API_KEY,
        "country": "in",
        "language": language,
        "q": query,
    }

    try:
        with httpx.Client() as client:
            response = client.get(NEWSDATA_BASE_URL, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as e:
        print(f"NewsData.io HTTP error: {e}")
        return []
    except Exception as e:
        print(f"NewsData.io fetch error: {e}")
        return []

    articles = []
    for item in data.get("results", []):
        try:
            article = RawArticle(
                article_id=item.get("article_id", ""),
                title=item.get("title", ""),
                description=item.get("description"),
                content=item.get("content"),
                source_name=item.get("source_name"),
                pubDate=item.get("pubDate"),
                link=item.get("link"),
                country=item.get("country", []),
                category=item.get("category", []),
            )
            articles.append(article)
        except Exception as e:
            print(f"Skipping malformed article: {e}")
            continue

    print(f"Fetched {len(articles)} articles from NewsData.io")
    return articles