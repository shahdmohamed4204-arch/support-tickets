from abc import ABC, abstractmethod

from app.schemas import Category, Priority


class BaseClassifier(ABC):
    @abstractmethod
    def classify(self, text: str, image: bytes | None = None) -> tuple[Category, Priority]:
        ...

    def classify_many(self, texts: list[str]) -> list[tuple[Category, Priority]]:
        return [self.classify(t) for t in texts]

class KeywordClassifier(BaseClassifier):
    def classify(self, text: str, image: bytes | None = None) -> tuple[Category, Priority]:
        text = text.lower()
        if any(w in text for w in ("refund", "charged", "invoice", "payment")):
            category = Category.BILLING
        elif any(w in text for w in ("error", "crash", "bug", "not working")):
            category = Category.TECHNICAL
        else:
            category = Category.GENERAL

        urgent = any(w in text for w in ("urgent", "asap", "immediately"))
        return category, Priority.HIGH if urgent else Priority.MEDIUM