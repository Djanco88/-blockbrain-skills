"""Runs scripts/check_workbook.py for commands that still use this earlier path.

Temporary (added 2026-11-24): keeps conversations started before the checker moved working. Remove with
VCAP-577 once calls to this path reach zero.
"""

import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts" / "check_workbook.py"), run_name="__main__")
