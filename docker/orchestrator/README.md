# Orchestrator

This directory configures the orchestrator service through:
- `entrypoint.sh`: the container entrypoint
- `orchestrator.env`: default environment variables to set
- `.bashrc`: configuration for opening a shell
- `is_healthy.py`: defines a docker compose health check

## Configuration options

### Orchestrator

You can override the orchestrator's environment variables as described in `./docker/overrides/configuration.md`.

`EXECUTOR=celery` (the default) splits the application into two services: `orchestrator` handles the
REST/GraphQL/websocket API and enqueues processes, and `orchestrator-worker` executes them. Both use
the same environment file, so overrides apply to both.

### Celery worker

The worker listens on all four orchestrator-core queues by default:

```dotenv
WORKER_QUEUES=new_tasks,resume_tasks,new_workflows,resume_workflows
WORKER_CONCURRENCY=2
WORKER_LOG_LEVEL=INFO
```

The worker does not hot-reload code; recreate `orchestrator-worker` after changing workflows,
products or services:

```sh
docker compose up -d --force-recreate orchestrator-worker
```

### Search and Embeddings

The default configuration is set up to provide structured/fuzzy search without the need for embeddings.

For more powerful search capabilities, consult `./docker/embeddings/README.md` on how to set up embeddings.

## Development

### Testing orchestrator-core upgrades

The below instructions are for testing changes that require recreating the orchestrator docker compose service, such as:
- updates to the `ghcr.io/workfloworchestrator/orchestrator-core` image
- changes to the entrypoint.sh
- changes to pyproject.toml

#### 1. Start clean and up to date

Stop containers and remove all volumes:

```sh
docker compose down --volumes
```

Pull the latest images, ensure all of them are built, and start the containers:

```sh
docker compose pull && docker compose build && docker compose up
```

So far everything should work out of the box, if not then there are pre-existing issues that should be resolved.

#### 2. Make your changes

Now you can make your changes, for example temporarily using a pre-release of the orchestrator-core by changing `.env` to:

```
ORCH_BACKEND_TAG=ghcr.io/workfloworchestrator/orchestrator-core:edge
```

You can also make changes to pyproject.toml/uv.lock or entrypoint.sh (in this folder)

#### 3. Recreate the container

To test the changes from step 2, run:

```
docker compose up -d --force-recreate orchestrator orchestrator-worker
```

Inspect the results in your other terminal where `docker compose up` is running.

If needed, make changes or fixes and re-run the above command.
