import pathlib

import pytest

from openfoodfacts_taxonomy_parser import parser, utils

# taxonomy in text format : test.txt
TEST_TAXONOMY_TXT = str(pathlib.Path(__file__).parent.parent / "data" / "test.txt")


@pytest.mark.parametrize(
    "filename, normalized_name",
    [
        ("test", "test.txt"),
        ("test.txt", "test.txt"),
        ("t", "t.txt"),
    ],
)
def test_normalized_filename(filename: str, normalized_name: str):
    assert utils.normalize_filename(filename) == normalized_name


def test_fileiter(neo4j):
    taxonomy_parser = parser.TaxonomyParser()
    file_iterator = taxonomy_parser._file_iter(TEST_TAXONOMY_TXT)
    for counter, (_, line) in enumerate(file_iterator):
        assert line == "" or line[0] == "#" or ":" in line
        if counter == 26:
            assert line == "carbon_footprint_fr_foodges_value:fr: 10"
    assert counter == 38


@pytest.mark.parametrize(
    "text, normalized_text, lang",
    [
        ("Numéro #1, n°1 des ¾ des Français*", "numero-1-n-1-des-des-francais", "fr"),
        ("Randôm Languäge wìth àccénts", "random-language-with-accents", "fr"),
        ("Randôm Languäge wìth àccénts", "randôm-languäge-wìth-àccénts", "de"),
    ],
)
def test_normalizing(text: str, normalized_text: str, lang: str):
    assert utils.normalize_text(text, lang) == normalized_text


@pytest.mark.parametrize(
    "entry_id, normalized_entry_id",
    [
        ("fr:cédrat", "fr:cedrat"),
        ("fr: yaourts allégés", "fr:yaourts-alleges"),
        ("foo", "foo"),
        ("  foo  ", "foo"),
    ],
)
def test_normalize_entry_id(entry_id: str, normalized_entry_id: str):
    assert utils.normalize_entry_id(entry_id) == normalized_entry_id


def test_nodes():
    taxonomy_parser = parser.TaxonomyParser()
    taxonomy = taxonomy_parser.parse_file(TEST_TAXONOMY_TXT)
    nodes = taxonomy.entry_nodes
    assert len(nodes) == 8


def test_script_primary_language_and_parent_links(tmp_path):
    path = tmp_path / "test.txt"
    path.write_text(
        "# header\n\nzh-hans: 示例, 例子\n\nen: Child\n< zh-hans: 例子\nen: Kid\n\n",
        encoding="utf-8",
    )

    taxonomy = parser.TaxonomyParser().parse_file(str(path))

    parent = next(node for node in taxonomy.entry_nodes if node.id == "zh-hans:示例")
    assert parent.main_language == "zh_hans"
    assert parent.tags["tags_zh_hans"] == ["示例", "例子"]
    assert parent.tags["tags_ids_zh_hans"] == ["示例", "例子"]
    child_link = next(link for link in taxonomy.child_links if link["id"] == "en:child")
    assert child_link["parent_id"] == "zh-hans:示例"


def test_duplicate_entries_merge_script_translation_tags(tmp_path):
    path = tmp_path / "test.txt"
    path.write_text(
        "# header\n\nzh-hans: 示例\n\nzh-hans: 示例\nzh-hans: 样例\n\nzh-hans: 例子\n\n",
        encoding="utf-8",
    )

    taxonomy = parser.TaxonomyParser().parse_file(str(path))

    node = next(node for node in taxonomy.entry_nodes if node.id == "zh-hans:示例")
    assert node.tags["tags_ids_zh_hans"] == ["示例", "样例"]
    assert "tags_ids_zh" not in node.tags
