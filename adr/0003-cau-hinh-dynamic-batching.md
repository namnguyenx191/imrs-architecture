# ADR-0003: Cấu hình Dynamic Batching cho LLM Serving Gateway

## Status

Accepted (2026-11-14) — xem lại khi có số đo thực tế trên RTX 4090 (xem "Việc cần làm tiếp theo").

## Context

Một LLM nội bộ trên 1 GPU RTX 4090 phục vụ đồng thời tra cứu phác đồ và tóm tắt bệnh án. `BatchScheduler` trong LLM Serving Gateway gom các yêu cầu đến gần nhau thành một lô, điều khiển bằng hai tham số: `BATCH_SIZE` (số yêu cầu tối đa trong một lô) và `MAX_WAIT_TIME` (thời gian chờ gom lô tối đa).

Driver và ràng buộc:

- **ASR-1 (Performance):** 100 kết nối đồng thời, TTFT ≤ 1,5 s (theo `lab1/LAB1_REPORT.md`).
- **TC-1, BC-1:** chỉ có 1 GPU, ngân sách 15.000 USD → không tăng thông lượng bằng cách mua thêm GPU.
- **ASR-3 (Availability):** một lô treo không được chặn các lô sau quá lâu (liên quan `REQUEST_TIMEOUT` của `CircuitBreaker`).

Số liệu từ `capacity-estimation.xlsx` (giả định minh họa của đề: 100 bác sĩ, 1 câu hỏi / 30 s; lô 1 / 4 / 8 mất 0,4 / 0,6 / 0,9 s):

| Cấu hình | Tải đến λ | Thông lượng tối đa μ | Hệ số sử dụng ρ | W + T(b) | W + 2·T(b) |
| --- | --- | --- | --- | --- | --- |
| Lô 1 | 3,33 req/s | 2,50 req/s | **1,33** (quá tải) | — | — |
| Lô 4 | 3,33 req/s | 6,67 req/s | **0,50** | 0,65 s | 1,25 s |
| Lô 8 | 3,33 req/s | 8,89 req/s | **0,375** | 0,95 s | 1,85 s |

(W = MAX_WAIT_TIME = 50 ms. Cột cuối là trường hợp yêu cầu vừa lỡ một lô đầy.)

Số liệu từ mô phỏng `batching_sim.py` (300 s, 951 yêu cầu, seed 42):

| BATCH_SIZE | MAX_WAIT | Lô trung bình | Trễ trung bình | p95 | Max |
| --- | --- | --- | --- | --- | --- |
| 1 | 50 ms | 1,00 | 38,78 s | 76,66 s | 80,64 s |
| 4 | 50 ms | 1,91 | 0,78 s | 1,11 s | 1,50 s |
| 8 | 50 ms | 1,96 | 0,78 s | 1,13 s | 1,39 s |
| 4 | 500 ms | 3,12 | 0,99 s | 1,52 s | 1,86 s |
| 8 | 500 ms | 3,70 | 1,22 s | 1,79 s | 2,21 s |
| 4 | 1 ms | 1,77 | 0,74 s | 1,09 s | 1,61 s |

## Decision

Cấu hình `BatchScheduler` với:

- **`BATCH_SIZE = 4`**
- **`MAX_WAIT_TIME = 50 ms`**
- Độ dài hàng đợi tối đa (Bound Queue Sizes): từ chối bằng HTTP 503 khi hàng đợi vượt ngưỡng. Giá trị ngưỡng chưa chốt; đặt sau khi có số đo.

Hai tham số là cấu hình của Gateway (biến môi trường), không viết cứng trong mã, và được `MetricsExporter` báo cáo cùng `queue_length`, `batch_size` thực tế và TTFT.

## Alternatives Considered

