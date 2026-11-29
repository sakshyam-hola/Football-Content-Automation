"""
FootyFlow AI - Centralized Football Research Registry
Defines the 12 core research categories and reliable official/journalism research feeds.
"""
from typing import List, Dict, Any

# ----------------------------------------------------
# 12 Core Research Categories
# ----------------------------------------------------
RESEARCH_CATEGORIES: List[Dict[str, Any]] = [
    {
        "id": "breaking_news",
        "name": "Breaking Football News",
        "description": "Urgent matchday developments, official managerial changes, injury updates, and competition announcements.",
        "default_enabled": True,
        "keywords": ["breaking", "official", "confirmed", "injury", "statement", "announced", "sacked", "appointed"]
    },
    {
        "id": "transfers_rumours",
        "name": "Transfer News & Rumours",
        "description": "Confirmed signings, loan deals, bid rejections, contract renewals, and insider agent speculation.",
        "default_enabled": True,
        "keywords": ["transfer", "signing", "deal", "rumour", "bid", "contract", "fee", "clause", "medical", "here we go", "interest"]
    },
    {
        "id": "player_journeys",
        "name": "Player Stories & Career Journeys",
        "description": "Human interest stories, humble beginnings, academy rise, comeback from adversity, and career transitions.",
        "default_enabled": True,
        "keywords": ["journey", "story", "struggle", "rise", "academy", "overcame", "early life", "breakthrough", "humble"]
    },
    {
        "id": "football_history",
        "name": "Football History & Forgotten Moments",
        "description": "Historic upsets, iconic penalty shootouts, vintage World Cup lore, and overlooked legendary moments.",
        "default_enabled": True,
        "keywords": ["history", "historic", "retro", "remember", "forgotten", "vintage", "iconic", "years ago", "legend"]
    },
    {
        "id": "tactical_analysis",
        "name": "Tactical Analysis",
        "description": "Formations, pressing traps, transition maps, set-piece routines, and managerial tactical masterclasses.",
        "default_enabled": True,
        "keywords": ["tactics", "tactical", "pressing", "formation", "low block", "half spaces", "xG", "pass map", "build-up", "transition"]
    },
    {
        "id": "player_comparisons",
        "name": "Player Comparisons",
        "description": "Head-to-head statistical radar analysis, prime vs prime debate, and positional matchup evaluations.",
        "default_enabled": True,
        "keywords": ["vs", "compare", "comparison", "better", "head-to-head", "stats compared", "debate", "radar", "duels"]
    },
    {
        "id": "stats_records",
        "name": "Football Statistics & Records",
        "description": "Record-breaking goal tallies, clean sheet streaks, bizarre statistical anomalies, and statistical milestones.",
        "default_enabled": True,
        "keywords": ["record", "stats", "statistic", "milestone", "first ever", "most goals", "unbeaten", "clean sheets", "fastest"]
    },
    {
        "id": "rivalries_controversies",
        "name": "Club Rivalries & Controversies",
        "description": "Fierce local derbies, heated referee decisions, VAR disputes, dressing room fallout, and pitch clashes.",
        "default_enabled": True,
        "keywords": ["derby", "rivalry", "controversy", "referee", "var", "red card", "dispute", "brawl", "clash", "rivals"]
    },
    {
        "id": "champions_league",
        "name": "Champions League Stories",
        "description": "European nights drama, knockout stage comebacks, group of death battles, and UCL records.",
        "default_enabled": True,
        "keywords": ["champions league", "ucl", "european cup", "uefa", "knockout", "bernabeu", "anfield", "camp nou", "final"]
    },
    {
        "id": "el_clasico_giants",
        "name": "Real Madrid & Barcelona Content",
        "description": "Santiago Bernabeu vs Camp Nou, Galacticos, La Masia, El Clasico narratives, and Spanish giant storylines.",
        "default_enabled": True,
        "keywords": ["real madrid", "barcelona", "el clasico", "madrid", "barca", "bernabeu", "camp nou", "la masia", "ancelotti", "flick"]
    },
    {
        "id": "messi_ronaldo",
        "name": "Messi & Ronaldo-Related Stories",
        "description": "The GOAT debate, historic records, late-career milestones, Ballon d'Or comparisons, and enduring legacy.",
        "default_enabled": True,
        "keywords": ["messi", "ronaldo", "cr7", "lionel messi", "cristiano", "goat", "inter miami", "al nassr", "ballon d'or"]
    },
    {
        "id": "underrated_stories",
        "name": "Underrated Football Stories",
        "description": "Unsung heroes, non-league fairy tales, forgotten cup runs, and obscure world football gems.",
        "default_enabled": True,
        "keywords": ["underrated", "unsung", "overlooked", "fairy tale", "underdog", "obscure", "humble hero", "secret"]
    }
]

# ----------------------------------------------------
# Reliable Official & Sports Journalism Feeds
# ----------------------------------------------------
RELIABLE_RESEARCH_SOURCES: List[Dict[str, Any]] = [
    {
        "name": "BBC Sport Football",
        "url": "https://feeds.bbci.co.uk/sport/football/rss.xml",
        "source_type": "rss",
        "category_focus": "General Football",
        "reliability_tier": "tier_1_reputable",
        "description": "Authoritative British and world football news, confirmed match reports, and verified updates."
    },
    {
        "name": "Sky Sports Football News",
        "url": "https://www.skysports.com/rss/12040",
        "source_type": "rss",
        "category_focus": "Breaking Football News",
        "reliability_tier": "tier_1_reputable",
        "description": "Real-time matchday news, breaking headlines, and club announcements across European football."
    },
    {
        "name": "Sky Sports Transfer Centre",
        "url": "https://www.skysports.com/rss/11095",
        "source_type": "rss",
        "category_focus": "Transfer News & Rumours",
        "reliability_tier": "tier_2_transfer_hub",
        "description": "Transfer rumors, ongoing negotiations, completed signings, and agent reports."
    },
    {
        "name": "The Guardian Football",
        "url": "https://www.theguardian.com/football/rss",
        "source_type": "rss",
        "category_focus": "Tactical Analysis & Features",
        "reliability_tier": "tier_1_reputable",
        "description": "In-depth investigative football journalism, tactical features, and insightful profiles."
    },
    {
        "name": "UEFA Champions League News",
        "url": "https://www.uefa.com/rssfeed/uefachampionsleague/rss.xml",
        "source_type": "rss",
        "category_focus": "Champions League Stories",
        "reliability_tier": "tier_1_official",
        "description": "Official UEFA Champions League announcements, stats, fixture reports, and historical trivia."
    },
    {
        "name": "FIFA Official News",
        "url": "https://www.fifa.com/rss/index.xml",
        "source_type": "rss",
        "category_focus": "Football Statistics & Records",
        "reliability_tier": "tier_1_official",
        "description": "Official world football governing body tournaments, World Cup milestones, and regulations."
    },
    {
        "name": "ESPN FC Top Headlines",
        "url": "https://www.espn.com/espn/rss/football/news",
        "source_type": "rss",
        "category_focus": "General Football",
        "reliability_tier": "tier_1_reputable",
        "description": "Global football coverage, player analysis, and continental European league reporting."
    }
]


def get_category_by_id(category_id: str) -> Dict[str, Any] | None:
    for cat in RESEARCH_CATEGORIES:
        if cat["id"] == category_id:
            return cat
    return None


def get_all_category_ids() -> List[str]:
    return [cat["id"] for cat in RESEARCH_CATEGORIES]
