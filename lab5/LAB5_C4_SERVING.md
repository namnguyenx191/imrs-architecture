# LAB 5 — Mô hình C4 và chiến thuật phục vụ mô hình LLM (Model Serving)

- **Môn học:** CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)
- **Hệ thống:** Intelligent Medical Record System (IMRS) — LLM Serving Gateway
- **Công cụ AI:** Claude · **Sơ đồ:** Mermaid (đã render) và C4-PlantUML (mã nguồn) · **Bảng tính:** Excel · **Ngày:** 2026-11-14
- **Tệp liên quan:** [`capacity-estimation.xlsx`](capacity-estimation.xlsx) · [`adr/0003-cau-hinh-dynamic-batching.md`](../adr/0003-cau-hinh-dynamic-batching.md) · [`AI_LOG.md`](AI_LOG.md) · [`batching_sim.py`](batching_sim.py)

> **Số liệu từ Lab 1.** Giới hạn TTFT 1,5 s (ASR-1) và thời gian chuyển đổi 5 s (ASR-3) lấy từ `lab1/LAB1_REPORT.md`; giới hạn TTFT nằm ở ô `B8`, sheet "Giả định" của bảng tính.

---

## 1. Nhiệm vụ 1 — Ánh xạ chiến thuật kiến trúc (Tactics Mapping)

Hai ASR đầu vào: **ASR-1 Performance** (100 kết nối đồng thời, TTFT trong giới hạn) và **ASR-3 Availability** (LLM chính mất kết nối → tự chuyển mô hình dự phòng, ứng dụng không sập).

| # | Chiến thuật | Nhóm | ASR phục vụ | Thành phần hiện thực | Tác động phụ (Trade-off) |
| --- | --- | --- | --- | --- | --- |
| 1 | **Schedule Resources** (dynamic batching) | Performance – Manage Resources | ASR-1: thông lượng giờ cao điểm | `BatchScheduler` | Mỗi yêu cầu chờ thêm tối đa MAX_WAIT để gom lô; lô càng lớn thì mỗi yêu cầu trong lô càng chờ lâu |
| 2 | **Bound Queue Sizes** | Performance – Manage Resources | ASR-1: giữ TTFT không tăng vô hạn khi quá tải | `BatchScheduler` (độ dài hàng đợi tối đa; đầy thì trả 503) | Yêu cầu bị từ chối lúc đột biến tải; bác sĩ phải gửi lại |
| 3 | **Maintain Multiple Copies of Data** (cache câu trả lời) | Performance – Manage Resources | ASR-1: câu hỏi trùng không tốn GPU | `ResponseCache` + Cache Store (Redis) | Câu trả lời cũ khi phác đồ được cập nhật → phải xóa cache theo tài liệu; khóa cache thiếu vai trò sẽ làm lộ nội dung chéo vai trò |
| 4 | **Manage Work Requests** (giới hạn tần suất) | Performance – Control Resource Demand | ASR-1: một người dùng không chiếm hết GPU | `RateLimiter` (token bucket) | Bác sĩ thao tác nhanh có thể bị chặn nhầm; phải chọn hạn mức theo số đo thực tế |
| 5 | **Introduce Concurrency** | Performance – Manage Resources | ASR-1: 100 kết nối đồng thời | `RequestRouter` (asyncio, giữ nhiều kết nối streaming trên một tiến trình) | Mã bất đồng bộ khó gỡ lỗi; một lời gọi chặn (blocking) làm đứng cả vòng lặp sự kiện |
| 6 | **Bound Execution Times** | Performance – Control Resource Demand | ASR-1, ASR-3: một lô treo không chặn các lô sau | `CircuitBreaker` (REQUEST_TIMEOUT), giới hạn số token sinh ra | Câu trả lời dài bị cắt; timeout quá ngắn tạo lỗi giả |
| 7 | **Exception Detection** (phát hiện timeout / lỗi kết nối) | Availability – Detect Faults | ASR-3: nhận biết LLM chính lỗi | `CircuitBreaker` (bộ đếm lỗi liên tiếp) | Ngưỡng thấp → chuyển dự phòng oan; ngưỡng cao → phát hiện chậm |
| 8 | **Redundant Spare** (bản dự phòng) | Availability – Recover from Faults (Preparation & Repair) | ASR-3: có nơi nhận tải khi LLM chính hỏng | Fallback LLM Worker (CPU) | Chiếm RAM/CPU của máy chủ ứng dụng ngay cả khi không dùng; thêm một mô hình phải kiểm thử |
| 9 | **Degradation** (mô hình dự phòng nhỏ hơn) | Availability – Recover from Faults (Preparation & Repair) | ASR-3: ứng dụng không sập | `CircuitBreaker` + Fallback LLM Worker + cờ `degraded` | Chất lượng câu trả lời giảm; phải báo cho bác sĩ biết để thận trọng |
| 10 | **Retry** (thử lại có kiểm soát ở Half-Open) | Availability – Recover from Faults (Preparation & Repair) | ASR-3: tự quay về mô hình chính | `CircuitBreaker` (lô thử sau OPEN_DURATION) | Lô thử thất bại thì chậm thêm một REQUEST_TIMEOUT trước khi sang dự phòng |
| 11 | **Monitor** | Availability – Detect Faults | ASR-1, ASR-3: thấy được hàng đợi, trạng thái ngắt mạch | `MetricsExporter` | Thêm việc thu thập và lưu số đo |

