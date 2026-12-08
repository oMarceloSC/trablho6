import argparse
from importlib import import_module

from datasets.generate import populate
from src.config import HOST, PORTS, THREADS
from src.services import Catalog


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("technology", choices=PORTS)
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    port = args.port or PORTS[args.technology]
    catalog = Catalog()
    populate(catalog)
    if args.technology == "grpc":
        from src.interfaces.grpc.server import create_server

        server = create_server(catalog, f"{HOST}:{port}")
        server.start()
        try:
            server.wait_for_termination()
        finally:
            server.stop(0)
        return

    import anyio
    import uvicorn

    interface = import_module(f"src.interfaces.{args.technology}.app")
    app = interface.create_app(catalog)
    if args.technology == "soap":
        from uvicorn.middleware.wsgi import WSGIMiddleware

        app = WSGIMiddleware(app, workers=THREADS)

    async def serve():
        anyio.to_thread.current_default_thread_limiter().total_tokens = THREADS
        config = uvicorn.Config(app, host=HOST, port=port, access_log=False, workers=1)
        await uvicorn.Server(config).serve()

    import asyncio

    asyncio.run(serve())


if __name__ == "__main__":
    main()
