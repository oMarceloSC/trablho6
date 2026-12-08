from importlib import import_module

CLIENTS = {"rest": "RestClient", "graphql": "GraphQLClient", "soap": "SoapClient", "grpc": "GrpcClient"}


def make_client(technology: str, address: str):
    module = import_module(f"benchmark.clients.{technology}")
    return getattr(module, CLIENTS[technology])(address)