### Kiểm tra tên và nhóm chiến thuật do AI dùng

- Tên nhóm Performance (*Control Resource Demand*, *Manage Resources*) và các tactic *Manage Work Requests*, *Schedule Resources*, *Bound Queue Sizes* khớp với phần Performance Tactics của Bass, Clements & Kazman (đối chiếu qua trích đoạn sách trên InformIT, xem Nguồn). Tên theo ấn bản 4; ấn bản 3 gọi tactic số 4 là *Manage Sampling Rate / Limit Event Response*. Báo cáo dùng tên theo ấn bản 4.
- **Circuit Breaker không phải là một tactic** trong danh mục — tài liệu xếp nó vào nhóm *pattern* (mẫu đóng gói nhiều tactic: Exception Detection + Degradation + Retry). Vì vậy bảng trên không có dòng "Circuit Breaker"; nó xuất hiện ở cột "Thành phần hiện thực".
- **Dynamic batching, cache, rate limiting, streaming** là tên cơ chế, không phải tên tactic. Bảng ghi tên tactic theo giáo trình và để tên cơ chế trong ngoặc. **Streaming (SSE)** không tương ứng với tactic nào: nó không làm hệ thống xử lý nhanh hơn mà đổi cách đo phản hồi (từ "xong cả câu" sang "token đầu tiên"), nên không đưa vào bảng.

---

## 2. Nhiệm vụ 2 — Bộ sơ đồ C4 (Diagram-as-code)

Mỗi cấp có hai dạng mã nguồn mô tả **cùng một tập phần tử và quan hệ**:

- **Mermaid** (`*.mmd`) — đã render thành ảnh trong `images/`, GitHub hiển thị trực tiếp.
- **C4-PlantUML** (`*.puml`) — theo đúng khung của đề; render kiểm tra cú pháp bằng máy chủ PlantUML trực tuyến (kroki.io), ảnh trong `docs/images/`.

### 2.1 Level 1 — System Context

Mã nguồn: [`diagrams/c4-l1-context.mmd`](diagrams/c4-l1-context.mmd) · [`diagrams/c4-l1-context.puml`](diagrams/c4-l1-context.puml)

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

![C4 Level 1](images/c4-l1-context.png)

#### Mã C4-PlantUML — Level 1

```plantuml
@startuml
!include <C4/C4_Context>
title IMRS - System Context (C4 Level 1)

Person(doctor, "Bác sĩ", "Tải bệnh án, tra cứu phác đồ, xem tóm tắt bệnh án")
Person(patient, "Bệnh nhân", "Đọc tài liệu hướng dẫn dành cho bệnh nhân")
System(imrs, "IMRS", "Intelligent Medical Record System: trích xuất bệnh án, trợ lý tra cứu phác đồ (RAG), tóm tắt bệnh án bằng LLM nội bộ")
System_Ext(his, "HIS", "Hệ thống thông tin bệnh viện: hồ sơ hành chính, lịch khám")

Rel(doctor, imrs, "Tải bệnh án, đặt câu hỏi, nhận câu trả lời", "HTTPS, mạng nội bộ")
Rel(patient, imrs, "Tra cứu tài liệu hướng dẫn", "HTTPS, mạng nội bộ")
Rel(imrs, his, "Đọc thông tin hành chính bệnh nhân", "REST nội bộ")

SHOW_LEGEND()
@enduml
```

### 2.2 Level 2 — Container

Mã nguồn: [`diagrams/c4-l2-container.mmd`](diagrams/c4-l2-container.mmd) · [`diagrams/c4-l2-container.puml`](diagrams/c4-l2-container.puml)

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

![C4 Level 2](images/c4-l2-container.png)

#### Mã C4-PlantUML — Level 2

