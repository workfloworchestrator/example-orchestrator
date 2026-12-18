# Copyright 2019-2026 SURF, ESnet, GÉANT.
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Celery worker for the example orchestrator.

With ``EXECUTOR=celery`` the API only accepts requests and enqueues processes; this module is the
other half that actually runs workflows and tasks. It is imported by ``wsgi.py`` as well, because
``initialise_celery()`` registers the tasks and queue routing in the API process.

See https://workfloworchestrator.org/orchestrator-core/guides/scaling/ for the orchestrator-core
documentation this follows.
"""

from typing import Any
from uuid import UUID

from celery import Celery
from celery.signals import task_postrun
from orchestrator.core import app_settings
from orchestrator.core.db import db, init_database
from orchestrator.core.services.tasks import initialise_celery
from orchestrator.core.types import BroadcastFunc
from orchestrator.core.websocket import broadcast_process_update_to_websocket, init_websocket_manager
from orchestrator.core.websocket.websocket_manager import WebSocketManager
from structlog import get_logger

import db as example_orchestrator_db  # noqa: F401  Registers CustomerTable with ALL_DB_MODELS
import products  # noqa: F401  Registers SUBSCRIPTION_MODEL_REGISTRY entries
import workflows  # noqa: F401  Registers workflows in the worker process

logger = get_logger(__name__)


@task_postrun.connect
def cleanup_session_after_task(**kwargs: Any) -> None:
    """Close the scoped session after every task.

    psycopg3 starts an implicit transaction on any query. Workflow code can execute queries outside a
    ``transactional()`` block, and those transactions would otherwise stay idle-in-transaction until the
    connection is reused.
    """
    db.session.rollback()
    db.scoped_session.remove()


def process_broadcast_fn(process_id: UUID) -> None:
    """Publish process progress to the API's websocket clients through Redis."""
    try:
        broadcast_process_update_to_websocket(process_id)
    # Broadcasting is not critical to workflow completion, so a failure must never propagate.
    except Exception as exc:
        logger.exception("Failed to broadcast process update", process_id=str(process_id), error=str(exc))


class OrchestratorWorker(Celery):
    websocket_manager: WebSocketManager
    process_broadcast_fn: BroadcastFunc

    def on_init(self) -> None:
        init_database(app_settings)

        # Prepare the websocket broadcast used to keep the API/UI up to date while a workflow runs.
        # Redis connections are opened lazily by the broadcaster.
        self.websocket_manager = init_websocket_manager(app_settings)
        self.process_broadcast_fn = process_broadcast_fn


celery = OrchestratorWorker(
    f"{app_settings.SERVICE_NAME}-worker",
    broker=str(app_settings.CACHE_URI.get_secret_value()),
    include=["orchestrator.core.services.tasks"],
)

if app_settings.TESTING:
    celery.conf.update(backend=str(app_settings.CACHE_URI.get_secret_value()), task_ignore_result=False)
else:
    celery.conf.update(task_ignore_result=True)

celery.conf.update(
    result_expires=3600,
    worker_prefetch_multiplier=1,
    worker_send_task_event=True,
    task_send_sent_event=True,
)

initialise_celery(celery)
