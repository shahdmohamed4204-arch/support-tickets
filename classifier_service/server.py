from concurrent import futures

import grpc

from classifier_service.classifier import classify
from classifier_service.image_classifier import ClipImageClassifier, ImageClassifier
from protos import classifier_pb2, classifier_pb2_grpc


class ClassifierService(classifier_pb2_grpc.ClassifierServicer):
    def __init__(self, image_classifier: ImageClassifier | None = None):
        self._image_classifier = image_classifier or ClipImageClassifier()

    def warm_up(self) -> None:
        self._image_classifier.warm_up()

    def Classify(self, request, context):
        if not request.text.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT, "text must not be empty"
            )
        category, priority = classify(request.text)
        if category == "general" and request.HasField("image"):
            try:
                image_category = self._image_classifier.category(request.image)
            except ValueError:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "invalid image")
            category = image_category or category
        return classifier_pb2.ClassifyResponse(
            category=category, priority=priority
        )

    def ClassifyMany(self, request_iterator, context):
        for request in request_iterator:
            if not request.text.strip():
                context.abort(
                    grpc.StatusCode.INVALID_ARGUMENT, "text must not be empty"
                )
            category, priority = classify(request.text)
            yield classifier_pb2.ClassifyResponse(
                category=category, priority=priority
            )


def serve(port: int = 50051) -> None:
    service = ClassifierService()
    print("Loading image model...")
    service.warm_up()
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    classifier_pb2_grpc.add_ClassifierServicer_to_server(service, server)
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    print(f"Classifier service listening on port {port}")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()