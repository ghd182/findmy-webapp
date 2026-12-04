"""Pytest configuration.

`app/config.py` picks its config class from the FLASK_ENV environment variable
**at import time** (`config = get_config()` runs at module scope), and
`create_app()` then reads that already-resolved object. So FLASK_ENV has to be
set before anything imports `app`, which is exactly what a conftest is for.

Selecting `testing` gives us TestingConfig from app/config.py:
  * SQLALCHEMY_DATABASE_URI = sqlite:///:memory:  -> never touches data/app.db
  * WTF_CSRF_ENABLED = False
  * VAPID_ENABLED = False
  * the APScheduler background jobs are not registered or started
"""

import os

# Must happen before `import app` anywhere in the test session.
#
# Assigned unconditionally, NOT via setdefault: docker-compose and entrypoint.sh
# export FLASK_ENV=production, and an inherited value would leave setdefault
# inert. The suite would then run against ProductionConfig, whose
# SQLALCHEMY_DATABASE_URI is the real data/app.db and whose DATA_DIRECTORY holds
# live Apple credentials and .keys/.plist tracker key material.
os.environ["FLASK_ENV"] = "testing"
