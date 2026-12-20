import sys
from pathlib import Path
import pytest


def main() -> int:
    project_root = Path(__file__).resolve().parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    tests_dir = project_root / "tests"
    return int(pytest.main(["-v", str(tests_dir)]))


if __name__ == "__main__":
    raise SystemExit(main())