import asyncio
import uuid
import sys
import os

# Thêm đường dẫn thư mục backend vào sys.path để chạy từ mọi nơi
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from core.models import PlayerMessage, AgentResponse
from agents.orchestrator import Orchestrator
from core.enums import FSMState

async def main():
    print("==================================================")
    print("🌲 CHÀO MỪNG ĐẾN VỚI KHU RỪNG CHỮA LÀNH (TEST SIM) 🌲")
    print("==================================================")
    print("Nhập 'quit' hoặc 'exit' để thoát.\n")

    orchestrator = Orchestrator()
    session_id = uuid.uuid4()
    player_id = uuid.uuid4()

    while True:
        try:
            user_input = input("👤 Bạn: ")
            if user_input.lower() in ['quit', 'exit']:
                print("\nChào tạm biệt và hẹn gặp lại!")
                break
            if not user_input.strip():
                continue

            message = PlayerMessage(text=user_input)
            
            print("🤖 Guardian: ", end="", flush=True)
            
            # Gửi tin nhắn vào hệ thống
            response_stream = orchestrator.process_message(session_id, player_id, message)
            
            async for item in response_stream:
                if isinstance(item, str):
                    # Cập nhật stream token trên terminal
                    print(item, end=" ", flush=True)
                elif isinstance(item, AgentResponse):
                    # In ra full object AgentResponse ở cuối để debug cấu trúc Output
                    print("\n\n[📦 THÔNG TIN ITEM AGENT TẠO RA (AgentResponse)]")
                    print(f"├─ Text:   {item.text}")
                    print(f"├─ Tone:   {item.tone}")
                    print(f"└─ Intent: {item.intent}")
                    
            # In thêm current FSM state để tracking dễ hơn
            current_state = await orchestrator.get_state(session_id)
            print(f"\n[🔧 Debug - FSM State Hiện Tại]: {current_state.name if hasattr(current_state, 'name') else current_state}")
            print("-" * 60 + "\n")

        except KeyboardInterrupt:
            print("\nĐã ép ngắt. Chào tạm biệt!")
            break
        except Exception as e:
            print(f"\n[Lỗi]: {e}")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
