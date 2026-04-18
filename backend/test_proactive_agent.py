import sys
import os

# Đảm bảo in được tiếng Việt trên console Windows
sys.stdout.reconfigure(encoding='utf-8')
sys.stdin.reconfigure(encoding='utf-8')

# Thêm thư mục hiện tại (backend) vào path để import được agents and core
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

import asyncio
import json
import traceback
import aioconsole
from rich.console import Console
from rich import print as rprint
from rich.panel import Panel

# Tắt telemetry của mem0 để tránh lỗi lock migrations_qdrant trên Windows
os.environ["MEM0_TELEMETRY"] = "false"

# Import các Agent thật từ hệ thống
from core.config import settings
from agents.orchestrator import TherapyOrchestrator

# ==============================================================================
# 1. CẤU HÌNH API KEY (Ghi đè settings hệ thống để test)
# ==============================================================================
# Lấy API Key từ script cũ mà bạn dán vào hoặc dùng trực tiếp từ .env
settings.FPT_AI_API_KEY = "sk-U858_su8G2CB-pCvMD-eR1SEWkZ6D5VfSSDPnnEnC5Y=" 
settings.FPT_AI_BASE_URL = "https://mkp-api.fptcloud.com/v1"
settings.FAST_MODEL = "openai/gpt-oss-20b" # Theo yêu cầu dùng model này

console = Console()
orchestrator = TherapyOrchestrator()

# Mock dữ liệu session
TEST_PLAYER_ID = "batman_test"
TEST_SESSION_ID = "session_hackathon_001"

async def process_turn(user_input: str, is_system_event: bool):
    """
    Sử dụng TherapyOrchestrator thật để xử lý tin nhắn
    """
    try:
        # [1] FRONTEND REQUEST
        frontend_req = {
            "user_input": user_input,
            "is_system_event": is_system_event,
            "player_id": TEST_PLAYER_ID,
            "session_id": TEST_SESSION_ID
        }
        console.print("\n[bold cyan]─── [1] FRONTEND REQUEST (REAL SYSTEM) ───[/bold cyan]")
        console.print_json(data=frontend_req)

        # Chuẩn bị state ban đầu cho Graph
        initial_state = {
            "player_id": TEST_PLAYER_ID,
            "session_id": TEST_SESSION_ID,
            "user_input": user_input,
            "is_system_event": is_system_event,
            "emotion_data": {},
            "director_draft": {},
            "is_safe": True,
            "final_response": {},
            "retry_count": 0
        }

        # [CHẠY GRAPH THẬT]
        # Chúng ta dùng astream để bắt các bước trung gian (Nodes) nếu muốn log chi tiết
        # Hoặc dùng ainvoke để lấy kết quả cuối. Ở đây ta dùng ainvoke để demo đơn giản.
        final_state = await orchestrator.app.ainvoke(initial_state)

        # [2] EMOTION ANALYSIS STATE (Lấy từ state của Graph sau khi qua Node)
        emotion_json = final_state.get("emotion_data", {})
        console.print("\n[bold magenta]─── [2] EMOTION ANALYSIS STATE (REAL AGENT) ───[/bold magenta]")
        if emotion_json:
            console.print_json(data=emotion_json)
        else:
            console.print("[yellow]Không có dữ liệu Emotion (có thể Node Director chạy thẳng do System Event)[/yellow]")

        # [3] DIRECTOR DRAFT STATE
        director_json = final_state.get("director_draft", {})
        console.print("\n[bold yellow]─── [3] DIRECTOR DRAFT STATE (REAL AGENT) ───[/bold yellow]")
        console.print_json(data=director_json)

        # [4] FINAL RESPONSE TO FRONTEND
        final_response = final_state.get("final_response", {})
        dialogue = final_response.get("text", "...")
        console.print("\n[bold green]─── [4] FINAL RESPONSE TO FRONTEND ───[/bold green]")
        
        console.print(Panel(
            f"[bold]{dialogue}[/bold]\n\n[italic dim]Emotion: {final_response.get('emotion')} | Map Theme: {final_response.get('map_updates', {}).get('map_theme')}[/italic dim]", 
            title="🎯 System Orchestrator Response", 
            border_style="green"
        ))
        
    except Exception as e:
        console.print(f"[bold red]Lỗi hệ thống thật: {e}[/bold red]")
        traceback.print_exc()


async def main():
    console.print("[bold black on white] === KHỞI ĐỘNG REAL SYSTEM AGENT TEST (PROACTIVE) === [/bold black on white]\n")
    
    # 5.1 Khởi động tự động sự kiện SESSION_START
    await process_turn("[SYSTEM_EVENT]: SESSION_START", is_system_event=True)
    
    while True:
        try:
            console.print("\n[dim]Đang đợi bạn (60s idle sẽ kích hoạt Agent)...[/dim]")
            
            task1 = asyncio.create_task(aioconsole.ainput("Bạn: "))
            task2 = asyncio.create_task(asyncio.sleep(60))
            
            done, pending = await asyncio.wait(
                [task1, task2],
                return_when=asyncio.FIRST_COMPLETED
            )
            
            if task1 in done:
                user_text = task1.result().strip()
                if user_text.lower() == 'exit':
                    task2.cancel()
                    break
                if user_text:
                    task2.cancel()
                    await process_turn(user_text, is_system_event=False)
                else:
                    task2.cancel()
            elif task2 in done:
                task1.cancel()
                console.print("\n[dim]... (Người dùng không phản hồi trong 60 giây) ...[/dim]")
                await process_turn("[SYSTEM_EVENT]: PLAYER_IDLE_60S", is_system_event=True)
                
        except Exception as e:
            console.print(f"[bold red]Lỗi vòng lặp: {e}[/bold red]")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
