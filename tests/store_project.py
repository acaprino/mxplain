"""The project under test, for the tests of its eval cases and of its host adapters.

MURO_PROJECT is the folder `mukade factory project unpack <slug>.mp` wrote and MURO_ROOT the factory/ directory in the Mukade checkout
(https://github.com/acaprino/mukade). The store workflow sets both when the project file is pushed. Without them
the modules that import this one are skipped: they read the unpacked project and import the factory.
"""
import json
import os
import sys
from pathlib import Path

import pytest

if not (os.environ.get("MURO_ROOT") and os.environ.get("MURO_PROJECT")):
    pytest.skip("set MURO_ROOT (the factory/ directory in the Mukade checkout) and MURO_PROJECT (the unpacked project file)",
                allow_module_level=True)
if os.environ["MURO_ROOT"] not in sys.path:
    sys.path.insert(0, os.environ["MURO_ROOT"])

from muro import parse_capabilities  # noqa: E402  (the import path is set just above)

PACKAGE = Path(os.environ["MURO_PROJECT"]).resolve()


def _json(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf-8"))


SLUG = _json("sources.json")["plugin"]["slug"]
RELEASE = PACKAGE / "release" / SLUG
CAPABILITIES = {capability.id: capability for capability in parse_capabilities(PACKAGE / "capabilities")}
ENTRIES = _json("entries.json")["entries"]
ROUTING_CASES = _json("eval-cases.json")["cases"]
TRIGGER_CASES = _json("trigger-eval-cases.json")["cases"] if (PACKAGE / "trigger-eval-cases.json").is_file() else []


def routes(case):
    """The answers a case accepts: the expected one, then its alternatives."""
    return [case["expect"], *case.get("alternatives", [])]
