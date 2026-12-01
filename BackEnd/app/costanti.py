from datetime import date

PALETTE = [
    "red",
    "orange",
    "amber",
    "yellow",
    "lime",
    "green",
    "emerald",
    "teal",
    "cyan",
    "sky",
    "blue",
    "indigo",
    "violet",
    "purple",
    "pink",
    "rose",
]

DEFAULT_CATEGORIES = [
    {"name": "Stipendio", "badge_color": "green", "is_default": False},
    {"name": "Spesa", "badge_color": "orange", "is_default": False},
    {"name": "Casa", "badge_color": "blue", "is_default": False},
    {"name": "Bollette", "badge_color": "yellow", "is_default": False},
    {"name": "Trasporti", "badge_color": "indigo", "is_default": False},
    {"name": "Salute", "badge_color": "red", "is_default": False},
    {"name": "Tempo libero", "badge_color": "violet", "is_default": False},
    {"name": "Altro", "badge_color": "teal", "is_default": True},
]

MIN_AGE = 14

MIN_DATE = date(1900, 1, 1)
