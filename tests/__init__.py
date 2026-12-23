import os

# Tests never talk to real services; give the app a throw-away JWT secret.
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production-use")
