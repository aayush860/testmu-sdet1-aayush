"""Root conftest: puts ui/src and api/src on sys.path so tests import
framework code as `from pages.login_page import LoginPage` and
`from clients.dispatcher import APIDispatcher`."""

import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "ui" / "src"))
sys.path.insert(0, str(HERE / "api" / "src"))
