import grpc
import pytest

from classifier_service.image_classifier import ImageClassifier, pick_category
from classifier_service.server import ClassifierService
from protos import classifier_pb2


class FakeImageClassifier(ImageClassifier):
    def __init__(self, category=None, invalid=False):
        self._category = category
        self._invalid = invalid
        self.calls = 0

    def category(self, image):
        self.calls += 1
        if self._invalid:
            raise ValueError("invalid image")
        return self._category


class AbortError(Exception):
    pass


class FakeContext:
    def abort(self, code, details):
        raise AbortError((code, details))


def _classify(service, **fields):
    return service.Classify(classifier_pb2.ClassifyRequest(**fields), FakeContext())


def test_pick_category_uses_top_label():
    scores = {
        "a screenshot of an error message": 0.9,
        "an invoice or payment receipt": 0.05,
        "something else": 0.05,
    }
    assert pick_category(scores) == "technical"


def test_pick_category_ignores_low_confidence_and_something_else():
    low = {"a screenshot of an error message": 0.4, "something else": 0.3}
    other = {"something else": 0.8, "an invoice or payment receipt": 0.2}
    assert pick_category(low) is None
    assert pick_category(other) is None


def test_image_refines_general_text():
    service = ClassifierService(FakeImageClassifier("technical"))
    response = _classify(service, text="hello there", image=b"x")
    assert response.category == "technical"


def test_text_keywords_win_over_image():
    fake = FakeImageClassifier("technical")
    response = _classify(ClassifierService(fake), text="I need a refund", image=b"x")
    assert response.category == "billing"
    assert fake.calls == 0


def test_image_is_not_used_when_absent():
    fake = FakeImageClassifier("technical")
    response = _classify(ClassifierService(fake), text="hello there")
    assert response.category == "general"
    assert fake.calls == 0


def test_invalid_image_is_rejected():
    service = ClassifierService(FakeImageClassifier(invalid=True))
    with pytest.raises(AbortError) as excinfo:
        _classify(service, text="hello there", image=b"not an image")
    assert excinfo.value.args[0][0] == grpc.StatusCode.INVALID_ARGUMENT