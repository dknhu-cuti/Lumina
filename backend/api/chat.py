from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from core.models import ChatRequest, ChatFallbackResponse, AgentResponse, MapCommand, PlayerMessage
from core.enums import InputMode
import asyncio
import json
import uuid

from agents.orchestrator import Orchestrator

router = APIRouter()
# Thay vì tạo mỗi request, có thể để in-memory cho MVP:
orchestrator = Orchestrator()

@router.post("/stream")
async def chat_stream(request: ChatRequest):
    async def event_generator():
        session_id = uuid.UUID(request.session_id)
        player_id = uuid.UUID(request.player_id)
        
        msg = PlayerMessage(text=request.text, input_mode=request.input_mode)
        
        async for chunk in orchestrator.process_message(session_id, player_id, msg):
            if isinstance(chunk, str):
                yield f"data: {json.dumps({'type': 'token', 'text': chunk})}\n\n"
            elif isinstance(chunk, AgentResponse):
                yield f"data: {json.dumps({'type': 'agent_response', 'data': chunk.model_dump()})}\n\n"
        
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.post("", response_model=ChatFallbackResponse)
async def chat_fallback(request: ChatRequest):
    # Dùng cho các client không hỗ trợ SSE
    session_id = uuid.UUID(request.session_id)
    player_id = uuid.UUID(request.player_id)
    msg = PlayerMessage(text=request.text, input_mode=request.input_mode)
    
    final_response = None
    async for chunk in orchestrator.process_message(session_id, player_id, msg):
        if isinstance(chunk, AgentResponse):
            final_response = chunk
            
    if not final_response:
        final_response = AgentResponse(text="Hệ thống bận.", tone="neutral", intent="error")
        
    return ChatFallbackResponse(
        agent_response=final_response,
        map_command=MapCommand(map_theme="normal", music_track="normal", effects=[])
    )

