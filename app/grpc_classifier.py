import grpc

from app.classifier import BaseClassifier
from app.schemas import Category, Priority
from protos import classifier_pb2, classifier_pb2_grpc


class GrpcClassifier(BaseClassifier):
    def __init__(self, address: str, timeout: float = 2.0):
        channel = grpc.insecure_channel(address)
        self._stub = classifier_pb2_grpc.ClassifierStub(channel)
        self._timeout = timeout

    def classify(self, text: str) -> tuple[Category, Priority]:
        response = self._stub.Classify(
            classifier_pb2.ClassifyRequest(text=text),
            timeout=self._timeout,
        )
        return Category(response.category), Priority(response.priority)