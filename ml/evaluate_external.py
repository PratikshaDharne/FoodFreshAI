"""Score the freshness model on photos from a completely different source.

Crops every labelled fruit from the external YOLO-format test set.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from tensorflow import keras

from ml.common import ARTIFACTS, DATA, FRESHNESS_SIZE
from ml.train_freshness_tf import metrics_for


def main():
    root = DATA / "external_test"
    crops, labels = [], []
    for label_file in sorted((root / "labels" / "test").glob("*.txt")):
        image = Image.open(root / "images" / "test" / f"{label_file.stem}.jpg").convert("RGB")
        w, h = image.size
        for line in label_file.read_text().splitlines():
            values = [float(v) for v in line.split()]
            cls, coords = int(values[0]), values[1:]
            if len(coords) == 4:  # box
                cx, cy, bw, bh = coords
                box = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            else:  # polygon
                box = (min(coords[::2]), min(coords[1::2]), max(coords[::2]), max(coords[1::2]))
            crop = image.crop((box[0] * w, box[1] * h, box[2] * w, box[3] * h))
            if min(crop.size) < 32:
                continue
            crops.append(np.asarray(crop.resize((FRESHNESS_SIZE, FRESHNESS_SIZE)), "float32"))
            labels.append(int(cls >= 3))
    model = keras.models.load_model(ARTIFACTS / "freshness_mobilenetv2.keras")
    p = model.predict(np.stack(crops), verbose=0).ravel()
    result = metrics_for(np.array(labels), p)
    result["majority_class_accuracy"] = float(max(np.mean(labels), 1 - np.mean(labels)))
    path = ARTIFACTS / "freshness_metrics.json"
    report = json.loads(path.read_text())
    report["external_test"] = result
    path.write_text(json.dumps(report, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