```plantuml
@startuml
!include <C4/C4_Container>
title IMRS - Container View (C4 Level 2)

Person(doctor, "Bác sĩ", "Tải bệnh án, tra cứu phác đồ")
Person(patient, "Bệnh nhân", "Đọc tài liệu hướng dẫn")
System_Ext(his, "HIS", "Hồ sơ hành chính, lịch khám")

System_Boundary(imrs, "IMRS (toàn bộ nằm trong mạng nội bộ bệnh viện)") {
  Container(web, "Web App", "SPA trên trình duyệt", "Giao diện chat, tải bệnh án, hiển thị trạng thái degraded")
  Container(gw, "API Gateway", "Reverse proxy", "Điểm vào duy nhất, kết thúc TLS, kiểm tra đầu vào")
  Container(be, "IMRS Backend", "Python/FastAPI", "Điều phối nghiệp vụ và truy vấn RAG")
  Container(llmgw, "LLM Serving Gateway", "Python/asyncio", "Giới hạn tần suất, cache, gom lô, ngắt mạch, chuyển mô hình dự phòng")
  Container(primary, "Primary LLM Worker", "Máy chủ suy luận, GPU RTX 4090", "Mô hình chính")
  Container(fallback, "Fallback LLM Worker", "Máy chủ suy luận, CPU", "Mô hình nhỏ dự phòng")
  ContainerQueue(mq, "Message Queue", "RabbitMQ", "Tác vụ nền: tóm tắt bệnh án, STT")
  ContainerDb(vs, "Vector Store", "Qdrant", "Vector đoạn phác đồ + metadata allowed_role")
  ContainerDb(pg, "PostgreSQL", "PostgreSQL", "Bệnh án, người dùng, vai trò, audit log")
  ContainerDb(redis, "Cache Store", "Redis", "Câu trả lời đã sinh (khóa gồm cả vai trò)")
}

Rel(doctor, web, "Dùng giao diện", "HTTPS")
Rel(patient, web, "Dùng giao diện", "HTTPS")
Rel(web, gw, "Gọi API, nhận luồng token", "HTTPS/REST, SSE")
Rel(gw, be, "Chuyển tiếp yêu cầu hợp lệ", "HTTP/REST")
Rel(be, pg, "Đọc/ghi dữ liệu nghiệp vụ, audit", "SQL/TCP")
Rel(be, vs, "Tìm top-k có lọc allowed_role", "gRPC")
Rel(be, mq, "Gửi và nhận tác vụ nền", "AMQP")
Rel(be, llmgw, "Gửi yêu cầu suy luận", "HTTP/REST, streaming")
Rel(be, his, "Đọc thông tin hành chính", "REST nội bộ")
Rel(llmgw, primary, "Suy luận theo lô", "HTTP, streaming")
Rel(llmgw, fallback, "Suy luận khi mô hình chính lỗi", "HTTP, streaming")
Rel(llmgw, redis, "Tra/lưu câu trả lời", "RESP/TCP")

SHOW_LEGEND()
@enduml
```

**Ghi chú.** Đề liệt kê 7 container (Web App, API Gateway, IMRS Backend, LLM Serving Gateway, Vector Store, PostgreSQL, Message Queue). Sơ đồ có thêm 3 container, mỗi cái có lý do:

- *Primary LLM Worker* và *Fallback LLM Worker*: khung Level 3 của đề khai báo chúng là `Container`, nên phải có mặt ở Level 2 để hai cấp nhất quán.
- *Cache Store (Redis)*: khung Level 3 của đề ghi công nghệ của `ResponseCache` là Redis, tức phải có một nơi lưu trữ tương ứng ở cấp container.

### 2.3 Level 3 — Component của LLM Serving Gateway

Mã nguồn: [`diagrams/c4-l3-component.mmd`](diagrams/c4-l3-component.mmd) · [`diagrams/c4-l3-component.puml`](diagrams/c4-l3-component.puml) (khung của đề đã hoàn thiện: đủ quan hệ, thêm `MetricsExporter` và `SHOW_LEGEND()`)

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

![C4 Level 3](images/c4-l3-component.png)

#### Mã C4-PlantUML (hoàn thiện khung của đề)

```plantuml
@startuml
!include <C4/C4_Component>
title LLM Serving Gateway - Component View (C4 Level 3)

Container(backend, "IMRS Backend", "Python/FastAPI", "Điều phối nghiệp vụ và truy vấn RAG")
Container_Boundary(gw, "LLM Serving Gateway") {
  Component(router, "RequestRouter", "Python", "Định tuyến yêu cầu theo loại tác vụ")
  Component(limiter, "RateLimiter", "Token bucket trong bộ nhớ", "Giới hạn tần suất theo người dùng")
  Component(cache, "ResponseCache", "Redis client", "Trả lời lại câu hỏi trùng lặp (khóa gồm cả vai trò)")
  Component(batcher, "BatchScheduler", "asyncio queue", "Gom lô động theo BATCH_SIZE / MAX_WAIT")
  Component(breaker, "CircuitBreaker", "Python", "Theo dõi lỗi, chuyển sang mô hình dự phòng")
  Component(metrics, "MetricsExporter", "Python", "Phơi số đo: TTFT, độ dài hàng đợi, trạng thái ngắt mạch, tỉ lệ cache hit")
}
Container(primary, "Primary LLM Worker", "GPU RTX 4090", "Mô hình chính")
Container(fallback, "Fallback LLM Worker", "CPU", "Mô hình nhỏ dự phòng")
ContainerDb(redis, "Cache Store", "Redis", "Câu trả lời đã sinh")

Rel(backend, router, "Gửi yêu cầu suy luận", "HTTP/REST, streaming")
Rel(router, limiter, "1. Kiểm tra hạn mức", "gọi hàm")
Rel(router, cache, "2. Tra và lưu câu trả lời", "gọi hàm")
Rel(router, batcher, "3. Xếp yêu cầu vào hàng đợi", "asyncio queue")
Rel(batcher, breaker, "4. Giao lô suy luận", "gọi hàm")
Rel(breaker, primary, "5a. Suy luận khi Closed / thử khi Half-Open", "HTTP, streaming")
Rel(breaker, fallback, "5b. Suy luận khi Open", "HTTP, streaming")
Rel(cache, redis, "Đọc/ghi", "RESP/TCP")
Rel(limiter, metrics, "Số yêu cầu bị từ chối", "gọi hàm")
Rel(batcher, metrics, "Độ dài hàng đợi, kích thước lô", "gọi hàm")
Rel(breaker, metrics, "Trạng thái, số lỗi", "gọi hàm")

SHOW_LEGEND()
@enduml
```

