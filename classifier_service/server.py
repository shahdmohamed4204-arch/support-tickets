from concurrent import futures

import grpc

from classifier_service.classifier import classify
from protos import classifier_pb2, classifier_pb2_grpc


class ClassifierService(classifier_pb2_grpc.ClassifierServicer):
    def Classify(self, request, context):
        if not request.text.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT, "text must not be empty"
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
        category, priority = classify(request.text)
        return classifier_pb2.ClassifyResponse(
            category=category, priority=priority
        )


def serve(port: int = 50051) -> None:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    classifier_pb2_grpc.add_ClassifierServicer_to_server(
        ClassifierService(), server
    )
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    print(f"Classifier service listening on port {port}")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()