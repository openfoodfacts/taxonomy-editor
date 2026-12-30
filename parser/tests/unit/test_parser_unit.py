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


def test_file_iter_end_line_after_start(tmp_path):
    taxonomy = tmp_path / "taxonomy.txt"
    taxonomy.write_text("# header\n\nen: first\n\nen: second\n", encoding="utf8")
    parser_ = parser.TaxonomyParser()
    assert list(parser_._file_iter(str(taxonomy), start=2)) == [
        (2, "en: first"),
        (3, ""),
        (4, "en: second"),
        (5, ""),
    ]


def test_last_entry_src_lines_reach_end_of_file(tmp_path):
    taxonomy = tmp_path / "taxonomy.txt"
    taxonomy.write_text(
        "# test taxonomy\n\nen: first\nfr: premier\n\nen: second\nfr: deuxieme\n",
        encoding="utf8",
    )
    parsed = parser.TaxonomyParser().parse_file(str(taxonomy))
    last = next(node for node in parsed.entry_nodes if node.id == "en:second")
    assert last.src_lines == ["6,7"]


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