**Đường đi của một yêu cầu:** `RequestRouter` → (1) `RateLimiter` kiểm tra hạn mức → (2) `ResponseCache` tra câu trả lời có sẵn → (3) `BatchScheduler` xếp hàng và gom lô → (4) `CircuitBreaker` → (5a) Primary LLM Worker khi Closed/Half-Open, hoặc (5b) Fallback LLM Worker khi Open.

### 2.4 Bảng rà soát sơ đồ AI

| # | Tiêu chí rà soát | Đạt? | Lỗi AI đã sửa |
| --- | --- | --- | --- |
| 1 | Mỗi phần tử có tên, loại, công nghệ và trách nhiệm rõ ràng | Đạt sau khi sửa | Bản đầu AI dùng cú pháp C4 riêng của Mermaid (`C4Context`): nhãn quan hệ đè lên hộp phần tử, không đọc được công nghệ. Đổi sang `flowchart` với nhãn ba dòng *Tên / [Loại: công nghệ] / trách nhiệm* và màu theo quy ước C4. Web App và API Gateway chưa có công nghệ cụ thể ở Lab 2–3 nên ghi mức chung ("SPA trên trình duyệt", "Reverse proxy") thay vì để AI tự chọn sản phẩm |
| 2 | Mọi quan hệ có nhãn hành động và giao thức | Đạt sau khi sửa | Ở Level 3, AI vẽ thêm quan hệ `RateLimiter → Cache Store` làm hai nhãn đè nhau; quan hệ này cũng không có căn cứ (token bucket cho một tiến trình gateway giữ trong bộ nhớ là đủ). Đã bỏ quan hệ, sửa mô tả `RateLimiter` thành "Token bucket trong bộ nhớ" và sửa mô tả Cache Store ở Level 2 cho khớp |
| 3 | Không có phần tử "ma" do AI tự thêm mà không có lý do | Đạt | Ba container ngoài danh sách của đề đều có lý do (mục 2.2). Không thêm Prometheus/Grafana: `MetricsExporter` chỉ phơi số đo, hệ giám sát để Lab 7 (LLMOps) quyết định |
| 4 | Tên phần tử nhất quán giữa Level 1, 2, 3 và với Lab 4 | Đạt sau khi sửa | (a) Sequence Diagram kịch bản lỗi ban đầu để Web App gọi thẳng IMRS Backend, bỏ qua API Gateway → sửa nhãn "qua API Gateway". (b) Lab 4 vẽ `ResponseCache` như một bước của luồng truy vấn; Lab 5 (theo khung đề) đặt nó trong LLM Serving Gateway. Thống nhất: `ResponseCache` là **một** thành phần, triển khai trong Gateway; sơ đồ Lab 4 là khung nhìn logic. Khóa cache phải gồm vai trò như ADR-0002 → đã ghi vào mô tả thành phần. (c) "Vector Store" (Lab 5) = Qdrant + `VectorDBConnector` (Lab 4) |
| 5 | Đúng cấp độ trừu tượng (không lẫn component vào sơ đồ container) | Đạt | Level 2 chỉ nhắc tên component của Backend trong phần mô tả, không vẽ thành hộp. Level 3 chỉ mở một container (LLM Serving Gateway); các container khác giữ nguyên là hộp container |
| 6 | Có chú giải (legend) và hiển thị không lỗi cú pháp | Đạt sau khi sửa | Mermaid không có `SHOW_LEGEND()` → thêm khung "Chú giải" vào từng sơ đồ. Cả 5 sơ đồ Mermaid render không lỗi bằng Mermaid CLI 11.16. Deployment View bản đầu bị lỗi bố cục (node GPU vẽ đè lên node ứng dụng, hộp HIS che đường nối tới CSDL) do lồng `subgraph` ba cấp → bỏ một cấp lồng. **Ba tệp `.puml` chưa được render** — phải tự kiểm tra |

---

