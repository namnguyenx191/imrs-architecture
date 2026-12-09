# Phản tư — Kiến trúc sư làm việc cùng AI (Lab 4–7)

Nhóm: Nguyễn Nam, Nguyễn Hữu Phước, Lê Đình Gia Bảo, Nguyễn Văn Nhật Huy, Nguyễn Hoàng Thắng. Dẫn chứng lấy từ `AI_LOG.md` (31 mục).

## AI đã giúp gì

AI giúp nhiều nhất ở **độ phủ và tốc độ soạn nháp**. Trong vài phút, nó dựng được bảng driver của phân hệ RAG, bảng so sánh ba phương án kho vector, bảng ánh xạ 11 tactic, khung 12 mục arc42 — những việc mà nếu làm tay, nhóm sẽ tốn phần lớn thời lượng của mỗi buổi Lab chỉ để kẻ bảng. Khi đóng vai người phản biện ở Lab 6, AI đặt được những câu hỏi làm nhóm đổi thiết kế: câu "nếu lệnh tiêm vào chỉ yêu cầu *đọc* thì cơ chế nào chặn?" cho thấy chỉ xác nhận hành động ghi là chưa đủ, và dẫn tới việc ràng buộc `patient_id` ở `ToolGateway`. AI cũng hữu ích với những thứ có cú pháp cố định: mã Mermaid, C4-PlantUML, workflow GitHub Actions, script mô phỏng gom lô, script Governor, script kiểm định Kolmogorov–Smirnov — đều chạy thử được và kết quả nằm trong báo cáo.

## AI sai ở đâu

Các lỗi lặp lại theo bốn kiểu:

1. **Biến số ví dụ thành số đã chốt.** Ở Lab 4, AI dùng các con số ví dụ trong đề Lab 1 (1,5 s; 5 s) như ASR đã thống nhất. Ở Lab 6 và Lab 7, AI đưa ra các ngưỡng tròn (8 bước, 4.000 token, canary 10%) mà không tự nói đó là phỏng đoán.
2. **Áp khuôn mẫu chung vào bối cảnh riêng.** Ở Lab 6, AI nêu rủi ro "hóa đơn token tăng vọt" và "dữ liệu gửi tới LLM bên thứ ba" trong khi context pack ghi rõ LLM chạy nội bộ — cả năm false positive của Lab 6 đều cùng kiểu này.
3. **Công thức đúng nhưng chưa đủ.** Ở Lab 5, công thức độ trễ `W + T(b)` của AI chỉ đúng khi GPU rảnh; trường hợp yêu cầu vừa lỡ một lô đầy (`W + 2·T(b)`) mới cho thấy lô 8 vượt giới hạn TTFT.
4. **Không tự thấy chỗ trống và chỗ mâu thuẫn.** Ở Lab 7, ma trận truy vết do AI lập có ô "ASR-3 → không có ADR" nhưng AI không coi đó là lỗ hổng; bản nháp SAD dùng lẫn hai bộ mã ràng buộc giữa Lab 1 và các ADR.

Điểm chung: AI viết trôi chảy như nhau dù câu đó có căn cứ hay không. Không có dấu hiệu nào trong văn phong cho biết câu nào cần kiểm tra.

## Bài học về vai trò của kiến trúc sư

- **Kiến trúc sư giữ bối cảnh và con số.** Mọi con số trong SAD phải dẫn về một sản phẩm Lab; câu hỏi "số này lấy từ đâu?" bắt được nhiều lỗi của AI hơn bất kỳ câu hỏi kỹ thuật nào.
- **Ưu tiên là việc của stakeholder, không phải của AI.** Lượt chấm Utility Tree đầu tiên của AI xếp chi phí và khả năng mở rộng trên an toàn người bệnh — thứ tự của một sản phẩm phần mềm thông thường, không phải của một bệnh viện sắp qua kỳ đánh giá.
- **Truy vết là lớp bảo vệ chính.** Ma trận ASR → ADR → thành phần → sơ đồ, chú thích `<!-- SV sửa -->` và workflow docs-check biến việc "AI có thể sai" từ nỗi lo thành thứ kiểm tra được.
- **Dùng AI như danh sách câu hỏi, không phải danh sách kết luận.** Đầu ra tốt nhất của AI trong bốn Lab là các câu phản biện và các bản nháp có cấu trúc; quyết định cuối cùng — chọn Qdrant, chọn lô 4, đặt guardrail ngoài LLM, chia giai đoạn triển khai — là của nhóm, và nhóm phải giải thích được từng quyết định đó.
