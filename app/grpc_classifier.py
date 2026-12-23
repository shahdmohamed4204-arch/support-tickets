import grpc

from app.classifier import BaseClassifier
from app.schemas import Category, Priority
from protos import classifier_pb2, classifier_pb2_grpc
from app.utils import retry

class ClassifierUnavailableError(Exception):
    pass


class GrpcClassifier(BaseClassifier):
    def __init__(self, address: str, timeout: float = 2.0):
        channel = grpc.insecure_channel(address)
        self._stub = classifier_pb2_grpc.ClassifierStub(channel)
        self._timeout = timeout

    @retry(times=3, delay=0.2, exceptions=(ClassifierUnavailableError,))
    def classify(self, text: str) -> tuple[Category, Priority]:
        try:
            response = self._stub.Classify(
                classifier_pb2.ClassifyRequest(text=text),
                timeout=self._timeout,
            )
        except grpc.RpcError as exc:
            if isinstance(exc, grpc.Call) and exc.code() in (
                grpc.StatusCode.UNAVAILABLE,
                grpc.StatusCode.DEADLINE_EXCEEDED,
            ):
                raise ClassifierUnavailableError(
                    "Classifier service is unavailable"
                ) from exc
            raise
        return Category(response.category), Priority(response.priority)