"""Run the two trained deep-learning models on one image."""
import base64
import io
import threading

import numpy as np
from PIL import Image

from ml.common import ARTIFACTS, FRESHNESS_SIZE

VALIDATED_FRUITS = {"Apple", "Banana", "Orange"}
CONFIDENCE_THRESHOLD = 0.50
_lock = threading.Lock()


class ModelsUnavailable(RuntimeError):
    pass


class FoodRecognizer:
    """PyTorch ResNet-18."""

    def __init__(self, path=ARTIFACTS / "food_resnet18.pt"):
        import torch
        from torchvision import models, transforms

        if not path.exists():
            raise ModelsUnavailable(f"Missing {path.name}. Run: python -m ml.train_food_torch")
        ckpt = torch.load(path, map_location="cpu", weights_only=True)
        self.torch, self.classes = torch, ckpt["classes"]
        self.model = models.resnet18()
        self.model.fc = torch.nn.Linear(self.model.fc.in_features, len(self.classes))
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.eval()
        size = ckpt["image_size"]
        self.transform = transforms.Compose([
            transforms.Resize((size, size)), transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])

    def predict(self, image: Image.Image, top=3):
        with self.torch.no_grad():
            probs = self.model(self.transform(image)[None]).softmax(1)[0]
        values, index = probs.topk(top)
        return [{"food": self.classes[int(i)], "confidence": float(v)} for v, i in zip(values, index)]


class FreshnessClassifier:
    """TensorFlow MobileNetV2 with a class activation map (CAM) for explainability."""

    def __init__(self, path=ARTIFACTS / "freshness_mobilenetv2.keras"):
        import tensorflow as tf

        if not path.exists():
            raise ModelsUnavailable(f"Missing {path.name}. Run: python -m ml.train_freshness_tf")
        model = tf.keras.models.load_model(path)
        self.backbone = next(l for l in model.layers if isinstance(l, tf.keras.Model))
        kernel, bias = model.get_layer("rotten").get_weights()
        self.kernel, self.bias = kernel[:, 0], float(bias[0])

    def predict(self, image: Image.Image):
        """Returns (probability_rotten, PNG data URI of the heat-map overlay)."""
        small = image.resize((FRESHNESS_SIZE, FRESHNESS_SIZE))
        x = np.asarray(small, "float32")[None] / 127.5 - 1.0
        features = self.backbone(x, training=False).numpy()[0]
        # Global average pooling + one dense layer, so the CAM is exact.
        cam = features @ self.kernel
        prob = float(1 / (1 + np.exp(-(cam.mean() + self.bias))))
        return prob, self._overlay(image, cam if prob >= 0.5 else -cam)

    @staticmethod
    def _overlay(image, cam):
        cam = np.maximum(cam, 0)
        cam = cam / (cam.max() + 1e-8)
        base = image.copy()
        base.thumbnail((480, 480))
        heat = np.asarray(Image.fromarray((cam * 255).astype("uint8")).resize(base.size, Image.BICUBIC), "float32") / 255
        colour = np.stack([np.clip(1.5 * heat, 0, 1), np.clip(1.5 * heat - 0.5, 0, 1), np.zeros_like(heat)], -1) * 255
        alpha = (0.6 * heat)[..., None]
        out = np.asarray(base, "float32") * (1 - alpha) + colour * alpha
        buf = io.BytesIO()
        Image.fromarray(out.astype("uint8")).save(buf, "JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


_food = _fresh = None


def analyze_image(image: Image.Image) -> dict:
    global _food, _fresh
    with _lock:
        _food = _food or FoodRecognizer()
        _fresh = _fresh or FreshnessClassifier()
        predictions = _food.predict(image)
        p_rotten, heatmap = _fresh.predict(image)
    top = predictions[0]
    return {"predictions": predictions,
            "food": top["food"] if top["confidence"] >= CONFIDENCE_THRESHOLD else None,
            "p_rotten": p_rotten, "heatmap": heatmap}
