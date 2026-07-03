"""Repo-root conftest: registers the failure-explainer pytest plugin.

The plugin (hook) lives in task1-testdirectory — it's test-framework
integration. The LLM side it calls lives in task3-testfailureengine.
Both directories go on sys.path so the plugin and its imports resolve.
"""

import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "task1-testdirectory"))
sys.path.insert(0, str(HERE / "task3-testfailureengine"))

pytest_plugins = ["failure_explainer_plugin", "report_style_plugin"]
