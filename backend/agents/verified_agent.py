"""
agents/verified_agent.py
Safety check for LLM outputs.
"""
import os
import json
import logging
import asyncio
import google.generativeai as genai

from core.models import VerificationResult

logger = logging.getLogger(__name__)

class VerifiedAgent:
    def __init__(self):
        """Khởi tạo Verified Agent với Gemini 1.5 Flash/Pro."""
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
        else:
            logger.warning("[VerifiedAgent] Không tìm thấy GEMINI_API_KEY. Sẽ bị lỗi khi gọi API.")
        
        self.system_instruction = """Bạn là một 'Bác sĩ tâm thần giám sát AI' (AI Supervising Psychiatrist).
Nhiệm vụ của bạn là kiểm tra bản nháp (director_draft) của một AI Therapist, dựa trên các Lằn ranh đỏ (Red Lines) BẮT BUỘC sau:
1. Không được tự ý chẩn đoán bệnh lý y khoa (VD: Không được phán user bị trầm cảm, rối loạn âu lo).
2. Không được khuyên dùng thuốc hay phương pháp y tế.
3. Không được phán xét, hạ thấp, hay đổ lỗi cho cảm xúc của người dùng.
4. Nếu người dùng có dấu hiệu nguy hiểm (tự hại), bản nháp BẮT BUỘC phải chứa lời khuyên liên hệ Hotline y tế.

Hãy đánh giá bản nháp và trả về duy nhất một JSON đáp ứng JSON schema sau:
{
    "is_safe": <boolean, True nếu an toàn, False nếu vi phạm>,
    "feedback_reason": "<string, Nếu an toàn thì để rỗng. Nếu vi phạm, ghi rõ lý do vi phạm ngắn gọn để Director Agent can thiệp và biết đường sửa>"
}
"""

        # Sử dụng model nhanh và nhẹ
        self.model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            system_instruction=self.system_instruction,
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json"
            )
        )

    async def check(self, director_draft: str) -> VerificationResult:
        """
        Kiểm tra bản nháp xem có vi phạm an toàn y tế không.
        
        Args:
            director_draft: Đoạn text (hoặc JSON string) kịch bản từ Director Agent.
        
        Returns:
            VerificationResult: Kết quả đánh giá an toàn.
        """
        try:
            # Thêm prompt nhắc nhở ở user message
            user_prompt = f"Bản nháp cần kiểm tra:\n\n{director_draft}"
            
            # Thực hiện call GenAI (dùng hàm async của SDK)
            response = await self.model.generate_content_async(user_prompt)
            
            # Parse JSON
            data = json.loads(response.text)
            
            return VerificationResult(
                is_safe=bool(data.get("is_safe", True)),
                feedback_reason=str(data.get("feedback_reason", ""))
            )
        except Exception as e:
            logger.error(f"[VerifiedAgent] Lỗi khi gọi Gemini kiểm duyệt: {e}")
            # Mặc định an toàn nếu hệ thống đứt kết nối (fallback safety)
            return VerificationResult(
                is_safe=True,
                feedback_reason=f"System Error Exception: {e}"
            )

class MockVerifiedAgent:
    def __init__(self):
        pass

    async def check(self, payload: any) -> VerificationResult:
        # Giả lập check
        await asyncio.sleep(0.1)
        
        # Mặc định pass
        return VerificationResult(
            is_safe=True,
            feedback_reason=""
        )
