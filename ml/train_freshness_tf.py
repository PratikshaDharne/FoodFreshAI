"""Freshness classifier (fresh vs rotten) - TensorFlow / Keras, MobileNetV2 transfer learning.

    python -m ml.train_freshness_tf --data data/freshness --weights imagenet
"""
import argparse
import json
from pathlib import Path

import numpy as np
import tensorflow as tf
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score

from ml.common import ARTIFACTS, DATA, FRESHNESS_SIZE, SEED, list_freshness_images, split_by_source

BATCH = 48


def load_image(path, label):
    img = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
    img = tf.image.resize(img, (FRESHNESS_SIZE, FRESHNESS_SIZE))
    return tf.cast(img, tf.uint8), label


def augment(img, label):
    img = tf.cast(img, tf.float32)
    img = tf.image.random_flip_left_right(img)
    img = tf.image.random_flip_up_down(img)
    img = tf.image.random_brightness(img, 35.0)
    img = tf.image.random_contrast(img, 0.7, 1.3)
    img = tf.image.random_saturation(img, 0.7, 1.3)
    scale = tf.random.uniform([], 0.75, 1.0)
    side = tf.cast(scale * FRESHNESS_SIZE, tf.int32)
    img = tf.image.random_crop(img, (side, side, 3))
    img = tf.image.resize(img, (FRESHNESS_SIZE, FRESHNESS_SIZE))
    return tf.clip_by_value(img, 0, 255), label


def make_dataset(rows, training):
    ds = tf.data.Dataset.from_tensor_slices(([r[0] for r in rows], [float(r[1]) for r in rows]))
    ds = ds.map(load_image, num_parallel_calls=tf.data.AUTOTUNE).cache()
    if training:
        ds = ds.shuffle(len(rows), seed=SEED).map(augment, num_parallel_calls=tf.data.AUTOTUNE)
    else:
        ds = ds.map(lambda x, y: (tf.cast(x, tf.float32), y))
    return ds.batch(BATCH).prefetch(tf.data.AUTOTUNE)


def build_model(weights):
    base = tf.keras.applications.MobileNetV2(
        input_shape=(FRESHNESS_SIZE, FRESHNESS_SIZE, 3), include_top=False,
        weights="imagenet" if weights == "imagenet" else None)
    if weights not in ("imagenet", "none"):
        base.load_weights(weights)
    base.trainable = False
    inputs = tf.keras.Input((FRESHNESS_SIZE, FRESHNESS_SIZE, 3))
    x = tf.keras.layers.Rescaling(1 / 127.5, offset=-1)(inputs)
    # Keep BatchNorm in inference mode while fine-tuning.
    x = base(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="pool")(x)
    x = tf.keras.layers.Dropout(0.3)(x)
    outputs = tf.keras.layers.Dense(1, activation="sigmoid", name="rotten")(x)
    return tf.keras.Model(inputs, outputs, name="freshness_mobilenetv2"), base


def metrics_for(y, p):
    pred = (p >= 0.5).astype(int)
    precision, recall, f1, _ = precision_recall_fscore_support(y, pred, average="binary", zero_division=0)
    return {"samples": int(len(y)), "accuracy": float((pred == y).mean()), "precision": float(precision),
            "recall": float(recall), "f1": float(f1), "roc_auc": float(roc_auc_score(y, p)),
            "confusion_matrix": confusion_matrix(y, pred, labels=[0, 1]).tolist()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(DATA / "freshness"))
    ap.add_argument("--weights", default="imagenet", help="imagenet | none | path to a no-top .h5")
    ap.add_argument("--head-epochs", type=int, default=3)
    ap.add_argument("--finetune-epochs", type=int, default=4)
    args = ap.parse_args()
    tf.keras.utils.set_random_seed(SEED)

    rows = list_freshness_images(Path(args.data))
    if not rows:
        raise SystemExit(f"No images in {args.data}. Run scripts/download_data.py first.")
    train, val, test = split_by_source(rows)
    print(f"train={len(train)} val={len(val)} test={len(test)}")
    train_ds, val_ds, test_ds = make_dataset(train, True), make_dataset(val, False), make_dataset(test, False)

    model, base = build_model(args.weights)
    out = str(ARTIFACTS / "freshness_mobilenetv2.keras")
    callbacks = [tf.keras.callbacks.ModelCheckpoint(out, save_best_only=True, monitor="val_loss")]

    def fit(lr, epochs, initial):
        model.compile(tf.keras.optimizers.Adam(lr), "binary_crossentropy", metrics=["accuracy"])
        return model.fit(train_ds, validation_data=val_ds, epochs=epochs, initial_epoch=initial,
                         callbacks=callbacks, verbose=2).history

    history = fit(1e-3, args.head_epochs, 0)
    base.trainable = True
    for layer in base.layers[:-40]:
        layer.trainable = False
    fine = fit(3e-5, args.head_epochs + args.finetune_epochs, args.head_epochs)
    for key in history:
        history[key] += fine[key]

    best = tf.keras.models.load_model(out)
    p = best.predict(test_ds, verbose=0).ravel()
    y = np.array([r[1] for r in test])
    report = {"framework": "TensorFlow " + tf.__version__, "architecture": "MobileNetV2 (transfer learning)",
              "split": {"train": len(train), "val": len(val), "test": len(test), "grouped_by_source_photo": True},
              "test": metrics_for(y, p), "history": {k: [float(v) for v in vs] for k, vs in history.items()}}
    (ARTIFACTS / "freshness_metrics.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report["test"], indent=2))


if __name__ == "__main__":
    main()
