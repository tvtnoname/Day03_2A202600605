# Individual Report: Lab 3 - Chatbot vs ReAct Agent

- **Student Name**: Trần Văn Tiến
- **Student ID**: SV987654
- **Date**: 01/06/2026

---

## I. Technical Contribution

Trong bài lab này, tôi đã tham gia xây dựng và hoàn thiện các cấu phần cốt lõi của ReAct Agent phục vụ kịch bản tự động hóa chăm sóc khách hàng:

- **Modules Implementated**: 
  - `src/tools/customer_tools.py`: Định nghĩa các mock tools tra cứu trạng thái đơn hàng (`check_order_status`) và kiểm tra tồn kho (`check_product_stock`).
  - `src/agent/agent.py`: Hiện thực hóa vòng lặp suy nghĩ và hành động (ReAct Loop) cùng cơ chế trích xuất ý định của mô hình thông qua biểu thức chính quy.

- **Code Highlights**:
  Đoạn Regex trích xuất hành động gọi tool và xử lý làm sạch các đối số dạng keyword arguments do LLM tự sinh:
  ```python
  action_match = re.search(r"Action:\s*(\w+)\((.*)\)", content)
  if action_match:
      toolname = action_match.group(1)
      args_str = action_match.group(2)
      cleaned_args = re.sub(r'\w+\s*=\s*', '', args_str)
      observation = self._execute_tool(toolname, cleaned_args)
  ```

- **Documentation**: 
  Khi người dùng nhập yêu cầu, hàm `run()` sẽ gửi kèm System Prompt để dẫn dắt mô hình trả về Thought và Action. Parser lọc ra tên hàm và tham số từ `Action:`, thực thi hàm tương ứng tại lớp `customer_tools.py` để lấy kết quả thật (`Observation`). Kết quả này được nối tiếp vào prompt lịch sử để LLM suy nghĩ cho bước tiếp theo cho đến khi trả về `Final Answer`.

---

## II. Debugging Case Study

- **Problem Description**: 
  Khi chạy kiểm thử lần đầu, Agent rơi vào lỗi cú pháp hoặc bị lặp vô hạn ở bước phân tích tham số và làm rõ thông tin:
  1. Lỗi crash khi LLM tự ý sinh tham số dạng `check_order_status(order_id='123')` do `ast.literal_eval` không thể parse được từ khóa gán tham số.
  2. Lỗi lệch kiểu dữ liệu khi so sánh `order_id` (Integer vs String) trong mock database khiến kết quả luôn trả về không tìm thấy.
  3. Lỗi mô hình tự đưa ra câu hỏi làm rõ không đúng định dạng ReAct dẫn tới vòng lặp cảnh báo lỗi vô hạn.

- **Log Source**: 
  Trích xuất từ file log chạy thử nghiệm:
  ```json
  {"timestamp": "2026-06-01T10:30:35.975688", "event": "AGENT_STEP", "data": {"step": 1, "content": "Thought: Khách hàng yêu cầu kiểm tra trạng thái đơn hàng số 123.\nAction: check_order_status(order_id='123')"}}
  ```

- **Diagnosis**: 
  Mô hình `gpt-4o` có xu hướng tự tối ưu mã nguồn (thêm tên tham số) hoặc tự trò chuyện tự do với người dùng mà quên mất cấu trúc ReAct nghiêm ngặt khi chưa được ép khuôn chặt chẽ bằng prompt hoặc xử lý hậu kỳ (post-processing).

- **Solution**:
  1. Thêm bộ lọc Regex `re.sub(r'\w+\s*=\s*', '', args)` trong code xử lý tham số trước khi đưa vào hàm `ast.literal_eval`.
  2. Ép kiểu chuỗi `str(i['order_id']) == str(order_id)` trong file công cụ.
  3. Bổ sung ràng buộc số 5 vào System Prompt bắt buộc mô hình phải bọc tất cả câu hỏi làm rõ thông tin trong từ khóa `Final Answer:`.

---

## III. Personal Insights: Chatbot vs ReAct

1. **Reasoning**: 
   Khối `Thought` đóng vai trò như một bảng nháp tư duy của mô hình. Khác với Chatbot thông thường chỉ đoán từ tiếp theo dựa trên xác suất tĩnh, bước Thought ép LLM phải lập kế hoạch rõ ràng (Ví dụ: "Cần kiểm tra sản phẩm trước rồi mới kiểm tra đơn hàng"), từ đó tăng độ chính xác của hành động tiếp theo.

2. **Reliability**: 
   Agent có thể hoạt động kém hiệu quả hơn Chatbot thông thường đối với các câu hỏi hội thoại đơn giản, ngắn gọn không cần dữ liệu động (Ví dụ: "Chào bạn", "Cảm ơn"). Lúc này việc đi qua vòng lặp ReAct gây lãng phí tài nguyên token, tăng thời gian phản hồi (latency) và dễ xảy ra lỗi định dạng không đáng có.

3. **Observation**: 
   Phản hồi từ môi trường chính là "mắt xích" giúp kết nối LLM với thế giới thực. Nếu công cụ trả về lỗi hoặc không tìm thấy dữ liệu, Observation sẽ cung cấp thông tin đó để LLM đổi hướng suy nghĩ ở bước sau thay vì tiếp tục ảo tưởng thông tin.

---

## IV. Future Improvements

- **Scalability**: Áp dụng cơ chế thực thi công cụ bất đồng bộ (Asynchronous) để Agent có thể chạy song song nhiều tác vụ thay vì đợi tuần tự từng bước một.
- **Safety**: Bổ sung bộ lọc kiểm duyệt (Guardrails/Llama Guard) để giám sát các hành vi nhạy cảm của Agent (ví dụ: xác nhận danh tính trước khi cho phép gọi tool hủy đơn hàng).
- **Performance**: Khi số lượng công cụ nghiệp vụ CSKH tăng lên hàng trăm, cần áp dụng cơ chế Vector DB để tìm kiếm và nạp các mô tả tool phù hợp vào prompt động (Dynamic Tool Retrieval) thay vì nhồi nhét tất cả công cụ vào system prompt gây tràn ngữ cảnh.
