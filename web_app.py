"""One ASGI service for the REST API and the SDK's Streamable HTTP app."""
from contextlib import asynccontextmanager
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from server import dispatch


def create_app(commerce, agent):
    from mcp.server.transport_security import TransportSecuritySettings

    transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "twiggy-genie-joik.onrender.com",
            "twiggy-genie-joik.onrender.com:*",
            "127.0.0.1",
            "127.0.0.1:*",
        ],
    )

    mcp_http = agent.mcp.streamable_http_app(
        transport_security=transport_security
    )

    @asynccontextmanager
    async def lifespan(app):
        async with agent.mcp.session_manager.run():
            yield

    async def rest(request):
        data = None
        if request.method == "POST":
            try:
                length = int(request.headers.get("content-length", "0"))
                if length < 0 or length > 100000:
                    raise ValueError("Invalid request size")
                import json
                data = json.loads(await request.body() or b"{}")
            except (ValueError, TypeError) as exc:
                return JSONResponse({"error": str(exc)}, status_code=400)
        path = request.url.path
        if request.url.query:
            path += "?" + request.url.query
        status, result = await run_in_threadpool(dispatch, commerce, agent, request.method, path, data)
        return JSONResponse(result, status_code=status)

    routes = [
        Route("/", rest, methods=["GET"]),
        Route("/restaurants", rest, methods=["GET"]),
        Route("/restaurants/{restaurant_id}/menu", rest, methods=["GET"]),
        Route("/carts", rest, methods=["POST"]),
        Route("/carts/{cart_id}", rest, methods=["GET"]),
        Route("/carts/{cart_id}/items", rest, methods=["POST"]),
        Route("/carts/{cart_id}/remove", rest, methods=["POST"]),
        Route("/carts/{cart_id}/quote", rest, methods=["POST"]),
        Route("/orders", rest, methods=["POST"]),
        Route("/agent", rest, methods=["POST"]),
        Route("/agent/confirm", rest, methods=["POST"]),
        Mount("/", app=mcp_http),
    ]
    return Starlette(routes=routes, lifespan=lifespan)
