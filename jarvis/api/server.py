"""FastAPI server exposing JARVIS over HTTP (install jarvis-ai[api]).

Run with: ``uvicorn jarvis.api.server:create_app --factory``
"""

from __future__ import annotations

from pydantic import BaseModel

from jarvis.backend.kernel import Kernel


class ChatRequest(BaseModel):
    prompt: str


class GoalRequest(BaseModel):
    goal: str


def create_app():
    """App factory (keeps FastAPI optional at import time)."""
    from fastapi import FastAPI
    from fastapi.responses import StreamingResponse

    kernel = Kernel()
    app = FastAPI(title="JARVIS AI", version="0.1.0")

    @app.on_event("startup")
    async def startup() -> None:
        await kernel.start()

    @app.on_event("shutdown")
    async def shutdown() -> None:
        await kernel.stop()

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "agents": kernel.agents.names}

    @app.post("/chat")
    async def chat(req: ChatRequest) -> dict:
        return {"response": await kernel.chat(req.prompt)}

    @app.post("/chat/stream")
    async def chat_stream(req: ChatRequest) -> StreamingResponse:
        return StreamingResponse(kernel.chat_stream(req.prompt), media_type="text/plain")

    @app.post("/goal")
    async def goal(req: GoalRequest) -> dict:
        result = await kernel.run_goal(req.goal)
        return result.model_dump()

    @app.get("/system")
    async def system() -> dict:
        from jarvis.agents.system_monitor import system_snapshot

        return system_snapshot()

    return app