## 3. Nhiệm vụ 3 — Sequence Diagram kịch bản lỗi và Deployment View

### 3.1 Sequence Diagram — Circuit Breaker và chế độ suy giảm

Mã nguồn: [`diagrams/sequence-circuit-breaker.mmd`](diagrams/sequence-circuit-breaker.mmd)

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

![Sequence Circuit Breaker](images/sequence-circuit-breaker.png)

#### Kiểm tra theo yêu cầu của đề

| Yêu cầu | Vị trí trên sơ đồ |
| --- | --- |
| LLM chính quá thời gian chờ nhiều lần | Giai đoạn 1, khối `loop` 3 yêu cầu liên tiếp; mũi tên `--x` là lời gọi không có phản hồi |
| Trạng thái **Closed** | Ghi chú đầu sơ đồ và Giai đoạn 1 |
| Trạng thái **Open**; yêu cầu chuyển sang Fallback Worker | Bước chuyển OPEN cuối Giai đoạn 1; Giai đoạn 2 không còn lời gọi nào tới Primary |
| Phản hồi kèm cờ `degraded` | `degraded = true` trên mọi thông điệp trả về khi dùng Fallback |
| Thông báo cho người dùng | Web App hiển thị "Đang chạy chế độ suy giảm"; gỡ thông báo khi `degraded = false` |
| Sau thời gian chờ chuyển **Half-Open** và thử lại | Giai đoạn 3; khối `alt` có cả hai kết cục: về Closed hoặc quay lại Open |

**Tham số (đề xuất thiết kế, cần hiệu chỉnh bằng số đo):** `FAILURE_THRESHOLD = 3` lỗi liên tiếp; `REQUEST_TIMEOUT = 1,5 s`; `OPEN_DURATION = 30 s`. Với ba yêu cầu nối tiếp nhau, thời gian phát hiện là 3 × 1,5 = 4,5 s, nằm trong giới hạn 5 s của ASR-3; giờ cao điểm các yêu cầu chồng nhau nên phát hiện nhanh hơn. Trong lúc đang đếm lỗi, từng yêu cầu vẫn được chuyển sang Fallback nên người dùng không nhận lỗi.

### 3.2 Deployment View

Mã nguồn: [`diagrams/deployment.mmd`](diagrams/deployment.mmd)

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

![Deployment View](images/deployment.png)

#### Sơ đồ triển khai thỏa mãn ràng buộc PII (TC-2) như thế nào

1. **Mọi nơi dữ liệu bệnh nhân đi qua đều nằm trong LAN bệnh viện.** Ba node máy chủ (ứng dụng, GPU, cơ sở dữ liệu) và HIS cùng ở trong khung "Mạng nội bộ bệnh viện". Không có container nào của IMRS chạy ở ngoài.
2. **Không có đường ra Internet cho dữ liệu.** Tường lửa biên chặn toàn bộ kết nối đi ra từ các vùng máy chủ (egress deny-all) và toàn bộ kết nối đi vào từ Internet. Trên sơ đồ, đường duy nhất tới nút Internet là đường bị chặn (`x-.-x`).
3. **LLM chạy tại chỗ.** Cả mô hình chính (GPU RTX 4090) lẫn mô hình dự phòng (CPU) đều là tiến trình trong mạng nội bộ; phương án "dự phòng bằng API đám mây" bị loại vì khi LLM chính hỏng, prompt chứa ngữ cảnh bệnh án sẽ bị gửi ra ngoài đúng vào lúc ít người để ý nhất.
4. **Embedding và kho vector cũng tại chỗ** (ADR-0001, quyết định D2 của Lab 4): Qdrant ở node cơ sở dữ liệu, mô hình embedding chạy trong IMRS Backend.
5. **Người dùng truy cập từ trong mạng.** Máy trạm bác sĩ và kiosk/thiết bị bệnh nhân kết nối qua mạng nội bộ tới API Gateway bằng HTTPS. *Giả định:* bệnh nhân dùng tài liệu hướng dẫn tại bệnh viện (kiosk hoặc Wi-Fi nội bộ). Nếu sau này cho bệnh nhân truy cập từ nhà thì cần một vùng DMZ chỉ phục vụ tài liệu hướng dẫn, không chạm tới bệnh án — đó là một quyết định kiến trúc mới.
6. **Cập nhật phần mềm và mô hình** được mang vào theo đường ngoại tuyến (tải ở máy ngoài, kiểm tra, chép vào), vì máy chủ không có đường ra Internet. Đây là chi phí vận hành phải chấp nhận.

Điều sơ đồ **chưa** thể hiện: mã hóa dữ liệu lưu trữ, phân quyền quản trị viên trên các node, và sao lưu. Chúng không ảnh hưởng tới việc "dữ liệu có rời mạng hay không" nhưng cần được bổ sung ở khung nhìn bảo mật của Lab 7.

---

## 4. Nhiệm vụ 4 — Ước lượng năng lực và phân tích đánh đổi Latency – Throughput

