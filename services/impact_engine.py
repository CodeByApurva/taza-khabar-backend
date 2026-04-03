from models.schemas import UserProfile, ProcessedArticle

# --- Indian entity keywords for boosting relevance ---
INDIAN_ENTITIES = [
    "rbi", "sebi", "niti aayog", "meity", "upsc", "gst", "budget",
    "placement", "iit", "neet", "jee", "income tax", "repo rate",
    "sensex", "nifty", "rupee", "modi", "parliament", "supreme court"
]

def calculate_impact_score(article: ProcessedArticle, profile: UserProfile) -> float:
    """
    Score = (Role Match x 5) + (Domain Match x 3) + (City/State Match x 2)
    Bonus: +1 for each Indian entity keyword found in title/description
    Max possible score: 10 + bonus
    """
    score = 0.0
    text = f"{article.title} {article.description or ''}".lower()

    # Role match
    if article.role_target and profile.role.lower() in article.role_target.lower():
        score += 5

    # Domain match
    if article.domain_tag and profile.domain.lower() in article.domain_tag.lower():
        score += 3

    # Geo match — city or state
    if article.geo_scope:
        geo = article.geo_scope.lower()
        if profile.city.lower() in geo or profile.state.lower() in geo:
            score += 2

    # Indian entity bonus
    for entity in INDIAN_ENTITIES:
        if entity in text:
            score += 0.5
            break  # max 0.5 bonus from this block

    # Interest match bonus
    for interest in profile.interests:
        if interest.lower() in text:
            score += 0.5

    return round(score, 2)
