import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import settings  # noqa: E402


@pytest.fixture
def tables():
    """For tests on the real tables. The public repository leaves them out."""
    if not (settings.PROCESSED / "imports_monthly.csv").exists():
        pytest.skip("the government tables are not in this copy")
