# Copyright 2019-2025 SURF, ESnet, GÉANT.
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


from orchestrator.core import OrchestratorCore
from orchestrator.core.settings import AppSettings

import celery_worker  # noqa: F401  Side-effects: initialises Celery for EXECUTOR=celery
import db  # noqa: F401  Side-effects: registers CustomerTable with ALL_DB_MODELS
import products  # noqa: F401  Side-effects
import workflows  # noqa: F401  Side-effects
from graphql_utils import CUSTOM_GRAPHQL_MODELS, custom_subscription_interface

app = OrchestratorCore(base_settings=AppSettings())
app.register_graphql(
    subscription_interface=custom_subscription_interface,
    graphql_models=CUSTOM_GRAPHQL_MODELS,
)