Bảng tính: [`capacity-estimation.xlsx`](capacity-estimation.xlsx) — 5 sheet: *Giả định* (ô đầu vào chữ xanh), *Ước lượng*, *Độ nhạy MAX_WAIT*, *Kiểm chứng tay*, *Mô phỏng*. Mọi ô kết quả là công thức tham chiếu về sheet *Giả định*.

### 4.1 Giả định

| Tham số | Giá trị | Nguồn |
| --- | --- | --- |
| Tải giờ cao điểm | 100 bác sĩ, mỗi người 1 câu hỏi / 30 s | Đề Lab 5 |
| Thời gian GPU xử lý một lô | lô 1: 0,4 s · lô 4: 0,6 s · lô 8: 0,9 s | Đề Lab 5 (giả định minh họa) |
| MAX_WAIT_TIME | 50 ms | Đề Lab 5 |
| Giới hạn TTFT | 1,5 s | `LAB1_REPORT.md` (ASR-1) |

### 4.2 Công thức và kết quả

- Tải đến: **λ = số bác sĩ / chu kỳ** = 100 / 30 = 3,33 req/s
- Thông lượng tối đa: **μ(b) = b / T(b)**
- Hệ số sử dụng GPU: **ρ = λ / μ**; ρ ≥ 1 thì yêu cầu đến nhanh hơn khả năng xử lý, hàng đợi tăng vô hạn

| Kích thước lô b | T(b) (s) | λ (req/s) | μ (req/s) | ρ | Đáp ứng tải? | Dự trữ năng lực (μ/λ − 1) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,4 | 3,33 | 2,50 | **1,33** | **Không — quá tải** | −25% |
| 4 | 0,6 | 3,33 | 6,67 | **0,50** | Có | +100% |
| 8 | 0,9 | 3,33 | 8,89 | **0,375** | Có | +167% |

**Cấu hình không đáp ứng được tải: lô 1.** Mỗi giây đến 3,33 yêu cầu nhưng GPU chỉ xử lý được 2,5, nên mỗi giây hàng đợi dài thêm khoảng 0,83 yêu cầu. Mô phỏng xác nhận: sau 300 s còn tồn 221 yêu cầu và độ trễ trung bình lên tới 38,8 s.

### 4.3 Kiểm chứng bằng tay

| Đại lượng | Phép tính tay | Kết quả tay | Bảng tính | Kết luận |
| --- | --- | --- | --- | --- |
| Tải đến λ | 100 ÷ 30 | 3,3333 | 3,3333 | Khớp |
| μ, lô 4 | 4 ÷ 0,6 | 6,6667 | 6,6667 | Khớp |
| ρ, lô 4 | 3,3333 ÷ 6,6667 | 0,5000 | 0,5000 | Khớp |
| μ, lô 1 | 1 ÷ 0,4 | 2,5000 | 2,5000 | Khớp |
| ρ, lô 1 | 3,3333 ÷ 2,5 | 1,3333 | 1,3333 | Khớp |
| μ, lô 8 | 8 ÷ 0,9 | 8,8889 | 8,8889 | Khớp |
| ρ, lô 8 | 3,3333 ÷ 8,8889 | 0,3750 | 0,3750 | Khớp |

Sheet *Kiểm chứng tay* so số gõ tay với ô công thức và báo "LỆCH" nếu sai khác quá 0,001. **Các công thức λ, μ, ρ của AI đúng.** Điểm phải sửa nằm ở phần độ trễ, xem mục 4.4.

### 4.4 Ước lượng độ trễ và điểm AI dùng công thức chưa đủ

Ước lượng độ trễ đầu tiên của AI chỉ có một công thức: `W + T(b)` (chờ gom lô rồi chạy lô). Công thức này chỉ đúng khi yêu cầu đến lúc **GPU đang rảnh**. Nếu yêu cầu đến ngay sau khi một lô vừa bắt đầu chạy, nó phải chờ lô đó xong, rồi mới tới lượt lô của mình. Đã thêm cột thứ hai `W + 2·T(b)` cho trường hợp "vừa lỡ một lô đầy":

| b | GPU rảnh: W + T(b) | Vừa lỡ một lô đầy: W + 2·T(b) | So với TTFT 1,5 s |
| --- | --- | --- | --- |
| 4 | 0,05 + 0,6 = **0,65 s** | 0,05 + 1,2 = **1,25 s** | Đạt cả hai |
| 8 | 0,05 + 0,9 = **0,95 s** | 0,05 + 1,8 = **1,85 s** | Vượt khi lỡ lô đầy |

Cả hai cột đều coi "lô xử lý xong" là lúc người dùng nhận phản hồi, tức là cận trên thận trọng của TTFT, và **chưa tính** thời gian truy xuất RAG phía trước.

### 4.5 Đối chiếu với mô phỏng asyncio (mở rộng tùy chọn)

