import os
from dotenv import load_dotenv
from src.core.openai_provider import OpenAIProvider
from src.agent.agent import ReActAgent
from src.tools.customer_tools import check_order_status, check_product_stock

def main():
    # 1. Tải cấu hình môi trường (.env)
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    provider_name = os.getenv("DEFAULT_PROVIDER", "openai")
    model_name = os.getenv("DEFAULT_MODEL", "gpt-4o-mini")

    print(f"Khởi chạy Agent sử dụng: Provider={provider_name}, Model={model_name}...")

    # 2. Khởi tạo LLM Provider
    llm = OpenAIProvider(model_name=model_name, api_key=api_key)

    # 3. Đăng ký Mock Tools
    tools = [
        {
            "name": "check_order_status",
            "description": "Tra cứu trạng thái đơn hàng từ hệ thống. Tham số đầu vào: order_id (str) là chuỗi số đơn hàng.",
            "function": check_order_status
        },
        {
            "name": "check_product_stock",
            "description": "Tra cứu số lượng sản phẩm tồn kho. Tham số đầu vào: product_name (str) là tên sản phẩm không dấu (ví dụ: 'ao thun'), size (str) là kích cỡ bằng chữ hoa (ví dụ: 'M', 'L', 'XL').",
            "function": check_product_stock
        }
    ]

    # 4. Khởi tạo ReAct Agent
    agent = ReActAgent(llm=llm, tools=tools, max_steps=5)

    # 5. Chạy thử nghiệm các câu hỏi mẫu
    test_queries = [
        "Kiểm tra giúp mình đơn hàng số 123 với!",
        "Shop có còn áo thun size M trong kho không?",
        "Shop xem hộ mình còn quần jean size L trong kho không? Nếu còn thì check hộ mình đơn hàng số 124 xem hủy chưa nhé!"
    ]

    for query in test_queries:
        print(f"\nUser: {query}")
        response = agent.run(query)
        print(f"Agent: {response}")
        print("-" * 50)

if __name__ == "__main__":
    main()