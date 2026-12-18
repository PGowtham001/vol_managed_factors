"""Download the factor files and compare them with the vintage behind the saved results."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from volman import data  # noqa: E402

if __name__ == "__main__":
    changed = data.check_manifest(data.download(force="--force" in sys.argv))
    if changed:
        print("These files have been revised since the saved results, so numbers may differ slightly:")
        print("\n".join("  " + c for c in changed))
    else:
        print("All files match data/manifest.json.")
