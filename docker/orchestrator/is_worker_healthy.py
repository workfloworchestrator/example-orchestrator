#!/usr/bin/env python

from celery import Celery
from orchestrator.core import app_settings

# Ping the workers through the broker without importing the full worker app (and all products
# and workflows) on every health check.
celery = Celery(broker=str(app_settings.CACHE_URI.get_secret_value()))

# Exit with status code >0 when no worker replies
if not celery.control.inspect(timeout=3).ping():
    raise SystemExit(1)
