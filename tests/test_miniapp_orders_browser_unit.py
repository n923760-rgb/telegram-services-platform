"""Run the actual Mini App orders controller with synthetic DOM/overview fixtures."""

import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def database():
    yield


def test_order_search_action_filter_reference_handoff_and_privacy():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the orders controller regression")
    subprocess.run(
        [node, "tests/miniapp_orders_browser.cjs"],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=20,
    )
