"""Check project files without network access or third-party packages."""
import json
from pathlib import Path
import sys


def main():
    if sys.version_info < (3, 11):
        print("Python 3.11+ is required. Current: " + sys.version.split()[0])
        return 1
    root = Path(__file__).resolve().parents[1]
    required = ["PROJECT_BRIEF.md", "AGENTS.md", "README.md", "NOTES.md", "requirements.txt", ".gitignore"]
    for name in required:
        if not (root / name).is_file():
            print("Missing file: " + name)
            return 1
    try:
        settings = json.loads((root / "config/settings.json").read_text())
        costs = json.loads((root / "config/costs.json").read_text())
    except (OSError, ValueError) as error:
        print("Configuration error: " + str(error))
        return 1
    if settings.get("mode") != "paper":
        print("This project requires paper mode.")
        return 1
    if costs.get("verified") is not False:
        print("Cost verification has changed; review config/README.md.")
        return 1
    print("Project setup OK. Data layer and paper broker are implemented; real cost rules remain unverified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
