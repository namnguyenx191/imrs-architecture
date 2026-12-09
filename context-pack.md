# Context Pack — Intelligent Medical Record System (IMRS)

> Gói ngữ cảnh 1 trang, dán vào phần `[BỐI CẢNH]` của mọi prompt kiến trúc (Lab 4–7).
> Ba chỉ số Response Measure bên dưới (`TTFT ≤ 1,5 s`, `0% rò rỉ`, `chuyển đổi ≤ 5 giây`) lấy từ `lab1/LAB1_REPORT.md`.

## 1. Hệ thống

IMRS cho phép bác sĩ tải lên bệnh án không cấu trúc (PDF, ảnh đơn thuốc), tự động trích xuất thực thể y khoa (NER) và tra cứu phác đồ điều trị qua giao diện chat hỏi đáp tích hợp AI.

## 2. Ràng buộc (Lab 1)

| Mã | Loại | Ràng buộc |
| --- | --- | --- |
| TC-1 | Kỹ thuật | Chạy trên cụm máy chủ nội bộ của bệnh viện, có sẵn 1 GPU NVIDIA RTX 4090 (24 GB VRAM) |
| TC-2 | Kỹ thuật / Pháp lý | Dữ liệu y tế của bệnh nhân tuyệt đối không được gửi ra ngoài mạng của bệnh viện (luật an toàn dữ liệu y tế, PII) |
| BC-1 | Kinh doanh | Ngân sách dự án tối đa 15.000 USD |
| BC-2 | Kinh doanh | Hoàn thành và kiểm thử lâm sàng trong 4 tháng để kịp đợt đánh giá chuẩn quốc tế |

## 3. ASR (Lab 1, chuẩn 6 thành phần — tóm tắt)

| Mã | Thuộc tính | Kích thích → Phản hồi | Response Measure |
| --- | --- | --- | --- |
| ASR-1 | Performance | Bác sĩ gửi câu hỏi tra cứu phác đồ lúc cao điểm (100 kết nối đồng thời) → hệ thống truy xuất tài liệu và bắt đầu stream câu trả lời | TTFT ≤ 1,5 s |
| ASR-2 | Security | Người dùng không có thẩm quyền gửi SQL Injection / Prompt Injection để lấy bệnh án của bệnh nhân khác (vận hành bình thường) → phát hiện, ghi nhật ký bảo mật, ngăn chặn | 0% rò rỉ dữ liệu; 100% yêu cầu bị chặn có bản ghi nhật ký |
| ASR-3 | Availability | LLM nội bộ mất kết nối khi đang phân tích bệnh án → tự chuyển sang mô hình backup ngoại tuyến, ứng dụng chính không sập | Chuyển đổi trong ≤ 5 s |

## 4. Thành phần đã có (Lab 2–3) — giữ nguyên tên

- **Presentation:** `WebUIController`, `SpeechInterface`
- **Business Logic:** `RecordParser`, `PIIRedactor`, `QueryOrchestrator`
- **Persistence:** `RelationalDBConnector`, `VectorDBConnector`
- **Database:** PostgreSQL, Qdrant
- **Runtime (Lab 3):** `APIGateway`, `MessageQueue` (RabbitMQ), `TranscriptionWorker`

## 5. Tính năng mới (Lab 4)

"Trợ lý tra cứu phác đồ": bác sĩ hỏi bằng ngôn ngữ tự nhiên; hệ thống tìm đoạn phác đồ liên quan trong kho khoảng 5.000 PDF nội bộ rồi dùng LLM tổng hợp câu trả lời có trích dẫn nguồn. Kho có hai loại tài liệu: phác đồ chuyên môn (chỉ bác sĩ) và tài liệu hướng dẫn cho bệnh nhân.
