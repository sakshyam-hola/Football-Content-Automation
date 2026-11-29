"""
FootyFlow AI - Football Named Entity Recognition & Competition Classifier
Identifies football players, clubs, managers, and competitions from titles and summaries.
"""
import re
from typing import Dict, Any, List, Tuple

# Comprehensive football knowledge base for entity extraction
CLUBS = [
    "Real Madrid", "Barcelona", "Arsenal", "Manchester City", "Man City", "Manchester United",
    "Man United", "Liverpool", "Chelsea", "Tottenham", "Spurs", "Aston Villa", "Newcastle",
    "Bayern Munich", "Borussia Dortmund", "Bayer Leverkusen", "PSG", "Paris Saint-Germain",
    "Juventus", "Inter Milan", "AC Milan", "Napoli", "Roma", "Atletico Madrid", "Sporting CP",
    "Benfica", "Porto", "Ajax", "Al Nassr", "Inter Miami"
]

PLAYERS = [
    "Kylian Mbappé", "Mbappe", "Erling Haaland", "Haaland", "Jude Bellingham", "Bellingham",
    "Vinicius Junior", "Vinicius Jr", "Vini Jr", "Lamine Yamal", "Yamal", "Bukayo Saka", "Saka",
    "Mohamed Salah", "Salah", "Harry Kane", "Kane", "Cole Palmer", "Palmer", "Lionel Messi", "Messi",
    "Cristiano Ronaldo", "Ronaldo", "Kevin De Bruyne", "De Bruyne", "Rodri", "Florian Wirtz", "Wirtz",
    "Jamal Musiala", "Musiala", "Robert Lewandowski", "Lewandowski", "Pedri", "Gavi", "Phil Foden",
    "Foden", "Martin Odegaard", "Odegaard", "Declan Rice", "Rice", "William Saliba", "Saliba",
    "Virgil van Dijk", "Van Dijk", "Alisson", "Thibaut Courtois", "Courtois", "Son Heung-min", "Son",
    "Antoine Griezmann", "Griezmann", "Lautaro Martinez", "Martinez", "Victor Osimhen", "Osimhen",
    "Khvicha Kvaratskhelia", "Alexander Isak", "Bruno Fernandes", "Kobbie Mainoo", "Mainoo",
    "Endrick", "Arda Guler", "Guler", "Neymar"
]

MANAGERS = [
    "Pep Guardiola", "Guardiola", "Carlo Ancelotti", "Ancelotti", "Mikel Arteta", "Arteta",
    "Hansi Flick", "Flick", "Arne Slot", "Slot", "Jurgen Klopp", "Klopp", "Xabi Alonso", "Alonso",
    "Unai Emery", "Emery", "Ruben Amorim", "Amorim", "Enzo Maresca", "Maresca", "Diego Simeone",
    "Simeone", "Jose Mourinho", "Mourinho", "Zinedine Zidane", "Zidane"
]

COMPETITIONS = [
    ("Champions League", ["champions league", "ucl", "european cup"]),
    ("Premier League", ["premier league", "epl"]),
    ("La Liga", ["la liga", "primera division"]),
    ("Bundesliga", ["bundesliga"]),
    ("Serie A", ["serie a"]),
    ("Ligue 1", ["ligue 1"]),
    ("World Cup", ["world cup", "fifa world cup"]),
    ("FA Cup", ["fa cup"]),
    ("Copa del Rey", ["copa del rey"]),
    ("Ballon d'Or", ["ballon d'or", "ballon dor"]),
]


class FootballEntityExtractor:
    """
    Extracts structured entities (clubs, players, managers, competitions) from football prose.
    """

    def extract_entities(self, text: str) -> Dict[str, Any]:
        """
        Scans headline and text for football entities and classifies competition.
        """
        found_clubs = []
        found_players = []
        found_managers = []
        identified_competition = "General Football"

        # Competition detection
        text_lower = text.lower()
        for comp_name, aliases in COMPETITIONS:
            if any(alias in text_lower for alias in aliases):
                identified_competition = comp_name
                break

        # Clubs
        for club in CLUBS:
            pattern = rf"\b{re.escape(club)}\b"
            if re.search(pattern, text, re.IGNORECASE):
                # Standardize acronyms
                normalized = "Manchester City" if club in ["Man City"] else (
                    "Manchester United" if club in ["Man United"] else (
                        "Tottenham" if club in ["Spurs"] else club
                    )
                )
                if normalized not in found_clubs:
                    found_clubs.append(normalized)

        # Players
        for player in PLAYERS:
            pattern = rf"\b{re.escape(player)}\b"
            if re.search(pattern, text, re.IGNORECASE):
                # Standardize common short names
                normalized = (
                    "Kylian Mbappé" if player in ["Mbappe", "Mbappé"] else (
                        "Erling Haaland" if player == "Haaland" else (
                            "Jude Bellingham" if player == "Bellingham" else (
                                "Vinicius Junior" if player in ["Vinicius Jr", "Vini Jr"] else (
                                    "Lamine Yamal" if player == "Yamal" else (
                                        "Bukayo Saka" if player == "Saka" else (
                                            "Mohamed Salah" if player == "Salah" else (
                                                "Lionel Messi" if player == "Messi" else (
                                                    "Cristiano Ronaldo" if player in ["Ronaldo", "CR7"] else player
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
                if normalized not in found_players:
                    found_players.append(normalized)

        # Managers
        for mgr in MANAGERS:
            pattern = rf"\b{re.escape(mgr)}\b"
            if re.search(pattern, text, re.IGNORECASE):
                normalized = (
                    "Pep Guardiola" if mgr == "Guardiola" else (
                        "Carlo Ancelotti" if mgr == "Ancelotti" else (
                            "Mikel Arteta" if mgr == "Arteta" else (
                                "Hansi Flick" if mgr == "Flick" else (
                                    "Arne Slot" if mgr == "Slot" else (
                                        "Jurgen Klopp" if mgr == "Klopp" else (
                                            "Xabi Alonso" if mgr == "Alonso" else mgr
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
                if normalized not in found_managers:
                    found_managers.append(normalized)

        all_entities = found_players + found_clubs + found_managers
        primary_entity = found_players[0] if found_players else (
            found_clubs[0] if found_clubs else (
                found_managers[0] if found_managers else "Football World"
            )
        )

        return {
            "primary_entity": primary_entity,
            "clubs": found_clubs,
            "players": found_players,
            "managers": found_managers,
            "all_entities": all_entities,
            "competition": identified_competition,
        }


entity_extractor = FootballEntityExtractor()
