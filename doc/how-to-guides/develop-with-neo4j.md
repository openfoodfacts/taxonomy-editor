# Developing with Neo4j

We provide a simple Docker Compose setup to make Neo4j available locally on your machine.

## Launching the database

To start the database, run the following command from the project root:

```bash
docker compose up neo4j
```

The Neo4j database will be available at `localhost:7687` using the Bolt protocol.

You can also access the Neo4j Browser at http://localhost:7474/.

The development configuration uses the `neo4j:5.14.0-community` image.

> **Security warning:** The development configuration sets `NEO4J_AUTH=none`, which disables authentication. The HTTP and Bolt ports are bound to `127.0.0.1` by default. Do not expose these ports publicly or use this configuration for a publicly accessible database.

The host port bindings can be configured using the `NEO4J_ADMIN_EXPOSE` and `NEO4J_BOLT_EXPOSE` environment variables.

To stop the database, press `Ctrl+C` in the terminal where Neo4j is running, or run `docker compose stop` in another terminal.

### Removing database data

To remove the Neo4j container and its data, run:

```bash
docker compose rm -sf neo4j
docker volume rm taxonomy-editor_neo4j-data
```

The volume name may be different. Check the actual name with:

```bash
docker volume ls
```

> **Warning:** Removing the named volume permanently deletes the database data stored in it. Back up any data you want to keep before removing the volume. Stopping or removing the container alone does not delete the named volume.

## Importing data into the Neo4j database

### Import sample data

The file `backend/sample/test-neo4j.json` contains sample data for developers.

To load it:

1. Make sure the Neo4j database is running:

   ```bash
   docker compose up -d neo4j
   ```

2. Create a local Python virtual environment if you do not already have one:

   ```bash
   python -m venv .venv
   ```

3. Activate the virtual environment.

   On Linux or macOS:

   ```bash
   source .venv/bin/activate
   ```

   On Windows PowerShell:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

4. Install the Neo4j Python driver if needed:

   ```bash
   python -m pip install neo4j
   ```

5. Load the sample data:

   ```bash
   cd backend/sample
   python load.py --reset test-neo4j.json
   ```

   > **Warning:** The `--reset` option deletes all existing nodes and relationships in the database before loading the sample data. Use it carefully if your database contains data you want to keep.

   To see other available options, run:

   ```bash
   python load.py --help
   ```

6. Open the Neo4j Browser at http://localhost:7474/ to explore the loaded data.

   After connecting to the database, click the `*` node type on the left to visualize the graph.

### Importing a generic file

If you want to import another data file (for example, to test a specific Neo4j capability), place the file inside the project's `neo4j/import` directory.

This directory is mounted inside the Neo4j container at:

```text
/var/lib/neo4j/import
```

For supported import procedures, refer to the [Neo4j documentation on importing data](https://neo4j.com/docs/operations-manual/current/import/).

For large initial imports, Neo4j provides the `neo4j-admin database import full` command. This is an administrative import operation that requires the target database to be offline. It is different from the Python sample-data loader described above.

> **Note:** Generic administrative imports have not been tested as part of this development setup. Check the Neo4j documentation for the requirements and procedure appropriate to your import format and database state. Do not run an offline administrative import against a running database.

## Use it locally

If you are using a local Python environment, the database will be accessible at `localhost:7687`.

## Use it in another Docker service

If you run another Docker service and want to access Neo4j, it will be available at `neo4j:7687`, provided that your container runs in the same Docker network (which should default to `taxonomy-editor_default`).