`batching_sim.py` (chỉ thư viện chuẩn) mô phỏng 300 s với yêu cầu đến ngẫu nhiên (Poisson), seed cố định. Kết quả một lần chạy:

```text
Số yêu cầu: 951 trong 300 s (tải thực tế 3.17 req/s)

BATCH  MAX_WAIT  đã xử lý  tồn đọng  lô TB  trễ TB (s)  p95 (s)  max (s)
------------------------------------------------------------------------
    1      50ms       729       221   1.00       38.78    76.66    80.64
    4      50ms       951         0   1.91        0.78     1.11     1.50
    8      50ms       951         0   1.96        0.78     1.13     1.39
    4       1ms       951         0   1.77        0.74     1.09     1.61
    4     500ms       951         0   3.12        0.99     1.52     1.86
    8       1ms       951         0   1.78        0.74     1.08     1.46
    8     500ms       951         0   3.70        1.22     1.79     2.21
```

Ba điều mô phỏng cho thấy mà bảng tính không thấy:

1. **Ở tải này lô hầu như không bao giờ đầy.** Kích thước lô trung bình chỉ khoảng 1,9 dù giới hạn là 4 hay 8, vì trong cửa sổ 50 ms chỉ có trung bình 0,17 yêu cầu đến thêm. Do đó lô 4 và lô 8 cho độ trễ gần như nhau (trung bình 0,78 s, p95 khoảng 1,1 s). Thông lượng tối đa μ là *trần năng lực*, không phải điểm làm việc.
2. **Lô tự lớn lên khi GPU bận.** Với MAX_WAIT = 1 ms hệ thống vẫn ổn định: yêu cầu dồn lại trong lúc GPU chạy lô trước và được gom vào lô kế tiếp.
3. **Giá trị lớn nhất chạm giới hạn.** Với lô 4 / 50 ms, độ trễ lớn nhất quan sát được là 1,50 s — bằng đúng giới hạn TTFT, và chưa cộng thời gian truy xuất. p95 đạt, nhưng phần đuôi thì sát nút.

*Hạn chế của mô phỏng:* thời gian xử lý các lô cỡ 2, 3, 5, 6, 7 là nội suy tuyến tính (đề không cho); thời gian được nén 20 lần nên có sai số định thời vài phần trăm; chỉ có tải tra cứu, chưa có tải tóm tắt bệnh án dùng chung GPU.

### 4.6 Phân tích đánh đổi

**Cấu hình phù hợp nhất: BATCH_SIZE = 4, MAX_WAIT_TIME = 50 ms** (ghi ở [ADR-0003](../adr/0003-cau-hinh-dynamic-batching.md)).

*Vì sao không phải lô 1.* Lô 1 cho độ trễ xử lý thấp nhất trên giấy (0,4 s) nhưng ρ = 1,33. Đây là ví dụ rõ nhất rằng tối ưu độ trễ của *một* yêu cầu có thể phá hỏng độ trễ của *mọi* yêu cầu: khi hàng đợi không bao giờ vơi, thời gian chờ tăng theo thời gian vận hành và ASR-1 bị vi phạm chỉ sau vài chục giây cao điểm.

*Vì sao lô 4 chứ không phải lô 8.* Lô 8 có trần thông lượng cao hơn (8,89 so với 6,67 req/s) và ρ thấp hơn (0,375 so với 0,5). Nếu chỉ nhìn ρ thì lô 8 thắng. Nhưng ở tải 3,33 req/s cả hai đều dư năng lực và — như mô phỏng cho thấy — cho cùng một độ trễ, vì lô không đầy. Sự khác biệt chỉ lộ ra khi có **đột biến tải**: lúc đó lô 8 sẽ thật sự gom đủ 8 yêu cầu, mỗi lô chạy 0,9 s, và một yêu cầu vừa lỡ lô phải chờ tới 1,85 s — vượt giới hạn 1,5 s. Lô 4 giới hạn thời gian một lô ở 0,6 s nên trường hợp tương ứng là 1,25 s. Nói cách khác, BATCH_SIZE là **cái chặn trên cho độ trễ của một lô**: chọn 4 là chấp nhận trần thông lượng thấp hơn 25% để đổi lấy việc không lô nào chạy lâu hơn 0,6 s. Với dự trữ năng lực +100% thì trần 6,67 req/s vẫn gấp đôi tải cao điểm.

*Cái giá của lựa chọn này.* Nếu tải thực tế vượt 6,67 req/s (ví dụ khi tính năng tóm tắt bệnh án dùng chung GPU chạy cùng lúc), lô 4 sẽ quá tải trong khi lô 8 còn trụ được. Vì vậy cấu hình phải đi kèm *Bound Queue Sizes* (từ chối sớm thay vì để hàng đợi phình) và số đo `queue_length` từ `MetricsExporter` để biết khi nào cần xét lại.

**MAX_WAIT_TIME là Sensitivity Point.** Tham số này tác động trực tiếp tới độ trễ của mọi yêu cầu đến lúc GPU rảnh.

