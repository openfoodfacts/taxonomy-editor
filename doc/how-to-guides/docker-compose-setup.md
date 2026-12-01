# Docker Compose setup

The Docker Compose setup provides the services required to run the Taxonomy Editor locally. The main services are:

- **Neo4j:** The graph database used to store taxonomy data.
- **API (`taxonomy_api`):** A FastAPI application that provides the backend API.
- **Nginx (`taxonomy_frontend`):** Acts as the frontend reverse proxy and routes requests to the appropriate services.
- **Node (`taxonomy_node`):** In development mode (`dev.yml`), this service runs the React development server.

## Nginx routing

Nginx routes requests based on their hostname:

- Requests to `api.xxx` are forwarded to the FastAPI application.
- Requests to `ui.xxx` are:
  - Forwarded to the React development server in development mode.
  - Served as static files from the image in production. These files are built during the Docker image build process.

The difference between development and production routing is managed through the `PROD_UI_SUFFIX` environment variable, which adds a suffix to the production virtual server configuration. See `conf/nginx.conf` for details.

## Development user permissions

In development mode, it is important to use the same UID and GID for the users inside Docker containers and the local developer. This helps avoid file ownership and permission problems.

This is configured using the following environment variables:

- `USER_UID`: The developer's user ID.
- `USER_GID`: The developer's group ID.

## Neo4j development configuration

The Docker Compose configuration uses the `neo4j:5.14.0-community` image.

The following settings are used for local development:

- **Authentication:** `NEO4J_AUTH=none` disables authentication.
- **HTTP port:** Port `7474` is used to access Neo4j Browser.
- **Bolt port:** Port `7687` is used by applications to connect to Neo4j.
- **Port binding:** Both ports are bound to `127.0.0.1` by default. The host bindings can be configured using `NEO4J_ADMIN_EXPOSE` and `NEO4J_BOLT_EXPOSE`.
- **Data storage:** The named volume `neo4j-data` is mounted at `/data` to persist database data.
- **Import directory:** The local `./neo4j/import` directory is mounted at `/var/lib/neo4j/import` inside the container.

> **Security warning:** Authentication is disabled in the development configuration. Do not expose Neo4j ports publicly or use this configuration for a publicly accessible database.
