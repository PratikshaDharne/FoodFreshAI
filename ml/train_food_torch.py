"""Food recognition - PyTorch, ResNet-18 transfer learning.

Trains on Fruits-360 (studio photos on white) plus real fruit photos. The white
studio background is randomly replaced so the network cannot rely on it.

    python -m ml.train_food_torch --fruits360 data/fruits360/Training --real data/freshness
"""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

from ml.common import ARTIFACTS, DATA, FOOD_SIZE, FOODS, SEED, list_freshness_images, split_by_source

MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]


def food_of(folder_name: str):
    """'Apple Braeburn 1' -> 'Apple'. Returns None for classes we do not use."""
    words = folder_name.lower().split()
    first = words[0]
    if first in ("corn", "onion") and "husk" in words:
        return None
    if first in ("orange", "potato") and ("peeled" in words or "sweet" in words):
        return None
    return next((f for f in FOODS if f.lower() == first), None)


def collect(fruits360: Path, per_class: int):
    by_food = defaultdict(list)
    for folder in sorted(fruits360.iterdir()):
        food = food_of(folder.name)
        if food:
            by_food[food].append(sorted(folder.glob("*.jpg")))
    rng, rows = random.Random(SEED), []
    for food, variants in by_food.items():
        share = max(1, per_class // len(variants))
        for files in variants:
            rows += [(str(p), food, True) for p in rng.sample(files, min(share, len(files)))]
    return rows


def random_background(img: Image.Image) -> Image.Image:
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    mask = (a.min(axis=2) > 232)[..., None]
    h, w = a.shape[:2]
    top, bottom = np.random.uniform(0, 255, 3), np.random.uniform(0, 255, 3)
    bg = top + (bottom - top) * np.linspace(0, 1, h)[:, None, None]
    bg = bg + np.random.normal(0, np.random.uniform(0, 25), (h, w, 3))
    return Image.fromarray(np.clip(np.where(mask, bg, a), 0, 255).astype(np.uint8))


train_tf = transforms.Compose([
    transforms.RandomResizedCrop(FOOD_SIZE, scale=(0.55, 1.0)),
    transforms.RandomHorizontalFlip(), transforms.RandomRotation(25, fill=127),
    transforms.ColorJitter(0.35, 0.35, 0.3, 0.02), transforms.ToTensor(),
    transforms.Normalize(MEAN, STD)])
eval_tf = transforms.Compose([
    transforms.Resize((FOOD_SIZE, FOOD_SIZE)), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])


class FoodDataset(Dataset):
    def __init__(self, rows, classes, training):
        self.rows, self.training = rows, training
        self.index = {c: i for i, c in enumerate(classes)}

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        path, food, studio = self.rows[i]
        img = Image.open(path).convert("RGB")
        if self.training:
            if studio and random.random() < 0.7:
                img = random_background(img)
            return train_tf(img), self.index[food]
        return eval_tf(img), self.index[food]


def evaluate(model, loader, n):
    model.eval()
    cm = torch.zeros(n, n, dtype=torch.int64)
    with torch.no_grad():
        for x, y in loader:
            for t, p in zip(y, model(x).argmax(1)):
                cm[t, p] += 1
    support = cm.sum(1).clamp(min=1)
    recall = cm.diag() / support
    precision = cm.diag() / cm.sum(0).clamp(min=1)
    f1 = 2 * precision * recall / (precision + recall).clamp(min=1e-9)
    return {"samples": int(cm.sum()), "accuracy": float(cm.diag().sum() / cm.sum()),
            "macro_f1": float(f1.mean())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fruits360", default=str(DATA / "fruits360" / "Training"))
    ap.add_argument("--real", default=str(DATA / "freshness"))
    ap.add_argument("--weights", default="imagenet", help="imagenet | none | path to resnet18 .pth")
    ap.add_argument("--per-class", type=int, default=420)
    ap.add_argument("--real-per-class", type=int, default=900)
    ap.add_argument("--epochs", type=int, default=5)
    args = ap.parse_args()
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)

    studio = collect(Path(args.fruits360), args.per_class)
    random.Random(SEED).shuffle(studio)
    cut = int(len(studio) * 0.85)
    train, val = studio[:cut], studio[cut:]

    # Real photos: same source-grouped split as the freshness model.
    r_train, r_val, _ = split_by_source(list_freshness_images(Path(args.real)))
    rng = random.Random(SEED)
    for fruit in ("Apple", "Banana", "Orange"):
        pool = [(r[0], fruit, False) for r in r_train if r[2] == fruit]
        train += rng.sample(pool, min(args.real_per_class, len(pool)))
        pool = [(r[0], fruit, False) for r in r_val if r[2] == fruit]
        val += rng.sample(pool, min(150, len(pool)))

    classes = sorted({r[1] for r in train})
    print(f"classes={len(classes)} train={len(train)} val={len(val)}")

    weights = models.ResNet18_Weights.IMAGENET1K_V1 if args.weights == "imagenet" else None
    model = models.resnet18(weights=weights)
    if args.weights not in ("imagenet", "none"):
        model.load_state_dict(torch.load(args.weights, map_location="cpu", weights_only=True))
    model.fc = nn.Linear(model.fc.in_features, len(classes))
    frozen = (model.conv1, model.bn1, model.layer1, model.layer2)
    for module in frozen:
        module.requires_grad_(False)

    train_dl = DataLoader(FoodDataset(train, classes, True), 64, shuffle=True, num_workers=2)
    val_dl = DataLoader(FoodDataset(val, classes, False), 128, num_workers=2)
    counts = np.array([sum(r[1] == c for r in train) for c in classes])
    class_weights = torch.tensor(np.sqrt(counts.mean() / counts), dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=class_weights, label_smoothing=0.05)
    opt = torch.optim.AdamW([
        {"params": [*model.layer3.parameters(), *model.layer4.parameters()], "lr": 2e-4},
        {"params": model.fc.parameters(), "lr": 2e-3}], weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, args.epochs)

    history, best = [], -1.0
    for epoch in range(args.epochs):
        model.train()
        for module in frozen:
            module.eval()
        total = 0.0
        for x, y in train_dl:
            opt.zero_grad()
            loss = loss_fn(model(x), y)
            loss.backward()
            opt.step()
            total += loss.item() * len(y)
        sched.step()
        result = evaluate(model, val_dl, len(classes))
        history.append({"epoch": epoch + 1, "train_loss": total / len(train), **result})
        print(history[-1], flush=True)
        if result["accuracy"] >= best:
            best = result["accuracy"]
            torch.save({"state_dict": model.state_dict(), "classes": classes, "image_size": FOOD_SIZE},
                       ARTIFACTS / "food_resnet18.pt")

    report = {"framework": "PyTorch " + torch.__version__.split("+")[0],
              "architecture": "ResNet-18 (transfer learning)", "classes": classes,
              "split": {"train": len(train), "val": len(val)},
              "validation": max(history, key=lambda h: h["accuracy"]), "history": history}
    (ARTIFACTS / "food_metrics.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
