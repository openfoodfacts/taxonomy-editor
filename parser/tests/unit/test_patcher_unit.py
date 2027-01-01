import pytest

from openfoodfacts_taxonomy_parser import patcher
from openfoodfacts_taxonomy_parser.parser.taxonomy_parser import NodeType, TaxonomyParser


class Neo4jNode(dict):
    labels = frozenset({"ENTRY"})


class InMemoryPatchTaxonomy(patcher.PatchTaxonomy):
    """Dump a parsed file as if every entry had been modified, without a database"""

    def __init__(self, path, taxonomy):
        super().__init__(None)
        self.path = path
        self.taxonomy = taxonomy

    def get_original_text(self, branch_name, taxonomy_name):
        return self.path.read_text(encoding="utf-8")

    def get_all_nodes(self, project_label):
        nodes_by_id = {node.id: node for node in self.taxonomy.entry_nodes}
        for node in self.taxonomy.entry_nodes:
            assert node.get_node_type() == NodeType.ENTRY
            parents = [
                Neo4jNode(nodes_by_id[link["parent_id"]].to_dict())
                for link in self.taxonomy.child_links
                if link["id"] == node.id
            ]
            yield Neo4jNode(node.to_dict()), parents


@pytest.mark.parametrize(
    "line",
    [
        "zh-CN: 空",
        "zh_CN: 空",
        "pt-br: vazio",
        "nl_be: leeg",
        # scripts
        "zh-hans: 阿富汗",
        "roa-tara: Afghanistan",
        # properties
        "description:nl_be: leeg",
        "description:zh-CN: 空",
        "some_name:en: value",
    ],
)
def test_language_codes_are_kept_when_entry_is_modified(tmp_path, line):
    path = tmp_path / "test.txt"
    path.write_text(f"# header\n\nen: Empty\n{line}\n\nen: Other\n\n", encoding="utf-8")
    taxonomy_parser = TaxonomyParser()
    taxonomy = taxonomy_parser.parse_file(str(path))

    lines = list(InMemoryPatchTaxonomy(path, taxonomy).iter_lines("branch", "test"))

    assert lines == path.read_text(encoding="utf-8").split("\n")


def test_both_spellings_in_the_same_file(tmp_path):
    path = tmp_path / "test.txt"
    path.write_text("# header\n\nen: Empty\nzh-CN: 空\n\nen: Full\nzh_CN: 满\n\n", encoding="utf-8")
    taxonomy = TaxonomyParser().parse_file(str(path))

    lines = list(InMemoryPatchTaxonomy(path, taxonomy).iter_lines("branch", "test"))

    assert lines == path.read_text(encoding="utf-8").split("\n")


def test_unknown_property_with_missing_language_is_not_a_translation():
    parser = TaxonomyParser()
    assert parser.is_entry_synonyms_line("zh-hans: 空")
    assert not parser.is_entry_synonyms_line("ec_desc: missing language")
    assert not parser.is_entry_synonyms_line("ec_desc:en: a property")


def test_script_primary_entry_and_child_are_exported_unchanged(tmp_path):
    path = tmp_path / "test.txt"
    content = "# header\n\nzh-hans: 示例\n\n< zh-hans: 示例\nen: Child\nfr: Enfant\n\n"
    path.write_text(content, encoding="utf-8")
    taxonomy = TaxonomyParser().parse_file(str(path))

    lines = list(InMemoryPatchTaxonomy(path, taxonomy).iter_lines("branch", "test"))

    assert lines == content.split("\n")


def test_translation_with_colon_does_not_override_property_prefix(tmp_path):
    path = tmp_path / "test.txt"
    content = "# header\n\nen: Empty\nfr_name:xx: metadata\nfr: name_xx: libellé\n\nen: Other\n\n"
    path.write_text(content, encoding="utf-8")
    taxonomy = TaxonomyParser().parse_file(str(path))

    lines = list(InMemoryPatchTaxonomy(path, taxonomy).iter_lines("branch", "test"))

    assert "fr_name:xx: metadata" in lines
    assert "fr:name_xx: metadata" not in lines
