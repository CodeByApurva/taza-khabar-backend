from pydantic import BaseModel
from typing import Optional, List

# --- User Profile (from onboarding) ---
class UserProfile(BaseModel):
    user_id: str
    role: str          # e.g. "Student", "Software Engineer"
    domain: str        # e.g. "AI/Tech", "Fintech"
    city: str          # e.g. "Mumbai"
    state: str         # e.g. "Maharashtra"
    interests: List[str]  # e.g. ["Stock Market", "Gadgets"]

# --- Article as it comes from NewsData.io ---
class RawArticle(BaseModel):
    article_id: str
    title: str
    description: Optional[str]
    content: Optional[str]
    source_name: Optional[str]
    pubDate: Optional[str]
    link: Optional[str]
    country: Optional[List[str]]
    category: Optional[List[str]]

# --- Article after AI processing ---
class ProcessedArticle(BaseModel):
    article_id: str
    title: str
    description: Optional[str]
    link: Optional[str]
    source_name: Optional[str]
    pubDate: Optional[str]
    role_target: Optional[str]       # AI-assigned tag
    domain_tag: Optional[str]        # AI-assigned tag
    geo_scope: Optional[str]         # AI-assigned tag
    severity_level: Optional[int]    # 1-10
    why_this_matters: Optional[str]  # AI-generated snippet
    impact_score: Optional[float]    # calculated score

# --- Feed response ---
class FeedResponse(BaseModel):
    articles: List[ProcessedArticle]
    total: int
