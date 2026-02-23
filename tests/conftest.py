"""Shared pytest fixtures and configuration."""

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--live",
        action="store_true",
        default=False,
        help="Run tests that require live NTZ credentials",
    )


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    if not config.getoption("--live"):
        skip_live = pytest.mark.skip(reason="requires --live flag and live NTZ credentials")
        for item in items:
            if "live" in item.keywords:
                item.add_marker(skip_live)
