# ADR-0005: Chuyển sang mô hình dự phòng nội bộ bằng Circuit Breaker

## Status

Accepted (2026-12-09) — ghi lại ở Lab 7 cho quyết định đã thiết kế ở Lab 5 (mục 1 và 3.1 của `lab5/LAB5_C4_SERVING.md`), để ASR-3 có ADR truy vết được.

## Context

- **ASR-3 (Availability, `lab1/LAB1_REPORT.md`):** khi dịch vụ LLM nội bộ mất kết nối đột ngột trong lúc đang phân tích bệnh án, hệ thống phải chuyển sang mô hình backup ngoại tuyến trong ≤ 5 s, phát hiện lỗi trong ≤ 3 s, 0 lần ứng dụng chính bị sập, 100% phản hồi trong thời gian suy giảm có cờ `degraded`.
- **TC-1, TC-2, DC-2:** chỉ có một GPU RTX 4090; dữ liệu bệnh nhân không được rời mạng nội bộ, nên mô hình dự phòng cũng phải chạy nội bộ.
- Lab 5 chọn các tactic Availability: Exception Detection, Redundant Spare, Degradation, Retry; Circuit Breaker là pattern đóng gói các tactic đó (bảng tactic, mục 1 của Lab 5).

## Decision

Đặt `CircuitBreaker` trong LLM Serving Gateway, đứng trước Primary LLM Worker (GPU) và Fallback LLM Worker (CPU):

1. **CLOSED** (bình thường): mọi lô đi tới Primary LLM Worker; lời gọi quá `REQUEST_TIMEOUT` được tính là lỗi và lô đó chuyển sang Fallback LLM Worker.
2. Khi bộ đếm lỗi liên tiếp đạt `FAILURE_THRESHOLD = 3`, chuyển **OPEN**: mọi lô đi thẳng tới Fallback LLM Worker trong `OPEN_DURATION`.
3. Hết `OPEN_DURATION`, chuyển **HALF-OPEN**: cho một lô thử tới mô hình chính; thành công thì về CLOSED, lỗi thì quay lại OPEN.
4. Mọi phản hồi từ mô hình dự phòng mang cờ `degraded = true`; giao diện hiển thị thông báo "đang chạy chế độ suy giảm".
5. `MetricsExporter` báo cáo trạng thái ngắt mạch và tỷ lệ fallback (xem mục 8.2 LLMOps của `docs/SAD.md`).

## Alternatives Considered

| Phương án | Lý do loại bỏ |
| --- | --- |
| Dự phòng bằng API LLM đám mây | **Vi phạm TC-2**: khi LLM chính hỏng, prompt chứa ngữ cảnh bệnh án bị gửi ra ngoài mạng bệnh viện đúng lúc ít người để ý nhất (Lab 5, mục 3.2) |
| Chỉ thử lại (retry) với LLM chính, không có mô hình dự phòng | Khi GPU treo hoặc tiến trình chết lâu, thử lại không phục hồi được; vi phạm "chuyển ≤ 5 s" và "ứng dụng không sập" của ASR-3 |
| Mô hình dự phòng thứ hai trên GPU khác | Không có GPU thứ hai và không có ngân sách mua thêm (TC-1, BC-1) |

## Consequences

### Tích cực

- Ứng dụng chính không phụ thuộc vào việc LLM chính còn sống; người dùng vẫn nhận câu trả lời, có cảnh báo suy giảm.
- Dữ liệu không rời mạng nội bộ trong cả chế độ suy giảm.
- Tự quay về mô hình chính qua HALF-OPEN, không cần người vận hành bật lại.

### Tiêu cực / rủi ro

- Chất lượng câu trả lời của mô hình nhỏ trên CPU thấp hơn và chậm hơn; bác sĩ phải thận trọng khi thấy cờ `degraded`.
- Fallback LLM Worker chiếm RAM/CPU của máy chủ ứng dụng ngay cả khi không dùng, và là thêm một mô hình phải đánh giá theo golden set.
- Ngưỡng là sensitivity point: `FAILURE_THRESHOLD` thấp thì chuyển dự phòng oan khi mạng chập chờn, cao thì phát hiện chậm; giá trị `REQUEST_TIMEOUT` và `OPEN_DURATION` chưa được đo trên phần cứng thật.
- Lô thử ở HALF-OPEN thất bại làm yêu cầu đó chậm thêm một `REQUEST_TIMEOUT` trước khi sang dự phòng.
