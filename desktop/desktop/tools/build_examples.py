"""Generate the bundled editable example from the same model used by the app.

Run from the repository root:
    .venv\\Scripts\\python.exe desktop\\tools\\build_examples.py
"""

from __future__ import annotations

import sys
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

from iprouter_ui.topology import load_project_file, sample_project, save_project_file, validate_project


def main() -> None:
    destination = DESKTOP / "examples" / "dual_router_6_nodes.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    target = save_project_file(sample_project(), destination)
    loaded = load_project_file(target)
    assert len(loaded.devices) == 6 and len(loaded.links) == 5 and len(loaded.routes) == 2
    assert validate_project(loaded) == []
    print(f"Wrote {target} ({target.stat().st_size} bytes); 6 devices, 5 links, 2 routes")


if __name__ == "__main__":
    main()
