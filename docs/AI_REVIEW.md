# AI review của `docs/SAD.md` (Nhiệm vụ 5, Lab 7)

Người rà soát: Claude, theo checklist của Lab Manual. Ngày: 2026-12-09. Phần nào kiểm tra bằng script thì ghi rõ cách kiểm tra để chạy lại được.

## Kết quả theo checklist

| # | Tiêu chí | Cách kiểm tra | Kết quả | Xử lý |
| --- | --- | --- | --- | --- |
| 1 | Thuật ngữ nhất quán với Glossary | Đối chiếu các thuật ngữ chính (TTFT, RAG, CAAN, PII, ADR, Circuit Breaker, golden set, canary, Data Drift, Utility Tree, Risk Theme, `degraded`, `allowed_role`) với mục 12 | Đủ mục. Phát hiện hai cách viết cùng một thành phần: "Qdrant (VectorStore)" trong sơ đồ Lab 4 và "Vector Store" trong C4 Lab 5; "LLM nội bộ" (Lab 4) và "Primary LLM Worker" (Lab 5) | Thêm mục Glossary "Vector Store"; mục "Primary LLM Worker" ghi rõ tên cũ "LLM nội bộ". Không sửa sơ đồ gốc của Lab 4, 5 |
| 2 | Mỗi ASR truy vết được tới quyết định và sơ đồ | Đọc mục 10.3 | Bản nháp: ASR-3 không có ADR | Thêm ADR-0005; sau khi sửa, mỗi ASR có ≥ 1 ADR và ≥ 2 sơ đồ |
| 3 | Không mâu thuẫn giữa các mục, tên thành phần khớp giữa mục 5 và mục 6 | Script: lấy mọi tên dạng `CamelCase` trong code span của SAD (31 tên), tìm trong toàn bộ sơ đồ `.mmd`, `.puml` và báo cáo Lab | 31/31 tên có trong nguồn gốc. Phát hiện mâu thuẫn mã ràng buộc giữa Lab 1 và các ADR; `AuditLogger` bị mô tả như hai thành phần | Thống nhất mã theo ADR, thêm cột đối chiếu (mục 2); ghi rõ một `AuditLogger` (mục 5.2) |
| 4 | Còn đánh dấu `[CẦN BỔ SUNG]` không | Đếm chuỗi `CẦN BỔ SUNG:` trong SAD | 0 | — |
| 5 | Số liệu có nguồn | Đối chiếu từng con số của mục 1.2, 2, 10, Tóm tắt điều hành về Lab 1, Lab 4, Lab 5, ADR | Có nguồn. Các ngưỡng mới của mục 8.2 không có trong Lab 1–6 | Ghi rõ "mục tiêu thiết kế đặt ở Lab 7" và đưa vào nợ kỹ thuật (mục 11.2) |
| 6 | Sơ đồ hiển thị được | Render cả 10 khối Mermaid bằng Mermaid CLI 11.4; 8 sơ đồ PlantUML render qua kroki.io | 10/10 Mermaid, 8/8 PlantUML render được. Chú giải Layered View Lab 2 bị vỡ cột | Sửa ký tự thoát trong `lab2/diagrams/*.puml` |

## Những gì AI review không đánh giá được

Các điểm này chuyển thành câu hỏi cho peer review (`docs/PEER_REVIEW.md`):

- Phác đồ, tên thuốc, quy trình khám trong ví dụ có đúng thực tế y khoa không.
- Đề xuất chia hai giai đoạn trong Tóm tắt điều hành có khả thi với nhân lực thật của bệnh viện không.
- Tóm tắt điều hành có thật sự dễ hiểu với một người không làm CNTT không — AI chỉ kiểm tra được việc không dùng thuật ngữ, không kiểm tra được cảm nhận của người đọc.
- Các ngưỡng thiết kế của LLMOps có hợp lý với hành vi thật của bác sĩ không.
