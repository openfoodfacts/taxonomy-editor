from openfoodfacts_taxonomy_parser.patcher import PatchTaxonomy

ORIGINAL_LINES = [
    "# test taxonomy",
    "",
    "en: main-parent",
    "fr: parent-principal",
    "",
    "ca: Cervesa IPA",
    "en: India Pale Ale (IPA)",
    "",
    "< en: India Pale Ale (IPA)",
    "en: amber-ipa",
    "pl: bursztynowe IPA",
    "",
    "en: other-entry",
    "fr: autre-entree",
]


def make_entry_language_parent():
    return {
        "id": "ca:cervesa-ipa",
        "main_language": "ca",
        "preceding_lines": [],
        "src_position": 6,
        "src_lines": ["6,7"],
        "is_external": False,
        "tags_ca": ["Cervesa IPA"],
        "tags_ids_ca": ["cervesa-ipa"],
        "tags_en": ["India Pale Ale (IPA)"],
        "tags_ids_en": ["india-pale-ale-ipa"],
        "properties": {},
        "comments": {},
    }


def make_new_parent():
    return {
        "id": "en:new-parent",
        "main_language": "en",
        "preceding_lines": [],
        "src_position": 3,
        "src_lines": ["3,4"],
        "is_external": False,
        "tags_en": ["New parent"],
        "tags_ids_en": ["new-parent"],
        "properties": {},
        "comments": {},
    }


def make_modified_child(parents):
    node = {
        "id": "en:amber-ipa",
        "main_language": "en",
        "preceding_lines": [],
        "src_position": 10,
        "src_lines": ["9,11"],
        "is_external": False,
        "tags_en": ["amber-ipa"],
        "tags_ids_en": ["amber-ipa"],
        "tags_pl": ["bursztynowe IPA"],
        "tags_ids_pl": ["bursztynowe-ipa"],
        "properties": {},
        "comments": {},
    }
    return node, parents


class StubPatchTaxonomy(PatchTaxonomy):
    def __init__(self, nodes):
        super().__init__(None)
        self.nodes = nodes

    def is_removed(self, node):
        return False

    def get_original_text(self, branch_name, taxonomy_name):
        return "\n".join(ORIGINAL_LINES)

    def get_all_nodes(self, project_label):
        yield from self.nodes


def test_unmodified_parent_line_is_preserved_when_child_is_modified():
    exporter = StubPatchTaxonomy([make_modified_child([make_entry_language_parent()])])

    result = list(exporter.iter_lines("branch", "taxonomy"))

    assert result == ORIGINAL_LINES


def test_added_parent_line_is_generated_while_existing_parent_line_is_preserved():
    exporter = StubPatchTaxonomy(
        [make_modified_child([make_entry_language_parent(), make_new_parent()])]
    )

    result = list(exporter.iter_lines("branch", "taxonomy"))

    parent_start = result.index("< en: India Pale Ale (IPA)")
    assert result[parent_start] == "< en: India Pale Ale (IPA)"
    assert result[parent_start + 1] == "< en: New parent"


def test_removed_and_added_parent_lines_are_regenerated():
    raw_with_old_parent = ORIGINAL_LINES.copy()
    raw_with_old_parent[8] = "< en: old-parent"
    exporter = StubPatchTaxonomy([make_modified_child([make_new_parent()])])
    exporter.get_original_text = lambda branch, taxonomy: "\n".join(raw_with_old_parent)

    result = list(exporter.iter_lines("branch", "taxonomy"))

    parent_start = result.index("< en: New parent")
    assert result[parent_start - 1] == ""
    assert result[parent_start] == "< en: New parent"
    assert result[parent_start + 1] == "en: amber-ipa"
    assert result[parent_start + 2] == "pl: bursztynowe IPA"
    assert "< en: old-parent" not in result
