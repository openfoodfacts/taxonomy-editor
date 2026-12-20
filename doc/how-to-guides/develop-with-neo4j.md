# Developing with Neo4j

Run the commands in this guide from the repository root, where `docker-compose.yml` is located.

## Launching the database

Start Neo4j Community Edition 5.14.0 with Docker Compose.

```bash
docker compose up -d neo4j
```

The development service enables APOC and binds the browser to <http://localhost:7474/> and Bolt to `bolt://localhost:7687` by default. Authentication is disabled for local development. Keep both ports bound to localhost.

Stop Neo4j with `docker compose stop neo4j`. The `neo4j-data` volume keeps your database between runs.

### Resetting the development database

Removing the volume permanently deletes the database. Only do this for a disposable local instance. Remove the stopped container first, then identify the volume for this Compose project.

```bash
docker compose stop neo4j
docker compose rm neo4j
docker volume ls --filter label=com.docker.compose.volume=neo4j-data
```

For the default project name, the volume is usually `taxonomy-editor_neo4j-data`. Pass the exact volume name for your project to `docker volume rm`. Docker Compose recreates the volume the next time you start Neo4j.

## Importing data into Neo4j

### Import sample data

Start Neo4j and use an empty local development database for the sample. Create a virtual environment and run the loader from the repository root.

On macOS or Linux:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install neo4j
python backend/sample/load.py --url bolt://localhost:7687 backend/sample/test-neo4j.json
```

In Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install neo4j
.\.venv\Scripts\python.exe backend/sample/load.py --url bolt://localhost:7687 backend/sample/test-neo4j.json
```

Running the environment's interpreter directly works without changing your PowerShell execution policy. If your policy allows scripts, you can also activate the environment with `.\.venv\Scripts\Activate.ps1` and run the same `python` commands as on macOS or Linux.

If you want to replace existing sample data, add `--reset` to the loader command. This deletes the existing graph before importing and prompts for confirmation when the database contains nodes. See `python backend/sample/load.py --help` for the available options.

Open the Neo4j Browser at <http://localhost:7474/> to inspect the imported taxonomy.

### Import other data

Docker Compose mounts the host's `neo4j/import/` directory at `/var/lib/neo4j/import` in the container. Use this location for files you want to access from a Neo4j import command running inside the container. For the supported formats and commands, see [Neo4j's Docker import documentation](https://neo4j.com/docs/operations-manual/5/docker/operations/#docker-neo4j-import).

## Connecting from your application

From a Python environment on the host, use `bolt://localhost:7687`. From another service on the same Compose network, use `bolt://neo4j:7687`.
