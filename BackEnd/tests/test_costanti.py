from app.costanti import DEFAULT_CATEGORIES, PALETTE
from app.modelli import CategoryDB


def test_palette_matches_database(db, user):
    assert len(PALETTE) == 16
    for color in PALETTE:
        category = CategoryDB(users_id=user.id, name=color, badge_color=color)
        db.add(category)
    db.commit()


def test_exactly_one_default_category():
    assert sum([category["is_default"] for category in DEFAULT_CATEGORIES]) == 1


def test_default_categories_use_palette_colors():
    for category in DEFAULT_CATEGORIES:
        assert category["badge_color"] in PALETTE


def test_default_category_names_are_unique():
    names = [category["name"].lower() for category in DEFAULT_CATEGORIES]
    assert len(set(names)) == len(names)
