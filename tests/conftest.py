"""Cấu hình pytest dùng chung: fixture `load` và tự bỏ qua test `game`."""
from pathlib import Path

import pytest

from common import DATA_DIR, load_json

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def load():
    """Trả về hàm đọc `tests/fixtures/<name>` (JSON)."""
    def _load(name):
        return load_json(FIXTURES / name)
    return _load


def pytest_collection_modifyitems(config, items):
    if (DATA_DIR / "entities" / "events.json").exists():
        return
    skip_game = pytest.mark.skip(reason="không có dữ liệu game thật ở DATA_DIR")
    for item in items:
        if "game" in item.keywords:
            item.add_marker(skip_game)
