import pytest

from editor import graph_db

from .test_utils import compare_db_with_dump, compare_taxonomy, match_taxonomy


@pytest.fixture(autouse=True)
async def test_setup(database_lifespan, anyio_backend):
    # delete all the nodes and relations in the database
    async with database_lifespan.session() as session:
        query = "MATCH (n) DETACH DELETE n"
        await session.run(query)
        query = "DROP INDEX p_test_branch_SearchIds IF EXISTS"
        await session.run(query)
        query = "DROP INDEX p_test_branch_SearchTagsIds IF EXISTS"
        await session.run(query)


def test_hello(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Hello user! Tip: open /docs or /redoc for documentation"}


def test_ping(client):
    response = client.get("/ping")

    assert response.status_code == 200
    assert response.json().get("ping").startswith("pong @")


def _upload_taxonomy(client, path="tests/data/test.txt"):
    with open(path, "rb") as f:
        response = client.post(
            "/test_taxonomy/test_branch/upload",
            files={"file": f},
            data={"description": "test_description"},
        )

    assert response.status_code == 200
    assert response.json() is True


def test_upload_taxonomy(client, update_test_results):
    _upload_taxonomy(client)
    compare_db_with_dump("test_upload_taxonomy.json", update_test_results)


@pytest.mark.parametrize(
    "entry_id",
    ["fr:yaourts-alleges", "fr:yaourts%20all%C3%A9g%C3%A9s"],
)
def test_get_entry_with_normalized_and_non_normalized_url_id(client, entry_id):
    _upload_taxonomy(client)

    response = client.get(f"/test_taxonomy/test_branch/entry/{entry_id}")

    assert response.status_code == 200
    assert response.json()["id"] == "fr:yaourts-alleges"


def test_add_taxonomy_invalid_branch_name(client):
    with open("tests/data/test.txt", "rb") as f:
        response = client.post(
            "/test_taxonomy/invalid-branch-name/upload",
            files={"file": f},
            data={"description": "test_description"},
        )

    assert response.status_code == 422
    assert response.json() == {"detail": "branch_name: Enter a valid branch name!"}


def test_add_taxonomy_duplicate_project_name(client):
    _upload_taxonomy(client)

    with open("tests/data/test.txt", "rb") as f:
        response = client.post(
            "/test_taxonomy/test_branch/upload",
            files={"file": f},
            data={"description": "test_description"},
        )

    assert response.status_code == 409
    assert response.json() == {"detail": "Project already exists!"}


def test_delete_project(client, update_test_results):
    _upload_taxonomy(client)

    response = client.delete("/test_taxonomy/test_branch")

    assert response.status_code == 204
    compare_db_with_dump("test_delete_project.json", update_test_results)


def test_delete_node_and_export(client, update_test_results):
    _upload_taxonomy(client)

    response = client.delete("/test_taxonomy/test_branch/nodes/en:banana-yogurts")
    assert response.status_code == 200

    # export
    response = client.get("/test_taxonomy/test_branch/downloadexport")
    content = response.content.decode("utf-8")
    compare_taxonomy(
        content, "tests/data/test.txt", "test_delete_node_and_export.diff", update_test_results
    )


def test_add_and_delete_node_and_export(client):
    """
    A created then deleted node should not be exported

    Related to https://github.com/openfoodfacts/taxonomy-editor/issues/561
    """
    _upload_taxonomy(client)

    # add a node
    response = client.post(
        "/test_taxonomy/test_branch/entry",
        json={"name": "Supa Yogurts", "main_language_code": "en"},
    )
    assert response.status_code == 201
    # remove it
    response = client.delete("/test_taxonomy/test_branch/nodes/en:supa-yogurts")
    assert response.status_code == 200

    # export
    response = client.get("/test_taxonomy/test_branch/downloadexport")
    content = response.content.decode("utf-8")
    match_taxonomy(content, "tests/data/test.txt")


@pytest.mark.parametrize(
    "language, expected_id",
    [("en", "en:yoghurts"), ("fr", "fr:yaourts")],
)
def test_edit_entry_updates_stored_id(client, language, expected_id):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry"
    entry = client.get(f"{url}/en:yogurts").json()
    if language == "en":
        entry["tags"]["tags_en"].reverse()
    else:
        entry["mainLanguage"] = language

    response = client.post(f"{url}/en:yogurts", json=entry)
    assert response.status_code == 200
    assert response.json()["id"] == expected_id

    stored = client.get(f"{url}/{expected_id}")
    assert stored.status_code == 200
    assert stored.json()["id"] == expected_id
    assert stored.json()["mainLanguage"] == language


@pytest.mark.parametrize("translations", [None, [], [" "]])
def test_edit_entry_requires_main_language_translation(client, translations):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts"
    entry = client.get(url).json()
    entry["mainLanguage"] = "de"
    if translations is not None:
        entry["tags"]["tags_de"] = translations

    response = client.post(url, json=entry)
    assert response.status_code == 400
    assert response.json()["detail"] == "Missing translation for main language 'de'."
    assert client.get(url).json()["mainLanguage"] == "en"


def test_edit_entry_reserved_fields(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts"
    entry = client.get(url).json()
    entry["mainLanguage"] = "fr"
    entry["properties"].update(id="en:meat", main_language="nl")
    response = client.post(url, json=entry)
    assert response.status_code == 200
    assert response.json()["id"] == "fr:yaourts"
    assert response.json()["main_language"] == "fr"


def test_edit_entry_with_children(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts"
    entry = client.get(url).json()
    entry["mainLanguage"] = "fr"
    children = [row[0] for row in client.get(f"{url}/children").json()]
    entry["childChanges"] = {"original": [], "updated": ["en:meat"]}
    assert client.post(url, json=entry).status_code == 409
    assert client.get(url).json()["mainLanguage"] == "en"

    entry["childChanges"]["original"] = children
    # Creating a child whose normalized ID already exists must roll back the rename.
    entry["childChanges"]["updated"] = ["en:Meat"]
    assert client.post(url, json=entry).status_code == 400
    assert client.get(url).json()["mainLanguage"] == "en"
    assert sorted(client.get(f"{url}/children").json()) == sorted([[c] for c in children])

    entry["childChanges"]["updated"] = ["en:meat"]
    assert client.post(url, json=entry).status_code == 200
    assert client.get("/test_taxonomy/test_branch/entry/fr:yaourts/children").json() == [
        ["en:meat"]
    ]


def test_edit_entry_rejects_reused_id(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry"
    original = client.get(f"{url}/en:yogurts").json()
    renamed = dict(original, mainLanguage="fr")
    assert client.post(f"{url}/en:yogurts", json=renamed).status_code == 200
    replacement = {"name": "Yogurts", "main_language_code": "en"}
    assert client.post(url, json=replacement).status_code == 201
    assert client.post(f"{url}/en:yogurts", json=original).status_code == 409


def test_standalone_children_rollback(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts/children"
    children = sorted(client.get(url).json())
    assert children
    assert client.post(url, json=["en:Meat"]).status_code == 400
    assert sorted(client.get(url).json()) == children


def test_standalone_children_missing_parent(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry"
    response = client.post(f"{url}/en:missing/children", json=["en:orphan"])
    assert response.status_code == 409
    assert client.post(url, json={"name": "Orphan", "main_language_code": "en"}).status_code == 201


def test_save_normalized_children_twice(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts"
    original = [row[0] for row in client.get(f"{url}/children").json()]
    for name in ["Fresh Yogurt", "Frozen Yogurt"]:
        entry = client.get(url).json()
        entry["childChanges"] = {"original": original, "updated": original + [f"en:{name}"]}
        response = client.post(url, json=entry)
        assert response.status_code == 200
        original = response.json()["childIds"]
        assert response.json()["modified"] == client.get(url).json()["modified"]
        assert sorted(original) == sorted(row[0] for row in client.get(f"{url}/children").json())
    assert {"en:fresh-yogurt", "en:frozen-yogurt"} <= set(original)


def test_imported_entry_cannot_be_renamed(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts"
    with graph_db.SyncTransactionCtx() as session:
        session.run("MATCH (n:ENTRY {id: 'en:yogurts'}) SET n.is_external = true").consume()
    entry = client.get(url).json()
    assert entry["isExternal"]
    entry.update(mainLanguage="fr", isExternal=False)
    assert client.post(url, json=entry).status_code == 400
    assert client.get(url).json()["isExternal"]


@pytest.mark.parametrize("reuse_id", [False, True])
def test_delete_rejects_stale_confirmation(client, reuse_id):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch"
    entry_url = f"{url}/entry/en:yogurts"
    delete_url = f"{url}/nodes/en:yogurts"
    entry = client.get(entry_url).json()
    assert entry["modified"] is None
    headers = {"If-Match": '"null"'}
    entry["mainLanguage"] = "fr"
    assert client.post(entry_url, json=entry).status_code == 200
    if not reuse_id:
        assert client.delete(delete_url, headers=headers).status_code == 409
        return

    replacement = {"name": "Yogurts", "main_language_code": "en"}
    assert client.post(f"{url}/entry", json=replacement).status_code == 201
    assert client.delete(delete_url, headers=headers).status_code == 412
    modified = client.get(entry_url).json()["modified"]
    assert client.delete(delete_url, headers={"If-Match": f'"{modified}"'}).status_code == 200


def test_standalone_children_invalidate_delete(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch"
    entry = f"{url}/entry/en:yogurts"
    delete = f"{url}/nodes/en:yogurts"
    assert client.get(entry).json()["modified"] is None
    response = client.post(f"{entry}/children", json=["en:meat"])
    assert response.status_code == 200
    assert client.delete(delete, headers={"If-Match": '"null"'}).status_code == 412
    assert client.get(entry).json()["modified"] is not None
    assert client.delete(delete, headers={"If-Match": response.headers["etag"]}).status_code == 200


def test_delete_with_whole_second_version(client):
    _upload_taxonomy(client)
    with graph_db.SyncTransactionCtx() as session:
        session.run("MATCH (n:ENTRY {id: 'en:yogurts'}) SET n.modified = 1796126400.0").consume()
    url = "/test_taxonomy/test_branch/nodes/en:yogurts"
    assert client.delete(url, headers={"If-Match": '"1796126400"'}).status_code == 200


def test_rename_cannot_make_entry_its_own_child(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts"
    entry = client.get(url).json()
    children = [row[0] for row in client.get(f"{url}/children").json()]
    entry["mainLanguage"] = "fr"
    entry["childChanges"] = {"original": children, "updated": children + ["fr:yaourts"]}
    assert client.post(url, json=entry).status_code == 400
    assert client.get(url).json()["mainLanguage"] == "en"


def test_child_version_after_clock_rollback(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry/en:yogurts"
    with graph_db.SyncTransactionCtx() as session:
        session.run("MATCH (n:ENTRY {id: 'en:yogurts'}) SET n.modified = 4102444800.0").consume()
    stale = client.get(url).json()
    response = client.post(f"{url}/children", json=["en:meat"])
    assert response.status_code == 200
    current = client.get(url).json()
    assert current["modified"] > stale["modified"]
    assert response.headers["etag"] == f'"{current["modified"]}"'
    changes = {"original": ["en:meat"], "updated": []}
    assert client.post(url, json=dict(stale, childChanges=changes)).status_code == 409
    saved = client.post(url, json=dict(current, childChanges=changes))
    assert saved.status_code == 200
    assert saved.json()["modified"] > current["modified"]
    assert client.get(url).json()["modified"] == saved.json()["modified"]


def test_swapped_child_ids_invalidate_parent_edit(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/entry"
    parent = client.get(f"{url}/en:yogurts").json()
    children = [row[0] for row in client.get(f"{url}/en:yogurts/children").json()]
    for old, new in [
        ("banana-yogurts", "temporary"),
        ("lemon-yogurts", "banana-yogurts"),
        ("temporary", "lemon-yogurts"),
    ]:
        child = client.get(f"{url}/en:{old}").json()
        child["tags"]["tags_en"] = [new]
        assert client.post(f"{url}/en:{old}", json=child).status_code == 200

    updated = [child for child in children if child != "en:banana-yogurts"]
    parent["childChanges"] = {"original": children, "updated": updated}
    assert client.post(f"{url}/en:yogurts", json=parent).status_code == 409


def test_child_transfer_invalidates_parent_delete(client):
    _upload_taxonomy(client)
    url = "/test_taxonomy/test_branch/nodes"
    assert client.delete(f"{url}/en:passion-fruit-yogurts").status_code == 200
    assert client.delete(f"{url}/en:yogurts", headers={"If-Match": '"null"'}).status_code == 412
    children = client.get("/test_taxonomy/test_branch/entry/en:yogurts/children").json()
    assert "fr:yaourts-au-fruit-de-la-passion-alleges" in [row[0] for row in children]


@pytest.mark.parametrize(
    "operation, expected_parents",
    [
        ("rename", ["en:renamed"]),
        ("delete", []),
        ("transfer", ["en:meat"]),
        ("detach", []),
        ("attach", ["en:meat"]),
    ],
)
def test_parent_changes_advance_child_version(client, operation, expected_parents):
    _upload_taxonomy(client)
    base = "/test_taxonomy/test_branch"
    parent = "en:beef" if operation == "transfer" else "en:meat"
    child = "en:roast-beef" if operation == "transfer" else "en:beef"
    if operation == "attach":
        child = "en:vegetable"
    with graph_db.SyncTransactionCtx() as session:
        session.run(
            "MATCH (n:ENTRY {id: $id}) SET n.children_modified = 4102444800.0", id=child
        ).consume()
    url = f"{base}/entry/{parent}"
    if operation == "rename":
        entry = client.get(url).json()
        entry["tags"]["tags_en"] = ["renamed"]
        assert client.post(url, json=entry).status_code == 200
    elif operation in ("delete", "transfer"):
        assert client.delete(f"{base}/nodes/{parent}").status_code == 200
    else:
        children = [row[0] for row in client.get(f"{url}/children").json()]
        if operation == "attach":
            children.append(child)
        else:
            children.remove(child)
        assert client.post(f"{url}/children", json=children).status_code == 200

    assert client.get(f"{base}/entry/{child}/parents").json() == expected_parents
    assert client.get(f"{base}/entry/{child}").json()["modified"] > 4102444800.0
    headers = {"If-Match": '"4102444800"'}
    assert client.delete(f"{base}/nodes/{child}", headers=headers).status_code == 412
