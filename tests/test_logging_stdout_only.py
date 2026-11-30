from __future__ import annotations

import logging
import sys
from collections.abc import Iterator

import pytest

from app.logging import configure_logging


@pytest.fixture
def root_logger() -> Iterator[logging.Logger]:
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield root
    root.handlers = handlers
    root.setLevel(level)


def test_logs_go_only_to_stdout_even_with_a_push_url_set(
    root_logger: logging.Logger, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOKI_PUSH_URL", "http://127.0.0.1:9/loki/api/v1/push")

    configure_logging("info")

    assert [type(h) for h in root_logger.handlers] == [logging.StreamHandler]
    assert root_logger.handlers[0].stream is sys.stdout
