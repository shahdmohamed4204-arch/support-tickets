import io
import threading

LABELS: dict[str, str | None] = {
    "a screenshot of an error message": "technical",
    "an invoice or payment receipt": "billing",
    "a photo of a damaged product": "general",
    "something else": None,
}
MIN_CONFIDENCE = 0.5


def pick_category(scores: dict[str, float],
                  min_confidence: float = MIN_CONFIDENCE) -> str | None:
    label, score = max(scores.items(), key=lambda item: item[1])
    if score < min_confidence:
        return None
    return LABELS.get(label)


class ImageClassifier:
    def warm_up(self) -> None:
        pass

    def category(self, image: bytes) -> str | None:
        raise NotImplementedError


class ClipImageClassifier(ImageClassifier):
    def __init__(self) -> None:
        self._pipeline = None
        self._lock = threading.Lock()

    def _load(self):
        with self._lock:
            if self._pipeline is None:
                from transformers import pipeline

                self._pipeline = pipeline(
                    "zero-shot-image-classification",
                    model="openai/clip-vit-base-patch32",
                )
        return self._pipeline

    def warm_up(self) -> None:
        self._load()

    def category(self, image: bytes) -> str | None:
        from PIL import Image, UnidentifiedImageError

        try:
            picture = Image.open(io.BytesIO(image)).convert("RGB")
        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError("invalid image") from exc
        results = self._load()(picture, candidate_labels=list(LABELS))
        return pick_category({r["label"]: r["score"] for r in results})