import os
import re
import ast
from typing import List, Dict, Any, Optional
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger

class ReActAgent:
    """
    A ReAct-style Agent that follows the Thought-Action-Observation loop.
    """
    
    def __init__(self, llm: LLMProvider, tools: List[Dict[str, Any]], max_steps: int = 5):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.history = []

    def get_system_prompt(self) -> str:
        # Sinh mô tả công cụ tự động từ danh sách tools
        tool_descriptions = "\n".join([f"- {t['name']}: {t['description']}" for t in self.tools])
        
        prompt = f"""Bạn là một trợ lý AI hỗ trợ khách hàng chuyên nghiệp, lịch sự, thân thiện, có khả năng suy nghĩ logic và sử dụng các công cụ được cung cấp.
Bạn có quyền được sử dụng các công cụ có trong danh sách sau:
{tool_descriptions} 

Khi cần giải quyết các yêu cầu phức tạp hoặc tra cứu thông tin đơn hàng/kho bãi, bạn bắt buộc phải tuân theo quy trình dưới đây:
Thought: Suy nghĩ của bạn về việc tại sao cần dùng công cụ này và tham số truyền vào là gì.
Action: tên_công_cụ(tham_số)

Sau khi xuất ra dòng 'Action: ...', bạn phải DỪNG PHẢN HỒI LẠI và chờ hệ thống trả về kết quả dưới dạng:
Observation: Kết quả trả về từ công cụ.

Bạn tiếp tục lặp lại chu kỳ [Thought -> Action -> Dừng chờ Observation] cho đến khi có đủ thông tin.
Khi đã có câu trả lời cuối cùng, bạn xuất ra:
Final Answer: Nội dung câu trả lời hoàn chỉnh để gửi cho khách hàng.

CÁC RÀNG BUỘC QUAN TRỌNG:
1. Không được tự ý bịa đặt (hallucinate) kết quả 'Observation:'. Dòng 'Observation:' sẽ do hệ thống điền sau khi công cụ thực thi xong.
2. Định dạng Action phải viết liền, không bọc trong khối code markdown (KHÔNG dùng ```python hoặc ```json).
3. Mỗi lượt phản hồi, bạn chỉ được xuất ra tối đa một cặp Thought và một Action.
4. KHÔNG sử dụng tên tham số dạng 'key=value' trong lệnh Action, chỉ truyền trực tiếp giá trị. Ví dụ: Action: check_order_status("123") thay vì check_order_status(order_id="123").
5. Nếu bạn muốn hỏi lại khách hàng để làm rõ thông tin hoặc không cần dùng công cụ, hãy coi đó là câu trả lời cuối cùng và bắt buộc bọc trong: Final Answer: [Câu hỏi hoặc phản hồi của bạn].
"""
        return prompt

    def run(self, user_input: str) -> str:
        logger.log_event("AGENT_START", {"input": user_input, "model": self.llm.model_name})
        
        current_prompt = user_input
        steps = 0

        while steps < self.max_steps:
            # 1. Sinh câu trả lời từ LLM
            result = self.llm.generate(current_prompt, system_prompt=self.get_system_prompt())
            content = result["content"]

            logger.log_event("AGENT_STEP", {"step": steps + 1, "content": content})
            current_prompt += f"\n{content}\n"
            
            # 2. Kiểm tra Final Answer trước
            if "Final Answer:" in content:
                final_answer = content.split('Final Answer:')[-1].strip()
                logger.log_event("AGENT_END", {"steps": steps + 1, "status": "success"})
                return final_answer
            
            # 3. Nếu không có Final Answer, mới kiểm tra Action
            action_match = re.search(r"Action:\s*(\w+)\((.*)\)", content)

            if action_match:
                toolname = action_match.group(1)
                args_str = action_match.group(2)
                observation = self._execute_tool(toolname, args_str)
                current_prompt += f"Observation: {observation}\n"
            else:
                # LLM trả về định dạng sai, hướng dẫn nó thử lại ở bước sau
                error_msg = "Không tìm thấy Action hoặc Final Answer hợp lệ. Vui lòng phản hồi đúng định dạng!"
                current_prompt += f"Observation: {error_msg}\n"

            steps += 1

        logger.log_event("AGENT_END", {"steps": steps, "status": "timeout"})
        return "Xin lỗi, tôi đã hết số bước quy định mà chưa thể hoàn thành yêu cầu."

    def _execute_tool(self, tool_name: str, args: str) -> str:
        """
        Helper method to execute tools by name.
        """
        for tool in self.tools:
            if tool['name'] == tool_name:
                try:
                    cleaned_args = args.strip()
                    if not cleaned_args:
                        parsed_args = ()
                    else:
                        cleaned_args = re.sub(r'\w+\s*=\s*', '', cleaned_args)
                        parsed_args = ast.literal_eval(cleaned_args)
                        if not isinstance(parsed_args, tuple):
                            parsed_args = (parsed_args,)

                    return str(tool['function'](*parsed_args))
                except Exception as e:
                    return f"Error executing tool {tool_name}: {str(e)}"
        return f"Tool {tool_name} not found."
