"""This module takes a taxonomy from a Neo4j database and write it down as a text file"""

import os
import sys

from neo4j import GraphDatabase

from .utils import get_project_name, normalize_filename, normalize_text


class WriteTaxonomy:
    """Write the taxonomy of the neo4j database into a file"""

    def __init__(self, session):
        self.session = session

    def get_all_nodes(self, project_label):
        """query the database and yield each node with its parents,
        this function use the relationships between nodes"""
        # This query first lists all the nodes in the "is_before" order
        # then for each node in the path, it finds its parents
        # and finally it returns the node and its parents
        # (the parents are ordered in the same order as in the original file)
        # Note: OPTIONAL MATCH is used to return nodes without parents
        # Note that as we follow the is_before relation,
        # we won't get removed nodes, as intended
        query = f"""
            MATCH path = ShortestPath(
                (h:{project_label}:TEXT)-[:is_before*]->(f:{project_label}:TEXT)
            )
            WHERE h.id="__header__" AND f.id="__footer__"
            WITH nodes(path) AS nodes, range(0, size(nodes(path))-1) AS indexes
            UNWIND indexes AS index
            WITH nodes[index] AS n, index
            OPTIONAL MATCH (n)-[r:is_child_of]->(parent)
            WITH n, r, parent ORDER BY index, r.position
            RETURN n, collect(parent)
        """
        results = self.session.run(query)
        for result in results:
            node, parents = result.values()
            yield node, parents

    def list_tags_lc(self, node):
        """return an ordered list of the language codes (lc) used in a node"""
        lc_list = []
        key = "tags_ids_"
        # number of dashes to split on to get language code
        dash_before_lc = 2

        for property in node:
            if property.startswith(key):
                lc_list.append(property.split("_", dash_before_lc)[dash_before_lc])
        # we sort, but with a priority for xx and en language codes
        priority = {"en": 1, "xx": 0}
        lc_list.sort(key=lambda name: (priority.get(name[:2], 100), name))
        return lc_list

    def get_tags_line(self, node, lc):
        """return a string that should look like the original line"""
        line = (", ").join(node["tags_" + lc])
        return lc + ": " + line

    @staticmethod
    def property_sort_key(property):
        name, lang_code = property.rsplit("_", 1)
        # give priority to xx and en language codes
        priority = {"en": 1, "xx": 0}
        return (name, priority.get(lang_code, 100), lang_code)

    def list_property_and_lc(self, node):
        """return an ordered list of properties with their language code (lc)"""
        # there is no rule for the order of properties
        # properties will be arranged in alphabetical order
        values = [
            property[5:]
            for property in node
            if property.startswith("prop_") and not property.endswith("_comments")
        ]
        # note: using the fact that we are sure to find language code after the first underscore
        return sorted(values, key=self.property_sort_key)

    def get_property_line(self, node, property):
        """return a string that should look like the original property line"""
        property_name, lc = property.rsplit("_", 1)
        property_value = node["prop_" + property]
        line = property_name + ":" + lc + ": " + property_value
        return line

    def get_parents_lines(self, parents):
        for parent in parents:
            parent = dict(parent)
            lc = parent["main_language"]
            parent_id = parent["tags_" + lc][0]
            yield "< " + lc + ": " + parent_id

    def iter_lines(self, branch_name, taxonomy_name):
        project_label = get_project_name(taxonomy_name, branch_name)
        previous_block_id = ""
        for node, parents in self.get_all_nodes(project_label):
            has_content = node["id"] not in ["__header__", "__footer__"]
            node = dict(node)
            # eventually add a blank line but in specific case
            following_synonyms = node["id"].startswith("synonyms") and previous_block_id.startswith(
                "synonyms"
            )
            following_stopwords = node["id"].startswith(
                "stopwords"
            ) and previous_block_id.startswith("stopwords")
            add_blank = has_content and not (following_synonyms or following_stopwords)
            if add_blank:
                yield ""
            yield from self.iter_node_lines(node, parents)
            previous_block_id = node["id"]

    def iter_node_lines(self, node, parents, parent_lines=None):
        has_content = node["id"] not in ["__header__", "__footer__"]
        # comments
        yield from node.get("preceding_lines", [])
        if has_content:
            tags_lc = self.list_tags_lc(node)
            if node["id"].startswith("stopwords"):
                yield "stopwords:" + self.get_tags_line(node, tags_lc[0])
            elif node["id"].startswith("synonyms"):
                yield "synonyms:" + self.get_tags_line(node, tags_lc[0])
            else:
                # parents
                yield from node.get("parent_comments", [])
                if parent_lines is None:
                    yield from self.get_parents_lines(parents)
                else:
                    yield from parent_lines
                # main language synonyms first
                main_language = node.pop("main_language")
                tags_lc.remove(main_language)
                yield from node.get("tags_" + main_language + "_comments", [])
                yield self.get_tags_line(node, main_language)
                # more synonyms after
                for lc in tags_lc:
                    yield from node.get("tags_" + lc + "_comments", [])
                    yield self.get_tags_line(node, lc)
                # properties
                properties_list = self.list_property_and_lc(node)
                for property in properties_list:
                    yield from node.get("prop_" + property + "_comments", [])
                    yield self.get_property_line(node, property)
                # final comments
                yield from node.get("end_comments", [])

    def rewrite_file(self, filename, lines):
        """Write a .txt file with the given name"""
        filename = normalize_filename(filename)
        with open(filename, "w", encoding="utf8") as file:
            first_line = True
            for line in lines:
                # we want to avoid adding an empty \n at the end of the file
                file.write("\n" if not first_line else "")
                file.write(line)
                first_line = False

    def __call__(self, filename, branch_name, taxonomy_name):
        filename = normalize_filename(filename)
        branch_name = normalize_text(branch_name, char="_")
        lines = self.iter_lines(branch_name, taxonomy_name)
        self.rewrite_file(filename, lines)


if __name__ == "__main__":
    filename = sys.argv[1] if len(sys.argv) > 1 else "test"
    branch_name = sys.argv[2] if len(sys.argv) > 1 else "branch"
    taxonomy_name = sys.argv[3] if len(sys.argv) > 1 else filename.rsplit(".", 1)[0]

    # Initialize neo4j
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    driver = GraphDatabase.driver(uri)
    session = driver.session()

    # Pass session variable to unparser object
    write = WriteTaxonomy(session)
    write(filename, branch_name, taxonomy_name)
