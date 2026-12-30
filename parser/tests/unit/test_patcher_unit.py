from openfoodfacts_taxonomy_parser.patcher import PatchTaxonomy

ORIGINAL_LINES = [
    "# test taxonomy",
    "en: main-parent",
    "fr: parent-principal",
    "",
    "en: entree-un",
    "fr: entree-un",
    "",
    "en: entree-deux",
    "fr: entree-deux",
    "",
    "en: entree-trois",
    "fr: entree-trois",
]


def make_parent(node_id, language, tag, src_position, src_lines, is_external):
    return {
        "id": node_id,
        "main_language": language,
        "preceding_lines": [],
        "src_position": src_position,
        "src_lines": src_lines,
        "is_external": is_external,
        "tags_" + language: [tag],
        "tags_ids_" + language: [tag],
        "properties": {},
        "comments": {},
    }


def make_new_child(parents):
    return (
        {
            "id": "en:new-child",
            "main_language": "en",
            "preceding_lines": [],
            "src_position": None,
            "src_lines": None,
            "is_external": False,
            "tags_en": ["New child"],
            "tags_ids_en": ["new-child"],
            "properties": {},
            "comments": {},
        },
        parents,
    )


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


def test_new_child_of_external_parent_is_placed_at_end():
    external_parent = make_parent("en:additive", "en", "additive", 5, ["5,8"], is_external=True)
    exporter = StubPatchTaxonomy([make_new_child([external_parent])])

    result = list(exporter.iter_lines("branch", "taxonomy"))

    assert result == ORIGINAL_LINES + [
        "",
        "< en: additive",
        "en: New child",
        "",
    ]


def test_new_child_with_main_and_external_parents_uses_main_parent_position():
    main_parent = make_parent("en:main-parent", "en", "main-parent", 2, ["2,3"], is_external=False)
    external_parent = make_parent("en:additive", "en", "additive", 5, ["5,8"], is_external=True)
    exporter = StubPatchTaxonomy([make_new_child([main_parent, external_parent])])

    result = list(exporter.iter_lines("branch", "taxonomy"))

    assert result == [
        "# test taxonomy",
        "en: main-parent",
        "fr: parent-principal",
        "",
        "< en: main-parent",
        "< en: additive",
        "en: New child",
        "",
        "en: entree-un",
        "fr: entree-un",
        "",
        "en: entree-deux",
        "fr: entree-deux",
        "",
        "en: entree-trois",
        "fr: entree-trois",
    ]