- *Tăng lên 500 ms:* số yêu cầu đến thêm trong cửa sổ chờ tăng từ 0,17 lên 1,67, lô trung bình lớn hơn (mô phỏng: 3,1 với lô 4; 3,7 với lô 8), GPU chạy ít lô hơn cho cùng lượng việc. Nhưng mỗi yêu cầu đầu lô phải chờ thêm tới nửa giây: cận trên khi GPU rảnh thành 1,1 s (lô 4) và 1,4 s (lô 8); trường hợp lỡ lô là 1,7 s và 2,3 s. Mô phỏng cho p95 = 1,52 s (lô 4) và 1,79 s (lô 8) — **vượt giới hạn TTFT**. Thông lượng tối đa μ không đổi vì nó chỉ phụ thuộc b và T(b); cái thay đổi là hiệu suất dùng GPU ở tải thấp.
- *Giảm xuống 1 ms:* gần như không còn chờ gom lô. Khi GPU rảnh, yêu cầu chạy ngay với lô 1 (0,4 s). Hệ thống vẫn ổn định ở tải 3,33 req/s vì lô tự hình thành từ các yêu cầu dồn lại trong lúc GPU bận (mô phỏng: lô trung bình 1,77; độ trễ trung bình 0,74 s, thấp hơn một chút so với 50 ms). Cái mất là GPU chạy nhiều lô nhỏ hơn — kém hiệu quả hơn trên mỗi yêu cầu — và sẽ chạm trần sớm hơn nếu thời gian lô nhỏ thực tế tệ hơn giả định.

Như vậy quanh giá trị 50 ms, độ trễ khá "phẳng" (1 ms và 50 ms cho kết quả gần nhau), nhưng tăng lên vài trăm mili-giây là vượt ASR-1. Vùng an toàn là dưới khoảng 100 ms.

**Đây có phải là Trade-off Point không?** Có, với một lưu ý về cách gọi tên. Theo ATAM, Trade-off Point là tham số ảnh hưởng tới *nhiều* thuộc tính chất lượng theo hướng ngược nhau. MAX_WAIT_TIME (cùng với BATCH_SIZE) kéo hai đại lượng theo hai hướng: tăng lên thì **độ trễ** xấu đi còn **hiệu quả sử dụng GPU / thông lượng trên mỗi lô** tốt lên. Cả hai đều là thước đo của Performance, nên nếu xét chặt chẽ thì đây là đánh đổi *bên trong* một thuộc tính. Nó trở thành Trade-off Point đúng nghĩa khi nhìn ở mức driver nghiệp vụ: thông lượng trên một GPU chính là **chi phí phần cứng**. Bệnh viện chỉ có 1 RTX 4090 và ngân sách 15.000 USD (TC-1, BC-1); nếu không gom lô thì phải mua thêm GPU để đạt cùng thông lượng. Tức là tham số này đánh đổi **Performance (độ trễ của ASR-1)** với **Cost (ràng buộc ngân sách)** — hai mối quan tâm của hai nhóm stakeholder khác nhau (bác sĩ và ban giám đốc). Vì thế nó phải được ghi thành quyết định (ADR-0003) và được theo dõi bằng số đo, không để mặc định trong mã.

---

## 5. Nguồn tham khảo

- Bass, Clements & Kazman, *Software Architecture in Practice* — Performance Tactics, Availability Tactics.
- Trích đoạn về phân loại Performance tactics (Control Resource Demand / Manage Resources; Throttling là pattern đóng gói tactic Manage Work Requests): <https://www.informit.com/articles/article.aspx?p=3197432&seqNum=3>
- Trích đoạn về Availability (Redundant Spare; Circuit Breaker thuộc nhóm pattern): <https://www.informit.com/articles/article.aspx?p=3197432&seqNum=4>
- Lab 4: `LAB4_RAG_DESIGN.md`, ADR-0001, ADR-0002.

## 6. Đối chiếu sản phẩm bàn giao

| Yêu cầu của đề | Vị trí |
| --- | --- |
| Bảng ánh xạ chiến thuật (≥ 6 dòng) | Mục 1 — 11 dòng |
| Ba sơ đồ C4 Level 1–3 (mã nguồn và ảnh) | Mục 2.1–2.3; `diagrams/`, `images/` |
| Deployment View và Sequence Diagram kịch bản lỗi (mã nguồn và ảnh) | Mục 3 |
| Bảng rà soát sơ đồ AI đã điền | Mục 2.4 |
| Bảng tính ước lượng năng lực (.xlsx) | `capacity-estimation.xlsx`; tóm tắt ở mục 4.2–4.4 |
| Đoạn phân tích đánh đổi ≥ 1 trang | Mục 4.6 |
| `adr/0003-cau-hinh-dynamic-batching.md` | Thư mục `adr/` |
| `AI_LOG.md` ≥ 5 mục cho Lab 5 | `AI_LOG.md` |
