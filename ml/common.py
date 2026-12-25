"""Settings and helpers shared by training and inference."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "ml" / "artifacts"
DATA = ROOT / "data"

FRESHNESS_SIZE = 160
FOOD_SIZE = 128
SEED = 42

FOODS = [
    "Apple", "Avocado", "Banana", "Carrot", "Cauliflower", "Cherry", "Corn", "Cucumber",
    "Eggplant", "Grape", "Guava", "Kiwi", "Lemon", "Mango", "Mushroom", "Onion", "Orange",
    "Papaya", "Peach", "Pear", "Pepper", "Pineapple", "Plum", "Pomegranate", "Potato",
    "Strawberry", "Tomato", "Watermelon",
]

_AUGMENT_PREFIX = re.compile(r"^.*?(?=Screen ?Shot)", re.IGNORECASE)


def source_id(filename: str) -> str:
    """Original photo behind an augmented copy (rotated_by_15_Screen Shot ...)."""
    return _AUGMENT_PREFIX.sub("", Path(filename).name).lower()


def list_freshness_images(folder: Path):
    """[(path, is_rotten, fruit, source_id)] from the fresh/rotten dataset."""
    rows = []
    for path in sorted(folder.rglob("*")):
        label = path.parent.name.lower()
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            continue
        if not label.startswith(("fresh", "rotten")):
            continue
        rotten = int(label.startswith("rotten"))
        fruit = next((f for f in ("Apple", "Banana", "Orange") if f.lower() in label), None)
        if fruit:
            rows.append((str(path), rotten, fruit, f"{label}/{source_id(path.name)}"))
    return rows


def split_by_source(rows, val=0.15, test=0.15, seed=SEED):
    """Split so that all augmented copies of one photo stay in the same split."""
    import random

    groups = sorted({r[3] for r in rows})
    random.Random(seed).shuffle(groups)
    n_test, n_val = int(len(groups) * test), int(len(groups) * val)
    test_g, val_g = set(groups[:n_test]), set(groups[n_test:n_test + n_val])
    return (
        [r for r in rows if r[3] not in test_g and r[3] not in val_g],
        [r for r in rows if r[3] in val_g],
        [r for r in rows if r[3] in test_g],
    )
