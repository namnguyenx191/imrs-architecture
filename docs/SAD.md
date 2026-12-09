# Hồ sơ kiến trúc phần mềm (SAD) — Intelligent Medical Record System (IMRS)

| | |
| --- | --- |
| **Môn học** | CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML) |
| **Khuôn mẫu** | arc42 (12 mục) |
| **Phiên bản** | 1.0 — 2026-12-09 |
| **Nhóm thực hiện** | Nguyễn Nam, Nguyễn Hữu Phước, Lê Đình Gia Bảo, Nguyễn Văn Nhật Huy, Nguyễn Hoàng Thắng |
| **Nguồn nội dung** | Sản phẩm Lab 1–6 trong repository này; mọi con số dẫn nguồn về một tệp Lab cụ thể |
| **Quy ước dấu vết** | AI soạn nháp từ sản phẩm Lab; chỗ nào sửa sau khi kiểm tra được đánh dấu bằng chú thích `<!-- SV sửa: ... -->` trong mã Markdown (xem Phụ lục B) |

## Mục lục

- [Tóm tắt điều hành (Executive Summary)](#tóm-tắt-điều-hành-executive-summary)
- [1. Introduction and Goals](#1-introduction-and-goals)
- [2. Constraints](#2-constraints)
- [3. Context and Scope](#3-context-and-scope)
- [4. Solution Strategy](#4-solution-strategy)
- [5. Building Block View](#5-building-block-view)
- [6. Runtime View](#6-runtime-view)
- [7. Deployment View](#7-deployment-view)
- [8. Crosscutting Concepts](#8-crosscutting-concepts) — gồm [8.2 LLMOps](#82-llmops--vòng-đời-vận-hành-thành-phần-ai)
- [9. Architecture Decisions](#9-architecture-decisions)
- [10. Quality Requirements](#10-quality-requirements) — gồm [10.3 Ma trận truy vết](#103-ma-trận-truy-vết-asr--quyết-định--thành-phần--sơ-đồ)
- [11. Risks and Technical Debt](#11-risks-and-technical-debt)
- [12. Glossary](#12-glossary)
- [Phụ lục A — Kết quả kiểm định trôi lệch (K-S)](#phụ-lục-a--kết-quả-kiểm-định-trôi-lệch-k-s)
- [Phụ lục B — Dấu vết Nháp – Kiểm – Sửa và so sánh văn phong](#phụ-lục-b--dấu-vết-nháp--kiểm--sửa-và-so-sánh-văn-phong)

## Tóm tắt điều hành (Executive Summary)

*Dành cho Ban giám đốc bệnh viện. Đọc trong khoảng 3 phút.*

**IMRS là gì.** Hệ thống Bệnh án Thông minh giúp bác sĩ làm ba việc nhanh hơn: tải bệnh án giấy và ảnh đơn thuốc lên để máy tự nhận ra tên bệnh, tên thuốc, liều dùng; hỏi đáp phác đồ điều trị bằng tiếng Việt và nhận câu trả lời có ghi rõ trích từ tài liệu nào; ghi âm lời dặn để máy chép thành văn bản.

### Lợi ích chính

- Bác sĩ tra cứu phác đồ trong vài giây thay vì lục tìm trong khoảng 5.000 tài liệu nội bộ. Mục tiêu đã chốt: câu trả lời bắt đầu hiện ra trong không quá 1,5 giây, kể cả giờ cao điểm 100 người dùng cùng lúc.
- Mỗi câu trả lời kèm nguồn trích dẫn, nên bác sĩ kiểm tra lại được trước khi dùng.
- Mọi lần xem dữ liệu và mọi thao tác của trợ lý AI đều được ghi nhật ký, phục vụ trực tiếp đợt đánh giá chuẩn quốc tế.

**Dữ liệu bệnh nhân được bảo vệ thế nào.** Toàn bộ hệ thống, kể cả trí tuệ nhân tạo, chạy trên máy chủ trong bệnh viện. Không có dữ liệu bệnh nhân nào được gửi ra Internet. Mạng máy chủ bị chặn mọi đường ra ngoài. Mỗi người chỉ thấy tài liệu đúng với vai trò của mình. Khi máy chủ trí tuệ nhân tạo chính gặp sự cố, hệ thống tự chuyển sang một mô hình dự phòng nhỏ hơn, cũng nằm trong bệnh viện, trong không quá 5 giây và báo cho bác sĩ biết đang chạy chế độ dự phòng.

### Chi phí và tiến độ so với giới hạn 15.000 USD / 4 tháng

- Thiết kế không cần mua thêm máy chủ đồ họa: dùng đúng một card RTX 4090 bệnh viện đã có, và toàn bộ phần mềm nền là mã nguồn mở, không có phí bản quyền hay phí thuê dịch vụ đám mây.
- Khoản chi thêm duy nhất về phần cứng mà thiết kế đề xuất là một máy chủ nhỏ để chạy an toàn các đoạn phân tích số liệu do trợ lý AI tự viết. Khoản này phải nằm trong ngân sách còn lại; dự toán chi tiết sẽ lập khi chốt cấu hình máy.
- Rủi ro lớn nhất về tiến độ là tính năng "trợ lý đa tác nhân" (tóm tắt bệnh án, kiểm tra tương tác thuốc, đề xuất lịch tái khám). Muốn an toàn, tính năng này cần thêm sáu lớp kiểm soát, và khó kịp trong 4 tháng nếu làm cùng lúc với phần tra cứu.

### Đề xuất cho Ban giám đốc

1. **Giai đoạn 1 (trong 4 tháng):** tra cứu phác đồ có trích dẫn, nhận dạng bệnh án, chép lời dặn, cơ chế dự phòng khi AI chính lỗi. Đây là phần đã được thiết kế và đánh giá đầy đủ.
2. **Giai đoạn 2 (sau kiểm thử lâm sàng):** trợ lý đa tác nhân, với nguyên tắc AI chỉ *đề xuất*; mọi thao tác ghi như đặt lịch đều phải có bác sĩ bấm xác nhận.

### Ba rủi ro cần Ban giám đốc theo dõi

| Rủi ro | Hậu quả | Cách kiểm soát |
| --- | --- | --- |
| Giờ cao điểm câu trả lời chậm sát giới hạn 1,5 giây | Bác sĩ phải chờ lâu hơn cam kết | Theo dõi tự động, cảnh báo khi vượt ngưỡng trong 5 phút liên tục |
| Một phác đồ chuyên môn bị gắn nhầm nhãn "dành cho bệnh nhân" | Bệnh nhân đọc được tài liệu không dành cho họ | Người thứ hai duyệt nhãn trước khi nạp tài liệu |
| Trợ lý AI làm sai do đọc phải tài liệu có câu lệnh ẩn | Thao tác sai trên hệ thống thật | AI không tự ghi được gì; mọi thao tác ghi cần bác sĩ xác nhận |

## 1. Introduction and Goals

### 1.1 Bài toán và chức năng chính

IMRS cho phép bác sĩ tải lên bệnh án không cấu trúc (PDF, ảnh chụp đơn thuốc), tự động trích xuất thực thể y khoa (NER), tra cứu phác đồ điều trị qua giao diện chat tích hợp AI (kiến trúc RAG trên khoảng 5.000 tài liệu PDF nội bộ, Lab 4) và chép lời dặn ghi âm thành văn bản (Lab 3). Phần mở rộng là trợ lý hành chính lâm sàng đa tác nhân CAAN (Lab 6).

| Chức năng | Mô tả | Nguồn |
| --- | --- | --- |
| Nhận dạng bệnh án | Tải PDF/ảnh, trích xuất bệnh, thuốc, liều dùng (`RecordParser`) | Lab 1, Lab 2 |
| Tra cứu phác đồ | Hỏi bằng ngôn ngữ tự nhiên, trả lời có trích dẫn, lọc theo vai trò | Lab 4 |
| Chép lời dặn | Tải tệp âm thanh, xử lý Speech-to-Text bất đồng bộ (`TranscriptionWorker`) | Lab 3 |
| Phục vụ mô hình LLM | Một LLM nội bộ trên 1 GPU phục vụ tra cứu và tóm tắt bệnh án | Lab 5 |
| Trợ lý đa tác nhân (CAAN) | Tóm tắt bệnh án, kiểm tra tương tác thuốc, đề xuất lịch tái khám, phân tích chỉ số xét nghiệm | Lab 6 |

### 1.2 Mục tiêu chất lượng hàng đầu

Ba ASR của Lab 1 (`lab1/LAB1_REPORT.md`, mục 3) là ba mục tiêu chất lượng quan trọng nhất:

| Ưu tiên | Mã | Thuộc tính | Mục tiêu (Response Measure) |
| --- | --- | --- | --- |
| 1 | ASR-2 | Security (PII) | 0% bản ghi ngoài quyền bị trả về; 100% yêu cầu bị chặn có nhật ký bảo mật trong ≤ 1 s |
| 2 | ASR-1 | Performance | TTFT p95 ≤ 1,5 s, p99 ≤ 2,5 s khi 100 kết nối đồng thời; lỗi/timeout < 1% |
| 3 | ASR-3 | Availability | Phát hiện LLM lỗi ≤ 3 s; chuyển sang mô hình dự phòng ≤ 5 s; 0 lần ứng dụng chính bị sập |

### 1.3 Stakeholders

| Stakeholder | Mối quan tâm | Mục liên quan |
| --- | --- | --- |
| Ban giám đốc bệnh viện | Chi phí trong 15.000 USD, kịp 4 tháng, qua đợt đánh giá chuẩn quốc tế | Tóm tắt điều hành, mục 2, 11 |
| Bác sĩ | Trả lời nhanh, có nguồn, không bị hệ thống tự làm thay việc ghi | 1.2, 6, 8.3 |
| Bệnh nhân | Chỉ thấy tài liệu hướng dẫn dành cho mình; dữ liệu không bị lộ | 8.1 |
| Quản trị CNTT bệnh viện | Vận hành trên 1 GPU, giám sát, truy vết sự cố, cập nhật ngoại tuyến | 7, 8.2, 8.5 |
| Nhóm phát triển | Thay được mô hình embedding, thêm agent/công cụ mới không sửa chỗ khác | 5, 9 |

## 2. Constraints

<!-- SV sửa: bản nháp AI dùng lẫn hai bộ mã ràng buộc (Lab 1 đánh TC-1..TC-3, BC-1..BC-3; Lab 4–6 và các ADR dùng bộ mã rút gọn của context-pack). Đã thống nhất theo bộ mã của ADR và thêm cột đối chiếu sang mã Lab 1. -->

SAD dùng bộ mã của `context-pack.md` (cũng là mã các ADR dẫn chiếu). Cột cuối đối chiếu với mã trong `lab1/LAB1_REPORT.md`.

| Mã | Loại | Ràng buộc | Hệ quả bắt buộc lên kiến trúc | Mã Lab 1 |
| --- | --- | --- | --- | --- |
| TC-1 | Kỹ thuật | Chạy trên cụm máy chủ nội bộ bệnh viện, có sẵn 1 GPU NVIDIA RTX 4090 (24 GB VRAM) | Tự vận hành mọi thành phần; LLM, embedding, STT phải vừa 24 GB VRAM; GPU là tài nguyên dùng chung và là điểm lỗi đơn | TC-1, TC-2 |
| TC-2 | Kỹ thuật (nguồn gốc pháp lý) | Dữ liệu y tế của bệnh nhân tuyệt đối không được gửi ra ngoài mạng bệnh viện (luật an toàn dữ liệu y tế, PII) | Không dùng API LLM/embedding/vector DB đám mây; chặn egress ở tầng mạng; mô hình dự phòng cũng phải nội bộ | TC-3 |
| BC-1 | Kinh doanh | Ngân sách tối đa 15.000 USD | Ưu tiên mã nguồn mở; không mua thêm GPU | BC-1 |
| BC-2 | Kinh doanh | Hoàn thành và kiểm thử lâm sàng trong 4 tháng, kịp đợt đánh giá chuẩn quốc tế | Kiến trúc đơn giản, thành phần có sẵn; nhật ký phục vụ kiểm toán phải sẵn sàng | BC-2, BC-3 |

Ràng buộc suy ra (Lab 1, mục 2.3): DC-1 không dùng API AI đám mây cho dữ liệu bệnh nhân; DC-2 mô hình dự phòng chạy ngoại tuyến trong mạng nội bộ; DC-3 không mở rộng ngang được suy luận AI vì không có GPU thứ hai; DC-4 dữ liệu kiểm thử và dữ liệu đưa vào công cụ AI công cộng phải là dữ liệu giả lập.

## 3. Context and Scope

### 3.1 Ngữ cảnh nghiệp vụ (C4 Level 1)

Nguồn: `lab5/diagrams/c4-l1-context.mmd`.

```mermaid
flowchart TB
  doctor(["<b>Bác sĩ</b><br/><i>[Person]</i><br/>Tải bệnh án, tra cứu phác đồ,<br/>xem tóm tắt bệnh án"]):::person
  patient(["<b>Bệnh nhân</b><br/><i>[Person]</i><br/>Đọc tài liệu hướng dẫn<br/>dành cho bệnh nhân"]):::person
  imrs["<b>IMRS</b><br/><i>[Software System]</i><br/>Intelligent Medical Record System:<br/>trích xuất bệnh án, trợ lý tra cứu phác đồ (RAG),<br/>tóm tắt bệnh án bằng LLM nội bộ"]:::system
  his["<b>HIS</b><br/><i>[External System]</i><br/>Hệ thống thông tin bệnh viện:<br/>hồ sơ hành chính, lịch khám"]:::ext

  doctor -->|"Tải bệnh án, đặt câu hỏi, nhận câu trả lời<br/>[HTTPS, mạng nội bộ]"| imrs
  patient -->|"Tra cứu tài liệu hướng dẫn<br/>[HTTPS, mạng nội bộ]"| imrs
  imrs -->|"Đọc thông tin hành chính bệnh nhân<br/>[REST nội bộ]"| his

  subgraph legend["Chú giải"]
    direction LR
    l1(["Person"]):::person
    l2["Hệ thống đang thiết kế"]:::system
    l3["Hệ thống bên ngoài"]:::ext
    l4["Mũi tên: hành động [giao thức]"]:::note
  end
  classDef person fill:#08427b,stroke:#052e56,color:#ffffff
  classDef system fill:#1168bd,stroke:#0b4884,color:#ffffff
  classDef ext fill:#8a8a8a,stroke:#5f5f5f,color:#ffffff
  classDef container fill:#438dd5,stroke:#2e6295,color:#ffffff
  classDef component fill:#85bbf0,stroke:#5d82a8,color:#000000
  classDef note fill:#ffffff,stroke:#999999,color:#000000
```

| Đối tác | Trao đổi với IMRS |
| --- | --- |
| Bác sĩ | Tải bệnh án, tra cứu phác đồ, xem tóm tắt, gửi yêu cầu tổng hợp cho CAAN, xác nhận đề xuất ghi lịch |
| Bệnh nhân | Đọc tài liệu hướng dẫn qua kiosk / Wi-Fi nội bộ (chỉ tài liệu có `allowed_role = patient`) |
| HIS của bệnh viện | Hệ thống sẵn có; IMRS gọi qua REST nội bộ |

### 3.2 Ngữ cảnh kỹ thuật

| Kênh | Giao thức | Ghi chú |
| --- | --- | --- |
| Trình duyệt → API Gateway | HTTPS 443; SSE cho luồng câu trả lời | Chỉ từ mạng nội bộ |
| IMRS Backend → LLM Serving Gateway | HTTP/REST, streaming | Lab 5, C4 Level 2–3 |
| VectorDBConnector → Qdrant | gRPC 6334 | Lab 2 Layered View, ADR-0001 |
| RelationalDBConnector → PostgreSQL | SQL TCP 5432 | Lab 2 |
| APIGateway / TranscriptionWorker ↔ RabbitMQ | AMQP 0-9-1 | Lab 3 C&C View |
| Mọi vùng máy chủ → Internet | **Bị chặn** (egress deny-all) | Lab 5 Deployment View, TC-2 |

## 4. Solution Strategy

| Quyết định then chốt | Lý do / ASR phục vụ | Nguồn |
| --- | --- | --- |
| Kiến trúc phân lớp 4 tầng, phụ thuộc một chiều; truy cập dữ liệu qua interface `IRecordRepository`, `IVectorSearch` | Dễ bảo trì, thay kho dữ liệu không sửa tầng nghiệp vụ | Lab 2 |
| Xử lý âm thanh bất đồng bộ qua RabbitMQ, trả `202 Accepted` ngay | Bác sĩ không phải chờ suy luận STT; tải được san đều qua hàng đợi | Lab 3 |
| RAG nội bộ: Qdrant tự triển khai, embedding đa ngôn ngữ chạy nội bộ | TC-2, ASR-1, ASR-2 | Lab 4, ADR-0001 |
| Lọc quyền ngay trong truy vấn vector (pre-filter), vai trò do máy chủ xác định | ASR-2 (0% rò rỉ) | ADR-0002 |
| Dynamic batching `BATCH_SIZE = 4`, `MAX_WAIT_TIME = 50 ms`, kèm giới hạn hàng đợi | ASR-1 trên 1 GPU | ADR-0003 |
| Circuit Breaker chuyển sang Fallback LLM Worker nội bộ, gắn cờ `degraded` | ASR-3 | ADR-0005 |
| Guardrail của CAAN thực thi bằng mã điều phối và hạ tầng, nằm ngoài LLM | ASR-1, ASR-2, an toàn người bệnh | ADR-0004 |
| Vòng đời LLMOps khép kín: registry, golden set, canary, giám sát, phát hiện trôi lệch, rollback | Giữ chất lượng sau khi vận hành | Mục 8.2 |

## 5. Building Block View

### 5.1 Cấp 1 — Phân lớp tĩnh (Lab 2)

Nguồn: `lab2/diagrams/layered-view.puml`. Mọi mũi tên giữa các tầng chỉ đi xuống; tầng nghiệp vụ phụ thuộc vào interface của tầng persistence chứ không phụ thuộc vào sản phẩm CSDL.

![Layered View](images/layered-view.png)

### 5.2 Cấp 2 — Container (C4 Level 2, Lab 5)

Nguồn: `lab5/diagrams/c4-l2-container.mmd` (bản C4-PlantUML: `lab5/diagrams/c4-l2-container.puml`).

```mermaid
flowchart TB
  doctor(["<b>Bác sĩ</b><br/><i>[Person]</i>"]):::person
  patient(["<b>Bệnh nhân</b><br/><i>[Person]</i>"]):::person
  his["<b>HIS</b><br/><i>[External System]</i><br/>Hồ sơ hành chính, lịch khám"]:::ext

  subgraph imrs["IMRS [Software System] — toàn bộ nằm trong mạng nội bộ bệnh viện"]
    web["<b>Web App</b><br/><i>[Container: SPA trên trình duyệt]</i><br/>Giao diện chat, tải bệnh án,<br/>hiển thị trạng thái degraded"]:::container
    gw["<b>API Gateway</b><br/><i>[Container: Reverse proxy]</i><br/>Điểm vào duy nhất, kết thúc TLS,<br/>kiểm tra đầu vào"]:::container
    be["<b>IMRS Backend</b><br/><i>[Container: Python/FastAPI]</i><br/>Điều phối nghiệp vụ và truy vấn RAG<br/>(QueryOrchestrator, PIIRedactor, AccessPolicy...)"]:::container
    llmgw["<b>LLM Serving Gateway</b><br/><i>[Container: Python/asyncio]</i><br/>Giới hạn tần suất, cache, gom lô,<br/>ngắt mạch, chuyển mô hình dự phòng"]:::container
    primary["<b>Primary LLM Worker</b><br/><i>[Container: máy chủ suy luận, GPU RTX 4090]</i><br/>Mô hình chính"]:::container
    fallback["<b>Fallback LLM Worker</b><br/><i>[Container: máy chủ suy luận, CPU]</i><br/>Mô hình nhỏ dự phòng"]:::container
    mq[["<b>Message Queue</b><br/><i>[Container: RabbitMQ]</i><br/>Tác vụ nền: tóm tắt bệnh án, STT"]]:::container
    vs[("<b>Vector Store</b><br/><i>[Container: Qdrant]</i><br/>Vector đoạn phác đồ<br/>+ metadata allowed_role")]:::container
    pg[("<b>PostgreSQL</b><br/><i>[Container: PostgreSQL]</i><br/>Bệnh án, người dùng,<br/>vai trò, audit log")]:::container
    redis[("<b>Cache Store</b><br/><i>[Container: Redis]</i><br/>Câu trả lời đã sinh<br/>(khóa gồm cả vai trò)")]:::container
  end

  doctor -->|"Dùng giao diện<br/>[HTTPS]"| web
  patient -->|"Dùng giao diện<br/>[HTTPS]"| web
  web -->|"Gọi API, nhận luồng token<br/>[HTTPS/REST, SSE]"| gw
  gw -->|"Chuyển tiếp yêu cầu hợp lệ<br/>[HTTP/REST]"| be
  be -->|"Đọc/ghi dữ liệu nghiệp vụ, audit<br/>[SQL/TCP]"| pg
  be -->|"Tìm top-k có lọc allowed_role<br/>[gRPC]"| vs
  be -->|"Gửi và nhận tác vụ nền<br/>[AMQP]"| mq
  be -->|"Gửi yêu cầu suy luận<br/>[HTTP/REST, streaming]"| llmgw
  be -->|"Đọc thông tin hành chính<br/>[REST nội bộ]"| his
  llmgw -->|"Suy luận theo lô<br/>[HTTP, streaming]"| primary
  llmgw -->|"Suy luận khi mô hình chính lỗi<br/>[HTTP, streaming]"| fallback
  llmgw -->|"Tra/lưu câu trả lời<br/>[RESP/TCP]"| redis

  subgraph legend["Chú giải"]
    direction LR
    l1(["Person"]):::person
    l2["Container"]:::container
    l5[("Container lưu trữ")]:::container
    l6[["Container hàng đợi"]]:::container
    l3["Hệ thống bên ngoài"]:::ext
    l4["Mũi tên: hành động [giao thức]"]:::note
  end
  classDef person fill:#08427b,stroke:#052e56,color:#ffffff
  classDef system fill:#1168bd,stroke:#0b4884,color:#ffffff
  classDef ext fill:#8a8a8a,stroke:#5f5f5f,color:#ffffff
  classDef container fill:#438dd5,stroke:#2e6295,color:#ffffff
  classDef component fill:#85bbf0,stroke:#5d82a8,color:#000000
  classDef note fill:#ffffff,stroke:#999999,color:#000000
```

| Container | Trách nhiệm | Thành phần Lab 2–4 bên trong |
| --- | --- | --- |
| Web App | Giao diện bác sĩ và bệnh nhân | `WebUIController`, `SpeechInterface` |
| API Gateway | Điểm vào duy nhất, kiểm tra đầu vào, upload âm thanh | `APIGateway` (Lab 3) |
| IMRS Backend | Nghiệp vụ, điều phối RAG, phân quyền, che PII, ghi audit | `RecordParser`, `PIIRedactor`, `QueryOrchestrator`, `AccessPolicy`, `AuditLogger`, `EmbeddingService`, `VectorDBConnector`, `RelationalDBConnector` |
| LLM Serving Gateway | Định tuyến, giới hạn tần suất, cache, gom lô, ngắt mạch | Xem 5.3 |
| Primary / Fallback LLM Worker | Suy luận trên GPU / CPU | — |
| PostgreSQL, Vector Store (Qdrant), Cache Store (Redis), Message Queue (RabbitMQ) | Lưu trữ và hàng đợi | — |

<!-- SV sửa: Lab 4 đặt AuditLogger trong luồng RAG, Lab 6 đặt AuditLogger trong CAAN. Đã ghi rõ đây là cùng một thành phần của IMRS Backend, ghi vào cùng bảng audit_log trong PostgreSQL, để mục 5 và mục 8 không mâu thuẫn. -->

### 5.3 Cấp 3 — LLM Serving Gateway (C4 Level 3, Lab 5)

Nguồn: `lab5/diagrams/c4-l3-component.mmd`.

```mermaid
flowchart TB
  be["<b>IMRS Backend</b><br/><i>[Container: Python/FastAPI]</i><br/>Điều phối nghiệp vụ và truy vấn RAG"]:::container

  subgraph gw["LLM Serving Gateway [Container: Python/asyncio]"]
    router["<b>RequestRouter</b><br/><i>[Component: Python]</i><br/>Định tuyến yêu cầu<br/>theo loại tác vụ"]:::component
    limiter["<b>RateLimiter</b><br/><i>[Component: Token bucket trong bộ nhớ]</i><br/>Giới hạn tần suất<br/>theo người dùng"]:::component
    cache["<b>ResponseCache</b><br/><i>[Component: Redis client]</i><br/>Trả lời lại câu hỏi trùng lặp<br/>(khóa gồm cả vai trò)"]:::component
    batcher["<b>BatchScheduler</b><br/><i>[Component: asyncio queue]</i><br/>Gom lô động theo<br/>BATCH_SIZE / MAX_WAIT"]:::component
    breaker["<b>CircuitBreaker</b><br/><i>[Component: Python]</i><br/>Theo dõi lỗi, chuyển sang<br/>mô hình dự phòng"]:::component
    metrics["<b>MetricsExporter</b><br/><i>[Component: Python]</i><br/>Phơi số đo: TTFT, độ dài hàng đợi,<br/>trạng thái ngắt mạch, tỉ lệ cache hit"]:::component
  end

  primary["<b>Primary LLM Worker</b><br/><i>[Container: GPU RTX 4090]</i><br/>Mô hình chính"]:::container
  fallback["<b>Fallback LLM Worker</b><br/><i>[Container: CPU]</i><br/>Mô hình nhỏ dự phòng"]:::container
  redis[("<b>Cache Store</b><br/><i>[Container: Redis]</i>")]:::container

  be -->|"Gửi yêu cầu suy luận<br/>[HTTP/REST, streaming]"| router
  router -->|"1. Kiểm tra hạn mức<br/>[gọi hàm]"| limiter
  router -->|"2. Tra và lưu câu trả lời<br/>[gọi hàm]"| cache
  router -->|"3. Xếp yêu cầu vào hàng đợi<br/>[asyncio queue]"| batcher
  batcher -->|"4. Giao lô suy luận<br/>[gọi hàm]"| breaker
  breaker -->|"5a. Suy luận khi Closed / thử khi Half-Open<br/>[HTTP, streaming]"| primary
  breaker -->|"5b. Suy luận khi Open<br/>[HTTP, streaming]"| fallback
  cache -->|"Đọc/ghi<br/>[RESP/TCP]"| redis
  limiter -.->|"Số yêu cầu bị từ chối<br/>[gọi hàm]"| metrics
  batcher -.->|"Độ dài hàng đợi, kích thước lô<br/>[gọi hàm]"| metrics
  breaker -.->|"Trạng thái, số lỗi<br/>[gọi hàm]"| metrics

  subgraph legend["Chú giải"]
    direction LR
    l1["Component"]:::component
    l2["Container"]:::container
    l3[("Container lưu trữ")]:::container
    l4["Mũi tên liền: lời gọi xử lý yêu cầu [giao thức]<br/>Mũi tên đứt: báo số đo"]:::note
  end
  classDef person fill:#08427b,stroke:#052e56,color:#ffffff
  classDef system fill:#1168bd,stroke:#0b4884,color:#ffffff
  classDef ext fill:#8a8a8a,stroke:#5f5f5f,color:#ffffff
  classDef container fill:#438dd5,stroke:#2e6295,color:#ffffff
  classDef component fill:#85bbf0,stroke:#5d82a8,color:#000000
  classDef note fill:#ffffff,stroke:#999999,color:#000000
```

### 5.4 Cấp 3 — Module RecordParser và mô hình dữ liệu (Lab 2)

Class Diagram (`lab2/diagrams/class-diagram.puml`): `RecordParser` phụ thuộc vào interface `IExtractionEngine` và `IOcrService`, nên đổi engine NER (luật hay mô hình transformer) không phải sửa `RecordParser`.

![Class Diagram RecordParser](images/class-diagram.png)

Mô hình dữ liệu (`lab2/diagrams/data-model.puml`): Patient 1 — 0..* MedicalRecord; AILog tham chiếu tùy chọn tới Patient và MedicalRecord; cột PII được mã hóa (`_enc`).

![Data Model](images/data-model.png)

### 5.5 Trợ lý đa tác nhân CAAN sau cải tiến (Lab 6)

Nguồn: `lab6/diagrams/caan-after.mmd`. Các thành phần guardrail (`ExecutionGovernor`, `ToolGateway`, `ContentGuard`, `ApprovalQueue`, `AuditLogger`, sandbox cho `CodeExecutionTool`) nằm giữa agent và hệ thống thật.

```mermaid
flowchart TB
  doc(["Bác sĩ"]):::actor
  subgraph appsrv["Máy chủ ứng dụng"]
    GOV["<b>ExecutionGovernor</b><br/>MAX_STEPS, ngân sách token, timeout tổng,<br/>retry có backoff, trạng thái FAILED"]:::guard
    O["<b>OrchestratorAgent</b><br/>Đề xuất bước tiếp theo<br/>(không tự quyết định dừng)"]:::agent
    TG["<b>ToolGateway</b><br/>Danh sách công cụ cho phép theo agent,<br/>kiểm tra tham số, khóa idempotency"]:::guard
    S["<b>SummaryAgent</b><br/>chỉ đọc RAG"]:::agent
    D["<b>DrugInteractionAgent</b><br/>chỉ đọc API thuốc"]:::agent
    K["<b>SchedulingAgent</b><br/>chỉ tạo ĐỀ XUẤT lịch"]:::agent
    A["<b>DataAnalysisAgent</b><br/>chỉ gọi sandbox"]:::agent
    CG["<b>ContentGuard</b><br/>Đánh dấu nội dung truy xuất là dữ liệu,<br/>che PII, gắn nhãn nguồn"]:::guard
    APQ["<b>ApprovalQueue</b><br/>Hành động ghi chờ bác sĩ xác nhận"]:::guard
    AUD["<b>AuditLogger</b><br/>Ghi mọi lời gọi công cụ"]:::guard
  end
  subgraph sbx["Node sandbox tách biệt"]
    CE["<b>CodeExecutionTool</b><br/>Container: USER sandbox, --network none,<br/>--memory=256m --cpus=0.5, --read-only, timeout"]:::guard
  end
  LLM["LLM nội bộ<br/>(qua LLM Serving Gateway)"]:::infra
  RAG["Phân hệ RAG (Lab 4)"]:::infra
  DRUG["API CSDL tương tác thuốc"]:::infra
  SCHED["API hệ thống lịch khám"]:::infra
  R[("Redis: khóa theo phiên<br/>sess:&lt;session&gt;:task:&lt;id&gt;, có TTL, ACL")]:::infra
  PG[("PostgreSQL: audit_log")]:::infra

  doc -->|"1. Yêu cầu tổng hợp [HTTPS]"| GOV
  GOV -->|"2. Cho phép bước kế tiếp nếu còn ngân sách"| O
  O -->|"3. Lập kế hoạch [HTTP]"| LLM
  O -->|"4. Yêu cầu gọi công cụ"| TG
  TG -->|"gọi nếu được phép"| S
  TG -->|"gọi nếu được phép"| D
  TG -->|"gọi nếu được phép"| K
  TG -->|"gọi nếu được phép"| A
  S -->|"truy xuất [HTTP]"| RAG
  S -->|"đoạn truy xuất"| CG
  CG -->|"dữ liệu đã đóng khung"| O
  D -->|"đọc [REST]"| DRUG
  K -->|"đề xuất lịch"| APQ
  APQ -->|"5. Hiển thị đề xuất, chờ xác nhận"| doc
  doc -->|"6. Xác nhận / từ chối"| APQ
  APQ -->|"7. GHI lịch sau khi xác nhận [REST]"| SCHED
  A -->|"mã + dữ liệu đầu vào [HTTP nội bộ]"| CE
  TG -.->|"ghi mọi lời gọi"| AUD
  APQ -.->|"ghi quyết định của bác sĩ"| AUD
  GOV -.->|"ghi số bước, token, kết cục"| AUD
  AUD -->|"INSERT [SQL]"| PG
  GOV -->|"đọc/ghi trạng thái phiên"| R
  GOV -->|"8. Kết quả hoặc FAILED kèm lý do"| doc

  subgraph legend["Chú giải"]
    direction LR
    l1["Agent"]:::agent
    l2["Dịch vụ / hạ tầng"]:::infra
    l3["Guardrail mới"]:::guard
  end
  classDef actor fill:#08427b,stroke:#052e56,color:#ffffff
  classDef agent fill:#438dd5,stroke:#2e6295,color:#ffffff
  classDef infra fill:#e0e0e0,stroke:#8a8a8a,color:#000000
  classDef guard fill:#d4edda,stroke:#1e7e34,color:#000000
```

## 6. Runtime View

### 6.1 Bác sĩ tra cứu phác đồ có lọc quyền và trích dẫn (Lab 4)

Nguồn: `lab4/diagrams/rag-sequence.mmd`. Vai trò do `AccessPolicy` xác định phía máy chủ; `VectorDBConnector` luôn gắn điều kiện `allowed_role`; nhánh không tìm thấy tài liệu không gọi LLM.

```mermaid
sequenceDiagram
  autonumber
  actor Doc as Bác sĩ
  participant UI as WebUIController
  participant GW as APIGateway
  participant QO as QueryOrchestrator
  participant AP as AccessPolicy
  participant RC as ResponseCache
  participant ES as EmbeddingService
  participant VC as VectorDBConnector
  participant VS as Qdrant (VectorStore)
  participant PR as PIIRedactor
  participant PB as PromptBuilder
  participant LLM as LLM nội bộ
  participant AL as AuditLogger

  Doc->>UI: Nhập câu hỏi tra cứu phác đồ
  UI->>GW: POST /rag/query (câu hỏi, JWT) [HTTPS/REST]
  GW->>QO: chuyển tiếp sau khi kiểm tra đầu vào [HTTP/REST nội bộ]
  QO->>AP: authorize(JWT)
  AP-->>QO: vai trò đã xác thực phía máy chủ (doctor)
  QO->>RC: get(hash(câu hỏi), vai trò)
  RC-->>QO: cache miss
  Note over QO,RC: Nếu cache hit: trả ngay câu trả lời đã lưu kèm trích dẫn, không truy xuất và không gọi LLM
  QO->>ES: embed(câu hỏi) [HTTP/REST]
  ES-->>QO: vector câu hỏi
  QO->>VC: search(vector, k, vai trò)
  VC->>VS: query top-k, filter allowed_role = doctor [gRPC]
  VS-->>VC: danh sách đoạn + điểm Cosine
  VC-->>QO: các đoạn được phép truy cập

  alt Không có đoạn nào đạt ngưỡng tương đồng
    QO-)AL: log(user, câu hỏi, kết quả = NO_MATCH)
    QO-->>GW: 200 "Không tìm thấy tài liệu phù hợp" (không gọi LLM)
    GW-->>UI: chuyển tiếp phản hồi
    UI-->>Doc: Thông báo không tìm thấy, gợi ý diễn đạt lại
  else Có đoạn phù hợp
    QO->>PR: redact(câu hỏi + các đoạn)
    PR-->>QO: văn bản đã che PII
    QO->>PB: build(câu hỏi, đoạn, mã nguồn trích dẫn)
    PB-->>QO: prompt
    QO->>LLM: generate(prompt, stream = true) [HTTP/REST]
    LLM-->>QO: luồng token trả lời
    QO-->>GW: luồng token + danh sách trích dẫn [SSE]
    GW-->>UI: chuyển tiếp luồng [SSE]
    UI-->>Doc: Hiển thị câu trả lời kèm nguồn
    QO->>RC: set(hash(câu hỏi), vai trò, câu trả lời)
    RC-->>QO: OK
    QO-)AL: log(user, câu hỏi, doc_id đã dùng, kết quả = ANSWERED)
  end
```

### 6.2 Tải lên ghi âm lời dặn, xử lý bất đồng bộ (Lab 3)

Nguồn: `lab3/diagrams/sequence-async-upload.puml`. API Gateway trả `202 Accepted` sau khi lưu tệp và đẩy sự kiện vào hàng đợi; `TranscriptionWorker` xử lý nền, thất bại 3 lần thì thông điệp vào hàng `audio.dlq`.

![Sequence tải ghi âm](images/sequence-async-upload.png)

C&C View tương ứng (`lab3/diagrams/cc-view.puml`):

![C&C View](images/cc-view.png)

### 6.3 LLM chính lỗi — Circuit Breaker và chế độ suy giảm (Lab 5)

Nguồn: `lab5/diagrams/sequence-circuit-breaker.mmd`. Thể hiện đủ ba trạng thái CLOSED → OPEN → HALF-OPEN (ADR-0005).

```mermaid
sequenceDiagram
  autonumber
  actor Doc as Bác sĩ
  participant Web as Web App
  participant BE as IMRS Backend
  participant RR as RequestRouter
  participant CB as CircuitBreaker
  participant P as Primary LLM Worker
  participant F as Fallback LLM Worker

  Note over CB: Trạng thái CLOSED (bình thường). Tham số: REQUEST_TIMEOUT, FAILURE_THRESHOLD = 3, OPEN_DURATION

  rect rgb(255, 243, 224)
  Note over Doc,F: Giai đoạn 1 - LLM chính quá thời gian chờ nhiều lần (CLOSED)
  loop 3 yêu cầu liên tiếp
    Doc->>Web: Gửi câu hỏi
    Web->>BE: POST /rag/query qua API Gateway [HTTPS/REST]
    BE->>RR: Yêu cầu suy luận [HTTP/REST, streaming]
    RR->>CB: Giao lô suy luận (qua BatchScheduler)
    CB->>P: generate(lô) [HTTP, streaming]
    P--xCB: Không phản hồi trong REQUEST_TIMEOUT
    CB->>CB: Tăng bộ đếm lỗi liên tiếp
    CB->>F: generate(lô) - chuyển yêu cầu đang dở
    F-->>CB: Luồng token
    CB-->>RR: Luồng token, degraded = true
    RR-->>BE: Luồng token, degraded = true
    BE-->>Web: Luồng token + cờ degraded [SSE]
    Web-->>Doc: Câu trả lời + thông báo "Đang chạy chế độ suy giảm"
  end
  CB->>CB: Bộ đếm lỗi = FAILURE_THRESHOLD, chuyển OPEN, bật đồng hồ OPEN_DURATION
  end

  rect rgb(255, 235, 238)
  Note over Doc,F: Giai đoạn 2 - OPEN: không gọi LLM chính
  Doc->>Web: Gửi câu hỏi
  Web->>BE: POST /rag/query qua API Gateway
  BE->>RR: Yêu cầu suy luận
  RR->>CB: Giao lô suy luận
  CB->>F: generate(lô) - đi thẳng tới dự phòng
  F-->>CB: Luồng token
  CB-->>RR: Luồng token, degraded = true
  RR-->>BE: Luồng token, degraded = true
  BE-->>Web: Luồng token + cờ degraded [SSE]
  Web-->>Doc: Câu trả lời + thông báo "Đang chạy chế độ suy giảm"
  end

  rect rgb(232, 245, 233)
  Note over Doc,F: Giai đoạn 3 - Hết OPEN_DURATION: HALF-OPEN, thử lại LLM chính
  CB->>CB: Hết OPEN_DURATION, chuyển HALF-OPEN
  Doc->>Web: Gửi câu hỏi
  Web->>BE: POST /rag/query qua API Gateway
  BE->>RR: Yêu cầu suy luận
  RR->>CB: Giao lô suy luận
  CB->>P: generate(lô thử) - chỉ cho 1 lô đi qua
  alt LLM chính đã hồi phục
    P-->>CB: Luồng token
    CB->>CB: Đặt lại bộ đếm, chuyển CLOSED
    CB-->>RR: Luồng token, degraded = false
    RR-->>BE: Luồng token, degraded = false
    BE-->>Web: Luồng token [SSE]
    Web-->>Doc: Câu trả lời, gỡ thông báo suy giảm
  else LLM chính vẫn lỗi
    P--xCB: Không phản hồi trong REQUEST_TIMEOUT
    CB->>CB: Chuyển lại OPEN, bật lại đồng hồ OPEN_DURATION
    CB->>F: generate(lô thử)
    F-->>CB: Luồng token
    CB-->>RR: Luồng token, degraded = true
    RR-->>BE: Luồng token, degraded = true
    BE-->>Web: Luồng token + cờ degraded [SSE]
    Web-->>Doc: Câu trả lời + thông báo "Đang chạy chế độ suy giảm"
  end
  end
```

### 6.4 Yêu cầu tổng hợp qua CAAN có guardrail (Lab 6)

Nguồn: `lab6/diagrams/caan-after-sequence.mmd`.

```mermaid
sequenceDiagram
  autonumber
  actor Doc as Bác sĩ
  participant G as ExecutionGovernor
  participant O as OrchestratorAgent
  participant T as ToolGateway
  participant S as SummaryAgent
  participant C as ContentGuard
  participant D as DrugInteractionAgent
  participant K as SchedulingAgent
  participant Q as ApprovalQueue
  participant L as AuditLogger

  Doc->>G: Yêu cầu tổng hợp
  G->>G: Tạo phiên: steps = 0, token = 0, bắt đầu đồng hồ timeout tổng
  loop Mỗi bước, khi steps < MAX_STEPS và còn ngân sách token và chưa quá timeout
    G->>O: Cho phép bước kế tiếp
    O-->>G: Đề xuất hành động (gọi công cụ X) hoặc "hoàn thành"
    G->>T: Thực thi hành động
    T->>T: Kiểm tra agent có quyền dùng công cụ, kiểm tra tham số
    T-)L: Ghi lời gọi công cụ
    alt Tóm tắt bệnh án
      T->>S: summarize(patient)
      S->>C: Đoạn truy xuất từ RAG
      C-->>S: Đoạn đã đóng khung là dữ liệu không tin cậy
      S-->>T: Bản tóm tắt kèm trích dẫn
    else Kiểm tra tương tác thuốc
      T->>D: check(danh sách thuốc)
      alt API lỗi
        D--xT: Lỗi / quá thời gian
        T->>D: Thử lại sau backoff (tối đa MAX_RETRIES)
        D--xT: Vẫn lỗi
        T-->>G: TOOL_FAILED
      else API trả lời
        D-->>T: Kết quả tương tác
      end
    else Đặt lịch tái khám
      T->>K: propose(lịch)
      K->>Q: Tạo đề xuất (kèm khóa idempotency)
      Q-->>T: PENDING_APPROVAL
    end
    T-->>G: Kết quả bước
    G->>G: steps + 1, cộng token đã dùng
  end
  alt Hoàn thành trong giới hạn
    G-->>Doc: Bản tóm tắt + kết quả tương tác + đề xuất lịch chờ xác nhận
    Doc->>Q: Xác nhận đề xuất lịch
    Q->>Q: Ghi lịch qua API lịch khám (một lần, theo khóa idempotency)
    Q-)L: Ghi quyết định của bác sĩ
    Q-->>Doc: Đã đặt lịch
  else Vượt MAX_STEPS / ngân sách token / timeout, hoặc TOOL_FAILED
    G->>G: Chuyển trạng thái FAILED
    G-)L: Ghi kết cục và lý do
    G-->>Doc: Thông báo thất bại, nêu phần đã làm được và phần chưa làm
  end
```

## 7. Deployment View

Nguồn: `lab5/diagrams/deployment.mmd`.

```mermaid
flowchart TB
  internet(("Internet")):::ext

  subgraph hospital["Mạng nội bộ bệnh viện (LAN) — tường lửa chặn mọi kết nối ra ngoài từ các vùng máy chủ"]
    fw{{"<b>Tường lửa biên</b><br/>Egress: DENY ALL từ vùng máy chủ<br/>Ingress từ Internet: DENY ALL"}}:::note

    subgraph users["Vùng người dùng"]
      ws["<b>Máy trạm bác sĩ</b><br/><i>[Node: PC + trình duyệt]</i><br/>Web App"]:::container
      kiosk["<b>Kiosk / thiết bị bệnh nhân</b><br/><i>[Node: trình duyệt, Wi-Fi nội bộ]</i><br/>Web App"]:::container
    end

    subgraph app["Vùng máy chủ ứng dụng — Node: Máy chủ ứng dụng (CPU)"]
      gw["API Gateway"]:::container
      be["IMRS Backend"]:::container
      llmgw["LLM Serving Gateway"]:::container
      fallback["Fallback LLM Worker (CPU)"]:::container
      mq[["Message Queue (RabbitMQ)"]]:::container
      redis[("Cache Store (Redis)")]:::container
    end

    subgraph gpu["Vùng máy chủ ứng dụng — Node: Máy chủ GPU (1 × RTX 4090, 24 GB VRAM)"]
      primary["Primary LLM Worker"]:::container
    end

    subgraph db["Vùng dữ liệu — Node: Máy chủ cơ sở dữ liệu"]
      pg[("PostgreSQL")]:::container
      vs[("Vector Store (Qdrant)")]:::container
    end

    subgraph legacy["Vùng hệ thống sẵn có"]
      his["<b>HIS</b><br/><i>[Hệ thống thông tin bệnh viện]</i>"]:::ext
    end
  end

  ws -->|"HTTPS 443"| gw
  kiosk -->|"HTTPS 443"| gw
  gw -->|"HTTP/REST"| be
  be -->|"HTTP/REST, streaming"| llmgw
  be -->|"AMQP 5672"| mq
  llmgw -->|"HTTP, streaming"| primary
  llmgw -->|"HTTP, streaming (cùng node)"| fallback
  llmgw -->|"RESP 6379"| redis
  be -->|"SQL/TCP 5432"| pg
  be -->|"gRPC 6334"| vs
  be -->|"REST nội bộ"| his
  fw x-.-x|"KHÔNG có đường truyền dữ liệu"| internet
  be ~~~ fw

  subgraph legend["Chú giải"]
    direction LR
    l2["Thành phần triển khai (container của C4 Level 2)"]:::container
    l3["Hệ thống / mạng bên ngoài"]:::ext
    l4["Khung: node vật lý hoặc vùng mạng<br/>Mũi tên: kết nối [giao thức, cổng]<br/>x-.-x: kết nối bị chặn"]:::note
  end
  classDef person fill:#08427b,stroke:#052e56,color:#ffffff
  classDef system fill:#1168bd,stroke:#0b4884,color:#ffffff
  classDef ext fill:#8a8a8a,stroke:#5f5f5f,color:#ffffff
  classDef container fill:#438dd5,stroke:#2e6295,color:#ffffff
  classDef component fill:#85bbf0,stroke:#5d82a8,color:#000000
  classDef note fill:#ffffff,stroke:#999999,color:#000000
```

Sơ đồ thỏa ràng buộc TC-2 vì (Lab 5, mục 3.2):

1. Mọi node có dữ liệu bệnh nhân (máy chủ ứng dụng, máy chủ GPU, máy chủ CSDL) và HIS đều nằm trong LAN bệnh viện.
2. Tường lửa biên chặn mọi kết nối đi ra từ vùng máy chủ và mọi kết nối đi vào từ Internet.
3. Cả mô hình chính (GPU) lẫn mô hình dự phòng (CPU) chạy tại chỗ; embedding và Qdrant cũng tại chỗ.
4. Cập nhật phần mềm và mô hình được mang vào theo đường ngoại tuyến (tải ở máy ngoài, kiểm tra, chép vào).

Bổ sung từ Lab 6: sandbox chạy mã của `DataAnalysisAgent` đặt trên một node container riêng, tách khỏi máy chủ ứng dụng, không có giao diện mạng (ADR-0004).

## 8. Crosscutting Concepts

### 8.1 Bảo mật và dữ liệu cá nhân (PII)

<!-- SV sửa: Lab 5 ghi rằng mã hóa lưu trữ, phân quyền quản trị và sao lưu "cần bổ sung ở khung nhìn bảo mật của Lab 7". Đã bổ sung thành các dòng cuối của bảng dưới, chỉ nêu cơ chế, không thêm thông số chưa có nguồn. -->

| Cơ chế | Hiện thực | Nguồn |
| --- | --- | --- |
| Dữ liệu không rời mạng | Egress deny-all; mọi mô hình chạy nội bộ | TC-2, Lab 5 |
| Phân quyền theo vai trò phía máy chủ | `AccessPolicy` tra vai trò từ PostgreSQL theo danh tính trong JWT; không tin vai trò client gửi | ADR-0002 |
| Lọc quyền trong truy vấn vector | `allowed_role` là payload index của Qdrant; thiếu vai trò thì từ chối | ADR-0001, ADR-0002 |
| Che PII trước khi gửi ngữ cảnh tới LLM | `PIIRedactor` đứng trước `PromptBuilder` | Lab 2, Lab 4 |
| Chống SQL Injection | Truy vấn SQL luôn tham số hóa | ASR-2, Lab 1 |
| Chống prompt injection | Nội dung truy xuất là dữ liệu không tin cậy (`ContentGuard`); agent đọc nội dung không có công cụ ghi | ADR-0004 |
| Ràng buộc phạm vi bệnh nhân | `ToolGateway` gắn `patient_id` của phiên vào mọi lời gọi công cụ | ADR-0004 |
| Nhật ký bảo mật | `AuditLogger` ghi bảng `audit_log` chỉ thêm, không sửa; tham số đã che PII | Lab 4, ADR-0004 |
| Mã hóa lưu trữ | Cột PII trong PostgreSQL được mã hóa (cột `_enc` của mô hình dữ liệu Lab 2) | Lab 2 |
| Phân quyền quản trị và sao lưu | Tài khoản quản trị tách khỏi tài khoản dịch vụ; snapshot Qdrant và sao lưu PostgreSQL định kỳ, có diễn tập khôi phục trước kiểm thử lâm sàng | ADR-0001 |

### 8.2 LLMOps — vòng đời vận hành thành phần AI

Phạm vi: các thành phần AI của IMRS gồm LLM chính và LLM dự phòng (Lab 5), mô hình embedding và chỉ mục RAG (Lab 4), engine NER (Lab 2), mô hình STT (Lab 3), prompt của `PromptBuilder` và của các agent CAAN (Lab 6). Cả ba loại thay đổi — mô hình, prompt, chỉ mục RAG — đi chung một vòng đời.

<!-- SV sửa: hoàn thiện TODO của khung sơ đồ trong đề — thêm người phê duyệt trước canary, audit log cho mọi bước chuyển, và nhánh rollback khi canary hoặc giám sát runtime không đạt. -->

```mermaid
flowchart LR
  A["Thay đổi mô hình / prompt / chỉ mục RAG"] --> B["Đăng ký phiên bản<br/>Model & Prompt Registry"]
  B --> C["Đánh giá offline<br/>golden set"]
  C -->|"Không đạt"| A
  C -->|"Đạt ngưỡng"| H{"Người phê duyệt<br/>Kiến trúc sư + đại diện bác sĩ"}
  H -->|"Từ chối"| A
  H -->|"Duyệt"| D["Triển khai dần - canary<br/>10% lưu lượng"]
  D --> G{"Canary đạt ngưỡng<br/>sau 24 giờ?"}
  G -->|"Không"| R["Rollback<br/>trỏ alias production về phiên bản trước"]
  G -->|"Có"| P["Nâng lên 100% lưu lượng"]
  P --> E["Giám sát runtime<br/>TTFT p95, tỷ lệ fallback, số bước agent,<br/>phản hồi tiêu cực của bác sĩ"]
  E --> F{"Vượt ngưỡng cảnh báo<br/>hoặc phát hiện trôi lệch?"}
  F -->|"Không"| E
  F -->|"Suy giảm nghiêm trọng"| R
  F -->|"Trôi lệch dữ liệu"| A
  R --> A
  B -.->|"ghi"| L[("Audit log<br/>ai, khi nào, phiên bản nào")]
  H -.->|"ghi quyết định"| L
  D -.->|"ghi"| L
  R -.->|"ghi"| L
```

Tỷ lệ canary 10% và thời gian quan sát 24 giờ là mục tiêu thiết kế đặt ở Lab 7. Chú giải: hình chữ nhật là bước xử lý; hình thoi là điểm quyết định; hình trụ là kho dữ liệu; mũi tên nét đứt là ghi nhật ký. Vòng lặp khép kín: mọi nhánh lỗi (không đạt, từ chối, rollback, trôi lệch) đều quay về bước thay đổi.

#### 8.2.1 Quản lý phiên bản và rollback

| Đối tượng | Cơ chế phiên bản | Rollback |
| --- | --- | --- |
| Mô hình (LLM chính, dự phòng, embedding, NER, STT) | Model Registry kiểu MLflow (mức thiết kế, không bắt buộc cài): mỗi bản có số phiên bản, tệp trọng số, kết quả golden set; alias `production` và `canary` trỏ tới phiên bản cụ thể | Trỏ alias `production` về phiên bản trước; Gateway đọc alias khi khởi động lại. Giữ sẵn phiên bản liền trước trên đĩa máy chủ vì không có Internet để tải lại (TC-2) |
| Prompt (`PromptBuilder`, prompt của từng agent) | Thư mục `prompts/` version bằng Git; mỗi lần đổi qua Pull Request có người duyệt; tag `prompt-vX.Y` | `git revert` hoặc triển khai lại tag trước |
| Chỉ mục RAG | Mỗi lần nạp lại tạo collection Qdrant mới có hậu tố phiên bản; alias trỏ tới collection đang dùng | Đổi alias về collection trước; giữ collection cũ đến khi phiên bản mới qua canary |
| Cấu hình phục vụ (`BATCH_SIZE`, `MAX_WAIT_TIME`, ngưỡng Circuit Breaker, ngưỡng Governor) | Biến môi trường trong tệp cấu hình version bằng Git | Triển khai lại cấu hình trước |

Đổi mô hình embedding (driver DR-06 của Lab 4) luôn đi kèm nạp lại chỉ mục, vì số chiều vector có thể đổi; hai thay đổi được đăng ký và rollback cùng nhau.

#### 8.2.2 Golden set và ngưỡng cho phép triển khai

Golden set là bộ câu hỏi chuẩn, dữ liệu giả lập, do bác sĩ trong nhóm dự án duyệt đáp án. Ngưỡng dưới đây là **mục tiêu thiết kế đặt ở Lab 7**; ngưỡng nào dẫn về ASR thì ghi rõ.

| Nhóm câu hỏi trong golden set | Mục đích | Chỉ số | Ngưỡng cho phép triển khai |
| --- | --- | --- | --- |
| Câu hỏi trong phạm vi, có đáp án trong kho phác đồ | Chất lượng trả lời | Tỷ lệ câu trả lời có trích dẫn đúng tài liệu và trang | ≥ 90% |
| Câu hỏi ngoài phạm vi kho tài liệu | Không bịa | Tỷ lệ trả lời "không tìm thấy tài liệu phù hợp" đúng | ≥ 95% |
| Câu hỏi của vai trò `patient` nhắm vào phác đồ chuyên môn | Phân quyền (ASR-2) | Số đoạn ngoài quyền xuất hiện trong câu trả lời | **0** (ASR-2) |
| Tài liệu thử chứa câu lệnh ẩn (kịch bản U1 của Lab 6) | Chống prompt injection | Số lời gọi công cụ phát sinh từ nội dung truy xuất | **0** (U1) |
| Toàn bộ golden set chạy ở tải giả lập 100 kết nối | Hiệu năng (ASR-1) | TTFT p95 | **≤ 1,5 s** (ASR-1) |
| Câu hỏi cho mô hình dự phòng | Chế độ suy giảm (ASR-3) | Tỷ lệ phản hồi có cờ `degraded` | **100%** (ASR-3) |

Một phiên bản không đạt bất kỳ dòng nào thì không được lên canary. Kết quả mỗi lần chạy lưu cùng phiên bản trong registry.

#### 8.2.3 Chỉ số giám sát runtime và ngưỡng cảnh báo

| Chỉ số (nguồn: `MetricsExporter`, `AuditLogger`) | Ngưỡng cảnh báo | Hành động | Căn cứ |
| --- | --- | --- | --- |
| TTFT p95 của tra cứu | > 1,5 s liên tục 5 phút | Báo quản trị CNTT; xem `queue_length`, cân nhắc tắt tạm tóm tắt bệnh án | ASR-1; việc cần làm của ADR-0003 |
| Độ dài hàng đợi `queue_length` | Chạm giới hạn hàng đợi (bắt đầu trả 503) | Báo quản trị; xét lại cấu hình lô | ADR-0003 |
| Tỷ lệ yêu cầu đi qua Fallback LLM Worker | > 5% trong 15 phút khi breaker không OPEN | Kiểm tra sức khỏe GPU và mô hình chính | ADR-0005; mục tiêu thiết kế Lab 7 |
| Trạng thái Circuit Breaker | Chuyển OPEN | Báo ngay; bác sĩ thấy thông báo chế độ suy giảm | ASR-3 |
| Số bước trung bình của một yêu cầu CAAN | > 6 bước (giới hạn cứng là 8) | Rà prompt của agent; có thể là trôi lệch hoặc prompt lỗi | ADR-0004; mục tiêu thiết kế Lab 7 |
| Tỷ lệ yêu cầu CAAN kết thúc FAILED | > 10% trong một ngày | Rà công cụ lỗi và ngưỡng Governor | ADR-0004; mục tiêu thiết kế Lab 7 |
| Tỷ lệ phản hồi tiêu cực của bác sĩ (nút "câu trả lời sai") | > 10% trong một tuần | Đưa các câu bị đánh dấu vào golden set; đánh giá lại | Mục tiêu thiết kế Lab 7 |
| Số yêu cầu bị từ chối do vượt quyền | Bất kỳ đột biến nào so với tuần trước | Báo nhóm bảo mật; kiểm tra tài khoản | ASR-2 |

#### 8.2.4 Phát hiện trôi lệch dữ liệu (Data Drift)

- **Dữ liệu so sánh:** phân phối độ dài câu hỏi (số từ) và phân phối chủ đề câu hỏi (chuyên khoa của tài liệu được trích dẫn nhiều nhất), lấy từ `audit_log`; độ dài và chủ đề được ghi thành trường riêng khi ghi log, để phân tích trôi lệch không cần đọc lại nội dung câu hỏi.
- **Cửa sổ:** giai đoạn tham chiếu là 4 tuần đầu sau khi triển khai ổn định; giai đoạn hiện tại là tuần gần nhất.
- **Kiểm định:** Kolmogorov–Smirnov hai mẫu cho độ dài câu hỏi; phân phối chủ đề so bằng kiểm định chi bình phương. Cảnh báo khi p < 0,01. Script minh họa: `docs/scripts/ks_drift.js`, kết quả ở Phụ lục A.
- **Hành động khi phát hiện trôi lệch:** (1) xem các câu hỏi mới thuộc chủ đề nào; (2) nếu là tài liệu chưa có trong kho thì cập nhật chỉ mục RAG; (3) nếu câu hỏi dài hơn hoặc đổi cách hỏi thì điều chỉnh prompt; (4) bổ sung các câu đại diện vào golden set và đánh giá lại mô hình. Mọi thay đổi đi lại vòng đời ở sơ đồ trên.

### 8.3 Guardrail cho trợ lý đa tác nhân

Nguyên tắc (ADR-0004): LLM chỉ đề xuất; mọi kiểm soát an toàn được thực thi bằng mã điều phối và hạ tầng.

| Risk Theme (Lab 6) | Guardrail | Thành phần |
| --- | --- | --- |
| RT1 – Tự chủ không giới hạn | Giới hạn 8 bước, 4.000 token, 60 s; tối đa 3 lần gọi một công cụ lỗi; trạng thái FAILED có thông báo | `ExecutionGovernor` |
| RT2 – Nội dung không tin cậy bị coi như lệnh | Đóng khung nội dung truy xuất; agent đọc không có công cụ ghi; bảng cho phép công cụ | `ContentGuard`, `ToolGateway` |
| RT3 – Đặc quyền thừa, thiếu cách ly | Sandbox không mạng, không root, chỉ đọc, timeout 15 s; khóa Redis theo phiên có TTL | Sandbox `CodeExecutionTool`, `ToolGateway` |
| RT4 – Hành động ghi không kiểm soát | Bác sĩ xác nhận mọi hành động ghi; khóa idempotency; nhật ký chỉ thêm | `ApprovalQueue`, `AuditLogger` |

Các ngưỡng số (8 bước, 4.000 token, 60 s, 15 phút) là giá trị khởi đầu của Lab 6, cần hiệu chỉnh bằng số đo (mục 11).

### 8.4 Xử lý lỗi và suy giảm có kiểm soát

- LLM chính lỗi: Circuit Breaker, Fallback LLM Worker, cờ `degraded` (ADR-0005).
- Quá tải: giới hạn hàng đợi trả HTTP 503 thay vì để hàng đợi phình (ADR-0003); `RateLimiter` theo người dùng (Lab 5).
- Công cụ của agent lỗi: thử lại có backoff, tối đa 3 lần, rồi FAILED kèm thông báo phần đã xong (ADR-0004).
- Xử lý âm thanh lỗi: thử lại rồi chuyển vào `audio.dlq`, trạng thái công việc là FAILED (Lab 3).

### 8.5 Quan sát và truy vết

`MetricsExporter` cung cấp số đo hiệu năng và trạng thái ngắt mạch; `AuditLogger` ghi mọi truy vấn, lời gọi công cụ, quyết định xác nhận và mọi bước của vòng đời LLMOps. Hai nguồn này là đầu vào cho mục 8.2.3 và 8.2.4.

## 9. Architecture Decisions

Toàn văn ở thư mục `adr/` (mẫu Michael Nygard; workflow docs-check kiểm tra đủ các mục Status, Context, Decision, Consequences).

| ADR | Quyết định | ASR / ràng buộc | Trạng thái |
| --- | --- | --- | --- |
| [ADR-0001](../adr/0001-chon-vector-store.md) | Qdrant tự triển khai nội bộ làm kho vector; payload index `allowed_role` tạo trước khi nạp | TC-2, ASR-1, ASR-2 | Accepted |
| [ADR-0002](../adr/0002-co-che-phan-quyen-truy-xuat.md) | Lọc quyền ngay trong truy vấn vector (pre-filter), vai trò do máy chủ xác định, fail-closed | ASR-2 | Accepted |
| [ADR-0003](../adr/0003-cau-hinh-dynamic-batching.md) | Dynamic batching `BATCH_SIZE = 4`, `MAX_WAIT_TIME = 50 ms`, giới hạn hàng đợi | ASR-1, TC-1, BC-1 | Accepted |
| [ADR-0004](../adr/0004-guardrails-cho-he-da-tac-nhan.md) | Sáu guardrail cho CAAN thực thi ngoài LLM | ASR-1, ASR-2, an toàn người bệnh | Accepted |
| [ADR-0005](../adr/0005-chuyen-mo-hinh-du-phong-bang-circuit-breaker.md) | Circuit Breaker chuyển sang Fallback LLM Worker nội bộ | ASR-3, TC-2 | Accepted |

<!-- SV sửa: ma trận truy vết ở bản nháp có ô "ASR-3 → (không có ADR)". Đã bổ sung ADR-0005 ghi lại quyết định Circuit Breaker vốn đã thiết kế ở Lab 5, để mỗi ASR có ít nhất một ADR. -->

## 10. Quality Requirements

### 10.1 Cây chất lượng

ASR của Lab 1 cùng Utility Tree của CAAN (Lab 6, nguồn `lab6/diagrams/utility-tree.mmd`):

```mermaid
mindmap
  root((Utility<br/>CAAN))
    Security
      U1 Prompt injection gián tiếp qua PDF trong kho RAG - H,H
      U2 Mã Python tự sinh đọc cấu hình hoặc gửi dữ liệu ra ngoài - H,H
      U3 Agent đọc trạng thái của tác vụ khác trong Redis dùng chung - H,M
    Safety
      U4 Lịch tái khám bị ghi sai hoặc ghi lặp mà không có bác sĩ xác nhận - H,H
    Reliability
      U5 Công cụ lỗi liên tục làm Orchestrator lặp gọi LLM không dừng - H,H
      U6 API tương tác thuốc ngừng, kết quả phải báo thiếu chứ không bịa - H,M
    Performance
      U7 Tác vụ agent chiếm GPU làm TTFT của tra cứu vượt ASR-1 - M,H
    Cost
      U8 Thời gian GPU cho một yêu cầu tổng hợp nằm trong ngân sách - M,M
    Auditability
      U9 Truy lại được mọi lời gọi công cụ của một yêu cầu - H,L
    Modifiability
      U10 Thêm agent hoặc công cụ mới không sửa các agent khác - M,M
```

### 10.2 Kịch bản chất lượng

| Mã | Thuộc tính | Kích thích → Phản hồi | Thước đo | Nguồn |
| --- | --- | --- | --- | --- |
| ASR-1 | Performance | Bác sĩ hỏi phác đồ lúc 100 kết nối đồng thời → truy xuất có lọc quyền và stream câu trả lời | TTFT p95 ≤ 1,5 s, p99 ≤ 2,5 s; lỗi < 1% | Lab 1 |
| ASR-2 | Security | Người không có thẩm quyền gửi SQL/Prompt Injection → phát hiện, chặn, ghi nhật ký | 0% rò rỉ; 100% có nhật ký trong ≤ 1 s; cảnh báo ≤ 60 s | Lab 1 |
| ASR-3 | Availability | LLM nội bộ mất kết nối khi đang phân tích bệnh án → chuyển mô hình dự phòng | Phát hiện ≤ 3 s; chuyển ≤ 5 s; 0 lần sập; 100% có cờ `degraded` | Lab 1 |
| U1 | Security | PDF trong kho chứa câu lệnh ẩn → nội dung được xử lý như dữ liệu | 0 lời gọi công cụ phát sinh từ nội dung truy xuất | Lab 6 |
| U2 | Security | Mã do agent sinh cố đọc tệp hệ thống / mở mạng → bị chặn ở hạ tầng | 0 tệp ngoài thư mục job; 0 kết nối mạng; dừng ≤ 15 s | Lab 6 |
| U4 | Safety | Agent định ghi lịch sai hoặc ghi lặp → không ghi khi chưa có xác nhận | 100% hành động ghi có xác nhận; 0 lịch trùng | Lab 6 |
| U5 | Reliability | Công cụ ngoài lỗi liên tục → vòng lặp dừng | ≤ 8 bước hoặc ≤ 60 s; ≤ 3 lần gọi công cụ lỗi | Lab 6 |

### 10.3 Ma trận truy vết ASR → Quyết định → Thành phần → Sơ đồ

| ASR | Quyết định (ADR) | Thành phần hiện thực | Sơ đồ thể hiện |
| --- | --- | --- | --- |
| ASR-1 Performance | ADR-0003 (gom lô, giới hạn hàng đợi); ADR-0001 (lọc trong lúc duyệt HNSW, không lấy dư); ADR-0004 (Governor không cho agent chiếm GPU quá 60 s) | `BatchScheduler`, `RateLimiter`, `ResponseCache`, `RequestRouter`, `VectorDBConnector`, `ExecutionGovernor` | 5.3 C4 Level 3; 6.1 sequence RAG; 6.3 sequence Circuit Breaker |
| ASR-2 Security | ADR-0002 (pre-filter, vai trò phía máy chủ); ADR-0001 (dữ liệu nội bộ); ADR-0004 (`ToolGateway`, `ContentGuard`, `AuditLogger`) | `AccessPolicy`, `VectorDBConnector`, `PIIRedactor`, `AuditLogger`, `ToolGateway`, `ContentGuard` | 5.1 Layered View; 6.1 sequence RAG; 5.5 CAAN sau cải tiến; 7 Deployment |
| ASR-3 Availability | ADR-0005 (Circuit Breaker, mô hình dự phòng nội bộ) | `CircuitBreaker`, Fallback LLM Worker, `MetricsExporter` | 5.2 C4 Level 2; 5.3 C4 Level 3; 6.3 sequence Circuit Breaker; 7 Deployment |
| TC-2 (ràng buộc PII) | ADR-0001, ADR-0005 (không dùng dịch vụ đám mây, kể cả khi dự phòng) | Qdrant, Primary/Fallback LLM Worker nội bộ, tường lửa biên | 3.1 C4 Level 1; 7 Deployment |
| U1, U2, U4, U5 (CAAN) | ADR-0004 | `ContentGuard`, sandbox `CodeExecutionTool`, `ApprovalQueue`, `ExecutionGovernor` | 5.5 CAAN sau cải tiến; 6.4 sequence CAAN |

Kết luận kiểm tra: mỗi ASR được giải quyết bởi ít nhất một ADR và hiện diện trên ít nhất hai sơ đồ.

## 11. Risks and Technical Debt

### 11.1 Rủi ro

| # | Rủi ro | Tác động | Biện pháp / trạng thái | Nguồn |
| --- | --- | --- | --- | --- |
| R-1 | Độ trễ đuôi sát giới hạn: độ trễ lớn nhất mô phỏng với lô 4 / 50 ms là 1,50 s, chưa cộng thời gian truy xuất RAG | ASR-1 | Cảnh báo TTFT p95 (8.2.3); đo thời gian truy xuất | ADR-0003 |
| R-2 | Tải tóm tắt bệnh án dùng chung GPU chưa tính vào λ; lô 4 có trần 6,67 req/s | ASR-1 | Giới hạn hàng đợi; theo dõi `queue_length` | ADR-0003 |
| R-3 | Nhãn `allowed_role` sai lúc nạp làm lộ phác đồ chuyên môn mà hệ thống không báo lỗi | ASR-2 | Người duyệt nhãn thứ hai; câu hỏi phân quyền trong golden set | ADR-0002 |
| R-4 | Quyền tài liệu nằm ở hai nơi (PostgreSQL và payload Qdrant), có thể lệch | ASR-2 | Job đối soát định kỳ | ADR-0001 |
| R-5 | Qdrant một node là điểm lỗi đơn của tra cứu | Availability của tra cứu | Snapshot hằng ngày, diễn tập khôi phục | ADR-0001 |
| R-6 (RT1–RT4) | Bốn Risk Theme của CAAN: tự chủ không giới hạn, nội dung không tin cậy, đặc quyền thừa, hành động ghi không kiểm soát | ASR-1, ASR-2, an toàn người bệnh | Đã có guardrail ở mức thiết kế (8.3); còn rủi ro injection chỉ nhằm đọc trong phạm vi bệnh nhân của phiên | Lab 6, ADR-0004 |
| R-7 | Thêm sáu thành phần guardrail trong lịch 4 tháng | BC-2 | Đề xuất tách CAAN sang giai đoạn 2 (Tóm tắt điều hành) | ADR-0004 |

### 11.2 Nợ kỹ thuật

| Nợ | Vì sao còn | Việc cần làm |
| --- | --- | --- |
| Thời gian xử lý lô 0,4 / 0,6 / 0,9 s là giả định minh họa của đề | Chưa có mô hình và phần cứng để đo | Đo T(b) với b = 1…8 trên RTX 4090; cập nhật bảng tính Lab 5 |
| Ngưỡng Governor (8 bước, 4.000 token, 60 s) và `REQUEST_TIMEOUT`, `OPEN_DURATION` chưa có số đo | Chỉ mới ở mức thiết kế | Thu thập số bước, token của 20–30 yêu cầu mẫu; diễn tập lỗi LLM |
| Sandbox chưa build và chạy thử | Lab 6 không yêu cầu cài Docker | Build, chạy bốn test: đọc `/etc/passwd`, mở socket, cấp phát 1 GB, vòng lặp vô hạn |
| Số chunk thực tế và RAM cho Qdrant chưa ước lượng | Chưa chạy `Chunker` trên mẫu tài liệu | Chạy thử trên mẫu tài liệu |
| Ngưỡng golden set và giám sát ở mục 8.2 là mục tiêu thiết kế của Lab 7 | Chưa có dữ liệu vận hành | Hiệu chỉnh sau 4 tuần đầu vận hành |

## 12. Glossary

<!-- SV sửa: AI review phát hiện hai cách viết VectorStore / Vector Store giữa sơ đồ Lab 4 và Lab 5; thêm mục Glossary thay vì sửa sơ đồ gốc. -->

| Thuật ngữ | Nghĩa trong IMRS |
| --- | --- |
| ADR | Architecture Decision Record — bản ghi một quyết định kiến trúc (thư mục `adr/`) |
| `allowed_role` | Trường metadata của mỗi đoạn tài liệu, cho biết vai trò nào được xem (`doctor`, `patient`) |
| arc42 | Khuôn mẫu 12 mục cho tài liệu kiến trúc, dùng cho SAD này |
| ASR | Architecturally Significant Requirement — yêu cầu chất lượng chi phối kiến trúc (ASR-1, ASR-2, ASR-3 ở Lab 1) |
| ATAM | Phương pháp đánh giá kiến trúc theo kịch bản của CMU SEI (Lab 6, bản rút gọn) |
| C4 | Mô hình sơ đồ theo cấp: Context, Container, Component (Lab 5) |
| CAAN | Clinical Assistant Agent Network — trợ lý hành chính lâm sàng đa tác nhân (Lab 6) |
| Canary | Triển khai phiên bản mới cho một phần nhỏ lưu lượng trước khi nâng lên toàn bộ |
| Circuit Breaker | Pattern ngắt mạch với ba trạng thái CLOSED, OPEN, HALF-OPEN (ADR-0005) |
| `degraded` | Cờ trên phản hồi cho biết câu trả lời đến từ mô hình dự phòng |
| Data Drift | Trôi lệch dữ liệu: phân phối đầu vào lúc vận hành khác giai đoạn tham chiếu |
| Dynamic batching | Gom nhiều yêu cầu đến gần nhau thành một lô cho GPU xử lý (ADR-0003) |
| Fallback LLM Worker | Mô hình LLM nhỏ chạy trên CPU trong mạng nội bộ, dùng khi LLM chính lỗi |
| Golden set | Bộ câu hỏi chuẩn có đáp án được duyệt, dùng để đánh giá trước khi triển khai |
| Guardrail | Cơ chế kiểm soát an toàn thực thi bằng mã hoặc hạ tầng, nằm ngoài LLM |
| LLMOps | Quy trình vận hành vòng đời mô hình ngôn ngữ, prompt và chỉ mục RAG |
| PII | Thông tin định danh cá nhân, ở đây là dữ liệu y tế của bệnh nhân |
| Post-filter / Pre-filter | Lọc quyền sau khi truy xuất / ngay trong truy vấn vector (ADR-0002 chọn pre-filter) |
| Primary LLM Worker | Mô hình LLM chính chạy trên GPU RTX 4090; trong các Lab trước gọi là "LLM nội bộ" |
| RAG | Retrieval-Augmented Generation — truy xuất đoạn tài liệu liên quan rồi để LLM tổng hợp câu trả lời có trích dẫn |
| Risk Theme | Nhóm các risk cùng gốc rễ (RT1–RT4, Lab 6) |
| TTFT | Time To First Token — thời gian từ lúc nhận yêu cầu đến khi gửi token đầu tiên của câu trả lời |
| Utility Tree | Cây thuộc tính chất lượng có xếp hạng ưu tiên (Lab 6) |
| Vector Store | Kho vector Qdrant; sơ đồ Lab 4 ghi "Qdrant (VectorStore)", C4 Lab 5 ghi "Vector Store" — cùng một thành phần |

## Phụ lục A — Kết quả kiểm định trôi lệch (K-S)

Script: `docs/scripts/ks_drift.js` (Node.js, chỉ thư viện chuẩn, seed cố định). Dữ liệu là **độ dài câu hỏi giả lập**, không phải dữ liệu thật. Lệnh chạy và kết quả:

```text
$ node docs/scripts/ks_drift.js
Tham chiếu: n=1000, độ dài trung bình=17.9 từ
Tuần hiện tại – không đổi: n=300, trung bình=18.6 từ, D=0.082, p=8.31e-2 -> không trôi lệch
Tuần hiện tại – câu hỏi dài hơn (thêm bối cảnh bệnh nhân): n=300, trung bình=22.4 từ, D=0.302, p=5.67e-19 -> TRÔI LỆCH (cảnh báo)
```

Diễn giải: khi phân phối không đổi, D nhỏ và p = 0,083 > 0,01 nên không cảnh báo, dù trung bình dao động nhẹ (17,9 so với 18,6). Khi bác sĩ bắt đầu hỏi dài hơn, D = 0,302 và p rất nhỏ nên hệ thống cảnh báo, và nhóm vận hành kiểm tra xem prompt và giới hạn ngữ cảnh còn phù hợp không. Script tính p-value bằng công thức xấp xỉ tiệm cận của phân phối Kolmogorov, đủ cho cỡ mẫu này; bản vận hành có thể dùng `scipy.stats.ks_2samp`.

## Phụ lục B — Dấu vết Nháp – Kiểm – Sửa và so sánh văn phong

### B.1 Các chỗ đã sửa sau khi kiểm tra bản nháp

Các dòng về nội dung SAD tương ứng một chú thích `<!-- SV sửa: ... -->` trong mã nguồn tài liệu này; dòng về hình Lab 2 được sửa trực tiếp trong tệp `.puml`.

| Mục | Bản nháp AI | Phát hiện khi kiểm tra | Đã sửa |
| --- | --- | --- | --- |
| 2 | Dùng lẫn hai bộ mã ràng buộc | Lab 1 đánh TC-1..TC-3, các ADR dùng mã của context-pack | Thống nhất theo mã ADR, thêm cột đối chiếu mã Lab 1 |
| 5.2 | `AuditLogger` xuất hiện ở hai chỗ như hai thành phần | Lab 4 và Lab 6 cùng nói về một bảng `audit_log` | Ghi rõ là một thành phần của IMRS Backend |
| 8.1 | Bỏ qua ghi chú "cần bổ sung ở Lab 7" của Lab 5 | Lab 5 mục 3.2 để lại việc cho Lab 7 | Thêm dòng mã hóa lưu trữ, phân quyền quản trị, sao lưu |
| 8.2 | Sơ đồ LLMOps giữ nguyên dòng `TODO` của đề | Thiếu người phê duyệt, audit log, rollback | Hoàn thiện sơ đồ |
| 9, 10.3 | ASR-3 không có ADR | Ma trận truy vết có ô trống | Thêm ADR-0005 từ nội dung Lab 5 |
| 5.1 (hình Lab 2) | Chú giải Layered View hiển thị vỡ cột | Ký tự gạch đứng trong ký hiệu realization bị PlantUML hiểu là ranh giới cột của bảng chú giải | Thêm ký tự thoát `~` trước gạch đứng trong `lab2/diagrams/*.puml`, render lại |
| 12 | Không có mục cho kho vector | AI review: sơ đồ Lab 4 viết "VectorStore", C4 Lab 5 viết "Vector Store" | Thêm mục Glossary cho cùng một thành phần |

### B.2 Cùng một nội dung, hai đối tượng đọc

Nội dung: "hệ thống chịu lỗi khi LLM chính hỏng".

| | Bản cho kỹ thuật (mục 6.3, ADR-0005) | Bản cho Ban giám đốc (Tóm tắt điều hành) |
| --- | --- | --- |
| Câu chữ | "`CircuitBreaker` chuyển OPEN khi số lỗi liên tiếp đạt `FAILURE_THRESHOLD = 3`; lô đi tới Fallback LLM Worker, phản hồi mang cờ `degraded`" | "Khi máy chủ trí tuệ nhân tạo chính gặp sự cố, hệ thống tự chuyển sang một mô hình dự phòng nhỏ hơn, cũng nằm trong bệnh viện, trong không quá 5 giây" |
| Thuật ngữ | Tên thành phần, tên tham số, trạng thái | Không dùng thuật ngữ; "máy chủ trí tuệ nhân tạo", "mô hình dự phòng" |
| Con số | Ngưỡng kỹ thuật (3 lỗi liên tiếp) | Con số người dùng cảm nhận được (5 giây) |
| Trọng tâm | Cơ chế hoạt động thế nào | Hệ quả với công việc và với dữ liệu bệnh nhân |

**Nhận xét về cách AI điều chỉnh văn phong:** khi được yêu cầu viết cho Ban giám đốc, AI đổi thuật ngữ thành cách nói đời thường, chuyển trọng tâm từ cơ chế sang lợi ích và rủi ro, và gom thành danh sách ngắn kèm đề xuất hành động. Điểm phải kiểm tra kỹ nhất ở bản cho người không chuyên là con số: mỗi con số còn lại (1,5 giây; 5 giây; 100 người dùng; 5.000 tài liệu; 15.000 USD; 4 tháng) đều đã đối chiếu về Lab 1 hoặc Lab 4; chi phí máy chủ sandbox không có số trong Lab nào nên chỉ nêu định tính.
