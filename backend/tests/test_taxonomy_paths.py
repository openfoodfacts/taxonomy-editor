import pytest

from editor.utils import taxonomy_path_in_repository


@pytest.mark.parametrize(
    "name, expected",
    [
        ("beauty_eu_lists", "taxonomies/beauty/eu_lists.txt"),
        ("beauty_inci_functions", "taxonomies/beauty/inci_functions.txt"),
        ("beauty_body_parts", "taxonomies/beauty/body_parts.txt"),
        ("food_categories", "taxonomies/food/categories.txt"),
        ("additives_classes", "taxonomies/additives_classes.txt"),
    ],
)
def test_taxonomy_path_in_repository(name, expected):
    assert taxonomy_path_in_repository(name) == expected