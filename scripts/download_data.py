"""Download the public image datasets used for training (about 6 GB with git history trimmed)."""
import shutil
import subprocess
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
REPOS = {
    # target folder: (repo, sub-folder to keep)
    "fruits360": ("https://github.com/fruits-360/fruits-360-100x100.git", ""),
    "freshness": ("https://github.com/Bangkit-JKT2-D/fruits-fresh-rotten-classification.git", "Datasets"),
    "external_test": ("https://github.com/laoneya31/IAT360-Group-18.git", "datasets/fruit_freshness"),
}


def main():
    DATA.mkdir(exist_ok=True)
    for name, (url, sub) in REPOS.items():
        target = DATA / name
        if target.exists():
            print(f"{name}: already present")
            continue
        tmp = DATA / f"_{name}"
        subprocess.run(["git", "clone", "--depth", "1", url, str(tmp)], check=True)
        shutil.move(str(tmp / sub) if sub else str(tmp), str(target))
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"{name}: ready")


if __name__ == "__main__":
    main()