| Phương án | Lý do loại bỏ |
| --- | --- |
| **Không gom lô (lô 1)** | ρ = 3,33 / 2,50 = 1,33 > 1: hàng đợi tăng khoảng 0,83 yêu cầu mỗi giây. Mô phỏng: sau 300 s còn tồn 221 yêu cầu, trễ trung bình 38,78 s. Vi phạm ASR-1. Muốn dùng lô 1 phải có thêm GPU — vi phạm TC-1/BC-1. |
| **BATCH_SIZE = 8, MAX_WAIT = 50 ms** | Dự trữ năng lực lớn hơn (ρ = 0,375) nhưng ở tải cao điểm dự kiến thì không nhanh hơn lô 4: mô phỏng cho cùng trễ trung bình 0,78 s vì lô hiếm khi đầy (trung bình 1,96). Khi tải đột biến làm lô đầy thật, một lô chạy 0,9 s và yêu cầu vừa lỡ lô chờ tới 1,85 s > 1,5 s. Lô 4 chặn thời gian một lô ở 0,6 s (trường hợp tương ứng: 1,25 s). |
| **MAX_WAIT = 500 ms** | Lô lớn hơn (trung bình 3,12 với lô 4) nhưng mỗi yêu cầu đầu lô chờ thêm tới 0,5 s; mô phỏng cho p95 = 1,52 s (lô 4) và 1,79 s (lô 8), vượt giới hạn TTFT. |
| **MAX_WAIT = 1 ms** | Ở tải này cho trễ trung bình thấp hơn một chút (0,74 s so với 0,78 s) và vẫn ổn định. Không chọn vì khác biệt nằm trong sai số của mô phỏng, trong khi 50 ms cho lô lớn hơn một chút (1,91 so với 1,77) nên dùng GPU hiệu quả hơn khi tải tăng. Đây là phương án gần nhất; nên so lại bằng số đo thật. |

## Consequences

### Tích cực

- Đáp ứng tải cao điểm với dự trữ 100% (μ = 6,67 req/s so với λ = 3,33 req/s).
- Thời gian chạy một lô không quá 0,6 s, nên cả hai trường hợp ước lượng (0,65 s và 1,25 s) nằm trong giới hạn TTFT; p95 mô phỏng 1,11 s.
- Không cần thêm phần cứng.

### Tiêu cực / rủi ro

- **Phần đuôi sát giới hạn.** Độ trễ lớn nhất trong mô phỏng là 1,50 s, bằng đúng giới hạn, và chưa cộng thời gian truy xuất RAG đứng trước LLM. Nếu truy xuất mất thêm vài trăm mili-giây thì một phần yêu cầu sẽ vượt ASR-1. Cấu hình này đạt ở p95 chứ chưa chắc đạt ở mọi yêu cầu.
- **Trần thông lượng thấp hơn lô 8 khoảng 25%** (6,67 so với 8,89 req/s). Ước lượng chỉ tính tải tra cứu; khi tóm tắt bệnh án dùng chung GPU chạy cùng lúc, tải thật có thể vượt trần và lô 4 quá tải trước lô 8.
- **Toàn bộ số liệu là giả định minh họa.** Thời gian lô 0,4 / 0,6 / 0,9 s chưa được đo trên RTX 4090 với mô hình thật; thời gian sinh của LLM còn phụ thuộc độ dài prompt và số token sinh ra. Nếu số đo thật khác nhiều, quyết định này phải làm lại.
- Mỗi yêu cầu đến lúc GPU rảnh luôn chịu thêm tối đa 50 ms chờ gom lô, kể cả ngoài giờ cao điểm khi không có gì để gom.

### Việc cần làm tiếp theo

1. Đo T(b) thực tế cho b = 1…8 trên RTX 4090 với mô hình được chọn; cập nhật sheet "Giả định".
2. Đo thời gian truy xuất RAG và trừ vào ngân sách TTFT.
3. Bổ sung tải tóm tắt bệnh án vào ước lượng λ.
4. Chốt ngưỡng độ dài hàng đợi và hành vi khi đầy (503 kèm thông báo cho bác sĩ).
5. Đặt cảnh báo khi `queue_length` hoặc p95 TTFT vượt ngưỡng trong 5 phút liên tục.
