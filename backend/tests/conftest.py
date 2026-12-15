import os
import tempfile

# Must run before any app module is imported.
_tmp = tempfile.mkdtemp()
os.environ["MOCK_MODE"] = "true"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["CACHE_DIR"] = f"{_tmp}/cache"
os.environ["DEBATES_PER_IP_PER_DAY"] = "1000"
