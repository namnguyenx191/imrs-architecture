# LAB 4 — Thiết kế phân hệ tra cứu tri thức RAG và ghi quyết định kiến trúc (ADR)

- **Môn học:** CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)
- **Hệ thống:** Intelligent Medical Record System (IMRS) — tính năng "Trợ lý tra cứu phác đồ"
- **Công cụ AI:** Claude · **Sơ đồ:** Mermaid · **Ngày:** 2026-11-14
- **Tệp liên quan:** [`context-pack.md`](../context-pack.md) · [`adr/0001-chon-vector-store.md`](../adr/0001-chon-vector-store.md) · [`adr/0002-co-che-phan-quyen-truy-xuat.md`](../adr/0002-co-che-phan-quyen-truy-xuat.md) · [`AI_LOG.md`](AI_LOG.md)

> **Số liệu từ Lab 1.** Ba chỉ số Response Measure (TTFT ≤ 1,5 s; 0% rò rỉ; chuyển đổi ≤ 5 s) lấy từ `lab1/LAB1_REPORT.md` (ASR-1, ASR-2, ASR-3).

---

## 1. Nhiệm vụ 1 — Architectural Drivers của phân hệ RAG

### 1.1 Prompt đã dùng

```text
[VAI TRÒ]   Bạn là kiến trúc sư phần mềm cho hệ thống y tế có tích hợp AI.
[BỐI CẢNH]  <dán context-pack.md>
            Tính năng mới: Trợ lý tra cứu phác đồ dùng kiến trúc RAG trên kho 5.000 PDF nội bộ.
[NHIỆM VỤ]  Liệt kê các Architectural Drivers của phân hệ RAG, chia 3 nhóm:
            yêu cầu chức năng chính, thuộc tính chất lượng (ASR), ràng buộc.
[ĐỊNH DẠNG] Bảng Markdown: | Mã | Nhóm | Mô tả | Liên quan ASR/ràng buộc nào của Lab 1 | Mức ưu tiên |
[TIÊU CHÍ]  Không tự đặt ra con số hiệu năng mới; chỉ dùng số liệu có trong bối cảnh.
```

### 1.2 Bảng Architectural Drivers

| Mã | Nhóm | Mô tả | Liên quan ASR / ràng buộc của Lab 1 | Ưu tiên | Nguồn |
| --- | --- | --- | --- | --- | --- |
| DR-01 | Chức năng | Bác sĩ đặt câu hỏi bằng ngôn ngữ tự nhiên; hệ thống truy xuất các đoạn phác đồ liên quan và LLM tổng hợp câu trả lời **có trích dẫn nguồn** (tên tài liệu, trang) | Bối cảnh Lab 1 (tra cứu phác đồ qua chat) | Cao | AI đề xuất – giữ nguyên |
| DR-02 | Chức năng | Nạp tri thức từ khoảng 5.000 PDF nội bộ: trích xuất văn bản → chia đoạn → sinh vector → lưu kèm metadata | Bối cảnh Lab 4 | Cao | AI đề xuất – giữ nguyên |
| DR-03 | Chất lượng – Security | **Phân quyền truy xuất theo vai trò:** phác đồ chuyên môn chỉ trả cho bác sĩ; tài liệu hướng dẫn trả cho cả bệnh nhân. Vai trò do máy chủ xác thực, không tin giá trị client khai báo | ASR-2 (0% rò rỉ) | Cao | AI đề xuất – giữ nguyên |
| DR-04 | Chất lượng – Performance | **Độ trễ TTFT:** khi 100 kết nối đồng thời, hệ thống truy xuất tài liệu và bắt đầu stream câu trả lời trong giới hạn của ASR-1 (TTFT p95 ≤ 1,5 s theo `LAB1_REPORT.md`) | ASR-1 | Cao | AI đề xuất – SV sửa *(AI dùng số ví dụ trong đề Lab 1 như số đã chốt; SV đối chiếu lại với `LAB1_REPORT.md`)* |
| DR-05 | Ràng buộc – Kỹ thuật/Pháp lý | **Dữ liệu không rời mạng nội bộ:** tài liệu, câu hỏi, vector và prompt đều được xử lý trong mạng bệnh viện; không gọi API đám mây cho embedding, vector DB hay LLM | TC-2 | Cao | AI đề xuất – giữ nguyên |
| DR-06 | Chất lượng – Modifiability | **Thay thế mô hình embedding:** đổi mô hình (kể cả đổi số chiều vector) chỉ ảnh hưởng `EmbeddingService` và việc nạp lại kho; không sửa `QueryOrchestrator`, `PromptBuilder` | Không có ASR tương ứng ở Lab 1 — driver mới của Lab 4, **chưa có Response Measure** | Trung bình | AI đề xuất – SV sửa *(ghi rõ là driver mới, chưa có thước đo; không tự đặt số)* |
| DR-07 | Chất lượng – Security | Chống Prompt Injection / SQL Injection qua câu hỏi: phát hiện, ngăn chặn và ghi nhật ký bảo mật | ASR-2 | Cao | AI đề xuất – giữ nguyên |
| DR-08 | Chất lượng – Auditability | Ghi lại mỗi truy vấn: ai hỏi, vai trò, tài liệu nào được dùng, kết quả (trả lời / từ chối / không tìm thấy) | ASR-2 (yêu cầu "ghi nhật ký bảo mật") | Trung bình | AI đề xuất – giữ nguyên |
| DR-09 | Chất lượng – Availability | Khi LLM nội bộ mất kết nối, tính năng tra cứu không làm sập ứng dụng chính; chuyển sang mô hình backup | ASR-3 — *ASR gốc nói về tác vụ phân tích bệnh án; áp dụng sang tra cứu là mở rộng, cần stakeholder xác nhận* | Trung bình | AI đề xuất – SV sửa *(thêm ghi chú về phạm vi của ASR-3)* |
| DR-10 | Ràng buộc – Kỹ thuật | Hạ tầng có 1 GPU RTX 4090 (24 GB VRAM) dùng chung cho LLM và (nếu cần) mô hình embedding | TC-1 | Cao | AI đề xuất – giữ nguyên |
| DR-11 | Ràng buộc – Kinh doanh | Ngân sách 15.000 USD, thời hạn 4 tháng: ưu tiên mã nguồn mở, tận dụng hạ tầng có sẵn, tránh phương án cần đội vận hành riêng | BC-1, BC-2 | Cao | AI đề xuất – giữ nguyên |
| DR-12 | Ràng buộc – Kỹ thuật | Tái sử dụng thành phần của Lab 2–3 (`QueryOrchestrator`, `PIIRedactor`, `VectorDBConnector`, `APIGateway`, PostgreSQL, Qdrant) và giữ nguyên tên | Lab 2 (Layered View), Lab 3 (C&C View) | Trung bình | AI đề xuất – giữ nguyên |

> Cột **Nguồn** ghi theo đúng những gì đã xảy ra khi rà soát bảng của AI. Chưa có dòng "SV bổ sung": nếu khi đối chiếu với `LAB1_REPORT.md` bạn thêm driver nào thì ghi dòng đó với nguồn "SV bổ sung".

### 1.3 Kết quả đối chiếu với Lab 1

| Loại sai lệch | Nội dung | Cách xử lý |
| --- | --- | --- |
| **AI bỏ sót** | Không phát hiện driver nào của Lab 1 bị thiếu so với context pack. Lưu ý: AI chỉ thấy context pack, không thấy `LAB1_REPORT.md` gốc, nên phải tự đối chiếu lại với báo cáo gốc | Đối chiếu thủ công từng ASR và ràng buộc |
| **AI tự suy diễn không có căn cứ** | (1) Dùng các số ví dụ trong đề Lab 1 (1,5 s; 5 s) như số đã chốt. (2) Áp ASR-3 — vốn viết cho tác vụ *phân tích bệnh án* — sang tính năng tra cứu | (1) Đối chiếu với `LAB1_REPORT.md`: ba con số trùng khớp với ASR-1/2/3; ghi nguồn ở DR-04 và đầu báo cáo. (2) Ghi rõ đây là mở rộng ở DR-09 |
| **AI diễn đạt thiếu** | DR-06 (Modifiability) được viết như một ASR nhưng không có Response Measure | Ghi rõ "chưa có Response Measure"; không tự đặt số vì đề cấm tự đặt số liệu mới |
| **Chưa có số đo** | Số chunk của kho sau khi chia đoạn, RAM cần cho Qdrant | Không ước lượng trong bảng; ghi thành việc cần làm ở ADR-0001 |

---

## 2. Nhiệm vụ 2 — So sánh phương án thiết kế và kiểm chứng

Thang đánh giá: ✅ tốt · ⚠️ chấp nhận được, có điều kiện · ❌ không đạt. Mỗi tiêu chí gắn với một driver ở mục 1.

### 2.1 D1 — Kho lưu trữ vector

| Tiêu chí (driver) | Qdrant tự triển khai nội bộ | pgvector trên PostgreSQL sẵn có | Vector DB đám mây (managed) |
| --- | --- | --- | --- |
| Độ trễ (DR-04) | ✅ Dịch vụ chuyên dụng; lọc payload ngay trong lúc duyệt HNSW | ⚠️ Đủ dùng ở quy mô này, nhưng dùng chung tài nguyên với CSDL nghiệp vụ; truy vấn có lọc cần cấu hình thêm | ⚠️ Thêm một chặng mạng Internet trên đường đi của TTFT |
| Bảo mật / lọc quyền (DR-03) | ✅ Filter theo payload index trong truy vấn | ⚠️ `WHERE` áp sau khi quét chỉ mục xấp xỉ; cần iterative scan (≥ 0.8.0) hoặc partial index | ⚠️ Tùy nhà cung cấp |
| Chi phí (DR-11) | ✅ Mã nguồn mở, chạy trên máy chủ sẵn có | ✅ Không thêm gì | ❌ Phí thuê bao định kỳ |
| Độ phức tạp vận hành (DR-11) | ⚠️ Thêm một dịch vụ phải sao lưu, giám sát | ✅ Dùng chung quy trình sao lưu PostgreSQL | ✅ Nhà cung cấp lo |
| Khả năng thay thế (DR-06) | ✅ Ẩn sau `VectorDBConnector`; đổi số chiều = tạo collection mới | ✅ Ẩn sau `VectorDBConnector`; đổi số chiều = cột/bảng mới | ⚠️ Rủi ro khóa nhà cung cấp |
| Phù hợp ràng buộc PII (DR-05) | ✅ Trong mạng nội bộ | ✅ Trong mạng nội bộ | ❌ **Vi phạm TC-2** — nội dung tài liệu và vector rời mạng bệnh viện |
| **Kết luận** | **Chọn** | Dự phòng hợp lệ | **Loại** |

### 2.2 D2 — Dịch vụ embedding

| Tiêu chí (driver) | Mô hình mã nguồn mở đa ngôn ngữ chạy nội bộ | API embedding của nhà cung cấp đám mây |
| --- | --- | --- |
| Độ trễ (DR-04) | ✅ Gọi trong mạng LAN; ⚠️ nếu dùng chung GPU với LLM thì tranh chấp VRAM | ⚠️ Phụ thuộc Internet và giới hạn tần suất của nhà cung cấp |
| Bảo mật (DR-03, DR-07) | ✅ Câu hỏi và tài liệu không rời máy chủ | ❌ Câu hỏi của bác sĩ (có thể chứa thông tin bệnh nhân) và nội dung tài liệu được gửi cho bên thứ ba |
| Chi phí (DR-11) | ✅ Không phí theo lượt gọi | ⚠️ Trả theo token, cả lúc nạp 5.000 PDF lẫn mỗi câu hỏi |
| Độ phức tạp vận hành | ⚠️ Tự đóng gói, tự phục vụ mô hình | ✅ Không phải vận hành |
| Khả năng thay thế (DR-06) | ✅ Đổi mô hình trong `EmbeddingService`, nạp lại kho | ⚠️ Nhà cung cấp ngừng một phiên bản mô hình → buộc nạp lại toàn bộ kho theo lịch của họ |
| Phù hợp ràng buộc PII (DR-05) | ✅ | ❌ **Vi phạm TC-2** |
| **Kết luận** | **Chọn** (ứng viên: `BAAI/bge-m3`; chạy CPU cho câu hỏi đơn lẻ nếu GPU bận) | **Loại** |

### 2.3 D3 — Cơ chế phân quyền truy xuất

| Tiêu chí (driver) | Pre-filter (lọc metadata trong truy vấn vector) | Post-filter (lọc sau khi truy xuất) | Tách collection theo vai trò |
| --- | --- | --- | --- |
| Độ trễ (DR-04) | ✅ Một truy vấn, đủ k kết quả | ⚠️ Phải lấy dư k×n để bù phần bị loại | ⚠️ Bác sĩ phải truy vấn nhiều collection rồi trộn kết quả |
| Bảo mật (DR-03) | ✅ Đoạn ngoài quyền không rời kho | ❌ Đoạn ngoài quyền đã nằm trong bộ nhớ ứng dụng trước khi bị loại | ✅ Cách ly vật lý |
| Chi phí | ✅ | ✅ | ⚠️ Nhân bản tài liệu dùng chung |
| Độ phức tạp vận hành | ⚠️ Phải tạo payload index trước khi nạp; nhãn phải đúng | ✅ Đơn giản nhất | ❌ Mỗi vai trò mới là một collection + sửa luồng nạp |
| Khả năng thay thế / mở rộng vai trò | ✅ Thêm giá trị payload | ✅ | ❌ |
| Phù hợp ràng buộc | ✅ | ⚠️ Khó chứng minh "0% rò rỉ" của ASR-2 | ✅ |
| **Kết luận** | **Chọn** | Loại | Loại (giữ làm phương án nâng cấp) |

### 2.4 Kiểm chứng các khẳng định kỹ thuật của AI

| # | Khẳng định của AI | Kết quả | Nguồn đối chiếu | Ghi chú |
| --- | --- | --- | --- | --- |
| K1 | Qdrant áp bộ lọc **trong lúc** duyệt đồ thị HNSW (filterable HNSW) chứ không lọc sau; cần payload index cho trường dùng để lọc | **Đúng**, nhưng **thiếu** một điều kiện | Qdrant, *Filtering in Vector Search* — <https://qdrant.tech/articles/vector-search-filtering/> ; *Indexing* — <https://qdrant.tech/documentation/indexing/> | Tài liệu nêu thêm: payload index phải được tạo **trước khi nạp dữ liệu**; tạo sau thì phải dựng lại chỉ mục HNSW mới có các cạnh phục vụ lọc. Bản so sánh ban đầu của AI không nhắc điều này → đã đưa vào ADR-0001, ADR-0002 |
| K2 | Với pgvector + chỉ mục xấp xỉ (HNSW/IVFFlat), điều kiện `WHERE` được áp sau khi quét chỉ mục nên truy vấn có lọc có thể trả về ít dòng hơn `LIMIT`; từ bản 0.8.0 có iterative index scan để quét tiếp | **Đúng** | pgvector README, mục *Filtering* và *Iterative Index Scans* — <https://github.com/pgvector/pgvector> ; thông báo phát hành 0.8.0 — <https://www.postgresql.org/about/news/pgvector-0.8.0-released-2952/> | Iterative scan mặc định tắt, phải bật `hnsw.iterative_scan` |
| K3 | `BAAI/bge-m3` là mô hình embedding đa ngôn ngữ (hơn 100 ngôn ngữ), vector 1024 chiều, đầu vào tối đa 8192 token, giấy phép MIT | **Đúng** | Model card `BAAI/bge-m3` — <https://huggingface.co/BAAI/bge-m3> (đối chiếu qua bản sao model card tại <https://build.nvidia.com/baai/bge-m3/modelcard>) | |
| K4 | `bge-m3` phù hợp cho kho tài liệu y khoa tiếng Việt (hàm ý khi AI đề xuất mô hình này) | **Chưa đủ căn cứ** | Model card chỉ nêu hỗ trợ đa ngôn ngữ, không có số đo cho y khoa tiếng Việt | Phải tự đánh giá trên bộ câu hỏi mẫu của bệnh viện trước khi chốt mô hình |
| K5 | "Authorize Actors" là chiến thuật bảo mật thuộc nhóm Resist Attacks | **Đúng** | Bass, Clements & Kazman, *Software Architecture in Practice*, chương Security | Ở cả ấn bản 3 và 4, nhóm Resist Attacks gồm Identify, Authenticate, Authorize Actors, Limit Access, Limit Exposure, Encrypt Data, Separate Entities, Change Default Settings |

### 2.5 AI có tự phát hiện phương án vi phạm ràng buộc PII không?

- **D1 – vector DB đám mây:** AI có tự đánh dấu vi phạm TC-2 (nội dung đoạn tài liệu và vector phải gửi ra ngoài).
- **D2 – API embedding đám mây:** AI có tự đánh dấu vi phạm TC-2, và nêu cả hai luồng dữ liệu bị gửi đi: nội dung tài liệu lúc nạp và *câu hỏi của bác sĩ* ở mỗi lượt truy vấn (câu hỏi có thể chứa thông tin bệnh nhân, ví dụ tuổi, chỉ số xét nghiệm).
- **Hạn chế ghi nhận:** AI chỉ kiểm tra các phương án được hỏi. Nó không tự cảnh báo rằng việc dán ngữ cảnh vào chính chatbot công cộng cũng là dữ liệu rời mạng — người dùng phải tự giữ nguyên tắc này. Trong lab chỉ dùng mô tả hệ thống và dữ liệu giả lập, không có dữ liệu bệnh nhân thật. Ghi trong `AI_LOG.md`, mục 3.

### 2.6 Giải thích: pre-filter và post-filter

**Vì sao pre-filter an toàn hơn đối với chiến thuật Authorize Actors.** Authorize Actors nghĩa là kiểm tra quyền *trước khi* cho tác nhân chạm vào tài nguyên. Với pre-filter, điều kiện `allowed_role` là một phần của chính truy vấn gửi tới kho vector, nên kho chỉ trả về những đoạn mà người hỏi được phép xem. Đoạn ngoài quyền không bao giờ rời khỏi kho. Với post-filter thì ngược lại: kho trả về top-k trên toàn bộ dữ liệu, kể cả phác đồ chuyên môn, rồi mã ứng dụng mới bỏ bớt. Lúc đó dữ liệu ngoài quyền đã nằm trong bộ nhớ của `QueryOrchestrator`. Chỉ cần một sơ suất ở đoạn sau — quên gọi hàm lọc ở một nhánh mã mới, ghi log toàn bộ kết quả để gỡ lỗi, hoặc lưu cache trước khi lọc — là nội dung lọt vào prompt và LLM sẽ kể lại cho người hỏi. Nói cách khác, pre-filter đặt điểm kiểm soát ở ranh giới của dữ liệu, còn post-filter đặt nó ở giữa đường đi và trông cậy vào việc mọi đoạn mã phía sau đều đúng.

**Vì sao post-filter có thể trả về ít hơn k kết quả.** Kho được yêu cầu k đoạn gần nhất mà không biết gì về quyền. Giả sử k = 5 và trong 5 đoạn gần nhất có 4 đoạn thuộc phác đồ chuyên môn. Bệnh nhân hỏi thì sau khi lọc chỉ còn 1 đoạn, dù trong kho vẫn còn nhiều tài liệu hướng dẫn phù hợp đứng ở hạng 6, 7, 8… — chúng không được xét vì đã nằm ngoài top-k ngay từ đầu. Trường hợp xấu nhất là cả k đoạn đều bị loại và người dùng nhận "không tìm thấy" trong khi kho có câu trả lời. Script `rag_poc.py` minh họa đúng tình huống này: với k = 1 và vai trò `patient`, post-filter trả 0 kết quả còn pre-filter vẫn tìm được `HD-102`.

---

## 3. Nhiệm vụ 3 — Sơ đồ kiến trúc RAG (Diagram-as-code)

### 3.1 Sơ đồ luồng RAG

Mã nguồn: [`diagrams/rag-flow.mmd`](diagrams/rag-flow.mmd)

```mermaid
flowchart LR
  subgraph Ingestion["Luồng nạp tri thức (Ingestion)"]
    A[Tài liệu PDF phác đồ] -->|"tải lên nội bộ (HTTPS)"| B[DocumentParser]
    B -->|"văn bản thô"| C[Chunker]
    C -->|"chunk + metadata (doc_type, allowed_role)"| D1[EmbeddingService]
    D1 -->|"vector + payload"| V1[VectorDBConnector]
  end

  subgraph Store["Tầng lưu trữ (mạng nội bộ)"]
    E[("Qdrant: VectorStore + metadata allowed_role")]
    PG[("PostgreSQL: người dùng, vai trò, audit_log")]
  end

  subgraph Query["Luồng truy vấn (Query)"]
    U[Bác sĩ] -->|"câu hỏi + JWT (HTTPS/REST)"| W[WebUIController]
    W -->|"POST /rag/query (HTTPS/REST)"| G[APIGateway]
    G -->|"kiểm tra đầu vào, chuyển tiếp (HTTP/REST nội bộ)"| Q[QueryOrchestrator]
    Q -->|"1. xác thực JWT, lấy vai trò"| AP[AccessPolicy]
    Q -->|"2. tra cache theo (câu hỏi, vai trò)"| RC[ResponseCache]
    Q -->|"3. sinh vector câu hỏi (HTTP/REST)"| D2[EmbeddingService]
    Q -->|"4. top-k, filter allowed_role"| V2[VectorDBConnector]
    Q -->|"5. câu hỏi + đoạn truy xuất"| R[PIIRedactor]
    R -->|"6. văn bản đã che PII"| P[PromptBuilder]
    P -->|"7. prompt (HTTP/REST, stream)"| L[LLM nội bộ]
    L -->|"8. token trả lời (SSE)"| Q
    Q -->|"9. ghi sự kiện (bất đồng bộ)"| AL[AuditLogger]
  end

  V1 -->|"upsert (gRPC)"| E
  V2 -->|"search + filter (gRPC)"| E
  AP -->|"đọc vai trò (SQL)"| PG
  AL -->|"INSERT audit_log (SQL)"| PG
  Q -->|"10. trả lời + trích dẫn (SSE)"| G
```

![Sơ đồ luồng RAG](images/rag-flow.png)

#### Ghi chú đọc sơ đồ

- `EmbeddingService` và `VectorDBConnector` xuất hiện ở cả hai luồng nhưng là **cùng một thành phần** khi triển khai; vẽ hai lần để hai luồng không cắt nhau.
- Số thứ tự 1–10 trên mũi tên của luồng truy vấn là thứ tự gọi.
- `APIGateway` (Lab 3) là điểm vào duy nhất của backend và là nơi kiểm tra đầu vào (độ dài, ký tự điều khiển, mẫu injection đã biết) phục vụ DR-07.
- `AccessPolicy` chạy phía máy chủ và lấy vai trò từ PostgreSQL theo danh tính trong JWT.
- `PIIRedactor` đứng trước `PromptBuilder`, nên mọi thứ tới LLM đều đã được che PII.

### 3.2 Sequence Diagram — "Bác sĩ đặt câu hỏi, hệ thống truy xuất có lọc quyền và trả lời có trích dẫn"

Mã nguồn: [`diagrams/rag-sequence.mmd`](diagrams/rag-sequence.mmd)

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

![Sequence Diagram truy vấn RAG](images/rag-sequence.png)

**Quy ước:** mũi tên liền `->>` là lời gọi đồng bộ; mũi tên đứt `-->>` là thông điệp trả về; mũi tên `-)` là thông điệp bất đồng bộ (ghi audit không chặn luồng trả lời). Khối `alt` có nhánh xử lý khi không tìm thấy tài liệu phù hợp: không gọi LLM, để tránh mô hình tự bịa câu trả lời không có nguồn.

### 3.3 Danh sách lỗi đã phát hiện và sửa

#### A. Hoàn thiện khung sơ đồ của đề bài (các `TODO`)

| # | Thiếu trong khung của đề | Đã bổ sung |
| --- | --- | --- |
| A1 | `%% TODO: bổ sung PIIRedactor, AccessPolicy, AuditLogger, ResponseCache` | Thêm đủ bốn thành phần vào luồng truy vấn |
| A2 | `%% TODO: ghi nhãn giao thức trên các mũi tên` — các mũi tên `A→B`, `B→C`, `C→D`, `D→E`, `U→Q`, `Q→D2`, `Q→P`, `P→L`, `L→Q` chưa có nhãn | Mọi mũi tên có nhãn hành động và/hoặc giao thức (HTTPS/REST, gRPC, SQL, SSE) |
| A3 | `Q` và `D` nối thẳng vào kho vector | Thêm `VectorDBConnector` (Persistence Layer của Lab 2); chỉ thành phần này nối tới Qdrant |
| A4 | Kho vector ghi chung "VectorStore" | Ghi rõ "Qdrant" theo ADR-0001; thêm PostgreSQL cho vai trò và audit log |

#### B. Lỗi trong bản sơ đồ đầu tiên do AI sinh, phát hiện khi rà soát theo bốn tiêu chí của đề

| # | Tiêu chí | Lỗi trong bản AI sinh | Đã sửa thành |
| --- | --- | --- | --- |
| B1 | Tên nhất quán với Lab 2–3 | `WebUIController` gọi thẳng `QueryOrchestrator`, bỏ qua `APIGateway` đã có ở C&C View của Lab 3 | Thêm `APIGateway` giữa hai thành phần, ở cả sơ đồ luồng và Sequence Diagram |
| B2 | Thành phần bảo mật | Driver DR-07 (chống injection qua câu hỏi) không có thành phần nào chịu trách nhiệm trên sơ đồ | Gán việc kiểm tra đầu vào cho `APIGateway`, ghi trên nhãn mũi tên. Không thêm thành phần mới để tránh phần tử thừa |
| B3 | Hiển thị rõ ràng | AI vẽ hai đường nét đứt nối các nút trùng tên (`EmbeddingService`, `VectorDBConnector`) giữa hai luồng, làm sơ đồ rối và dễ hiểu nhầm là luồng dữ liệu | Bỏ hai đường nét đứt, thay bằng ghi chú dưới sơ đồ |
| B4 | Sequence đầy đủ nhánh | Chỉ vẽ trường hợp cache miss; không nói điều gì xảy ra khi cache hit | Thêm ghi chú (Note) cho trường hợp cache hit |
| B5 | Sequence chính xác | Ghi chú cache hit ban đầu dẫn chiếu sai số thứ tự bước ("bỏ qua các bước 8–20") sau khi chèn thêm `APIGateway` | Viết lại ghi chú không phụ thuộc số thứ tự |

#### C. Đã kiểm tra và đạt ngay từ bản đầu

- `PIIRedactor` đứng trước `PromptBuilder` và LLM.
- Vai trò lấy từ `AccessPolicy` phía máy chủ; không có mũi tên nào mang vai trò do client khai báo.
- Sequence Diagram dùng `->>` cho lời gọi, `-->>` cho trả về, `-)` cho thông điệp bất đồng bộ; có khối `alt` cho trường hợp không tìm thấy tài liệu.
- Không có thành phần nào ngoài danh sách của đề, Lab 2–3 và các ADR.
- Hai sơ đồ hiển thị được bằng Mermaid CLI 11.16 (ảnh trong `images/`).

---

## 4. Nhiệm vụ 4 — ADR

| ADR | Điểm quyết định | Quyết định |
| --- | --- | --- |
| [ADR-0001](../adr/0001-chon-vector-store.md) | D1 – Kho lưu trữ vector | Qdrant tự triển khai trong mạng nội bộ |
| [ADR-0002](../adr/0002-co-che-phan-quyen-truy-xuat.md) | D3 – Cơ chế phân quyền truy xuất | Pre-filter theo `allowed_role`, vai trò do `AccessPolicy` phía máy chủ xác định |

Cả hai ADR theo mẫu Michael Nygard (Status, Context, Decision, Alternatives Considered, Consequences), có hệ quả tiêu cực và lý do loại bỏ từng phương án thay thế.

---

## 5. Mở rộng tùy chọn — Kiểm chứng khái niệm trên laptop

Tệp [`rag_poc.py`](rag_poc.py) chỉ dùng thư viện chuẩn của Python: 5 tài liệu mẫu (dữ liệu giả lập), Rule-Based Embedder sinh vector 5 chiều chuẩn hóa L2, hàm Cosine Similarity và lọc theo `allowed_role`.

Chạy: `python3 rag_poc.py`

```text
Câu hỏi: Liều insulin khi đường huyết cao?  | vai trò: doctor
  vector câu hỏi : [0.0, 0.894, 0.0, 0.447, 0.0]
  pre-filter     : [(0.976, 'PD-002'), (0.434, 'PD-003')]
  post-filter    : [(0.976, 'PD-002'), (0.434, 'PD-003')] (2/2 kết quả)

Câu hỏi: Bệnh nhân tăng huyết áp nên ăn thế nào?  | vai trò: patient
  vector câu hỏi : [0.894, 0.0, 0.0, 0.0, 0.447]
  pre-filter     : [(0.949, 'HD-101')]
  post-filter    : [(0.949, 'HD-101')] (1/2 kết quả)

Câu hỏi: Liều kháng sinh amoxicillin cho viêm phổi?  | vai trò: patient
  vector câu hỏi : [0.0, 0.0, 0.316, 0.949, 0.0]
  pre-filter     : [(0.316, 'HD-102')]
  post-filter    : [(0.316, 'HD-102')] (1/2 kết quả)

Với k = 1, vai trò patient, câu hỏi: Liều kháng sinh amoxicillin cho viêm phổi?
  pre-filter  : [(0.316, 'HD-102')]
  post-filter : 0 kết quả (top-1 là PD-003, bị loại sau khi truy xuất)

cos(a, 10a) = 1.0 (cùng hướng, khác độ dài)
cos(a, c)   = 0.8 (cùng độ dài, khác hướng)
```

### Nhận xét kết quả

- Câu 1 (bác sĩ): tìm đúng phác đồ tiểu đường `PD-002` với điểm 0,976.
- Câu 2 (bệnh nhân): chỉ nhận tài liệu hướng dẫn `HD-101`; phác đồ `PD-001` cùng chủ đề không xuất hiện vì đã bị lọc trước.
- Câu 3 (bệnh nhân hỏi về liều kháng sinh): phác đồ `PD-003` không được trả về. Kết quả `HD-102` có điểm thấp (0,316) — trong hệ thống thật nên đặt ngưỡng tương đồng để rơi vào nhánh "không tìm thấy" thay vì trả tài liệu ít liên quan.
- Với k = 1: post-filter trả 0 kết quả, pre-filter vẫn có kết quả → đúng với giải thích ở mục 2.6.

**Vì sao Cosine Similarity so sánh hướng chứ không phải độ dài.** Công thức là `cos(a, b) = (a · b) / (|a| × |b|)`. Tích vô hướng ở tử số đã được chia cho độ dài của cả hai vector, nên nếu nhân một vector với một hằng số dương thì tử và mẫu cùng tăng theo đúng hằng số đó và kết quả không đổi. Script kiểm tra điều này: `cos(a, 10a) = 1,0` dù hai vector dài gấp mười lần nhau, trong khi `cos(a, c) = 0,8` với hai vector cùng độ dài nhưng khác hướng. Trong RAG, điều này có nghĩa là một tài liệu dài nhắc từ khóa nhiều lần không tự động "gần" câu hỏi hơn một tài liệu ngắn có cùng tỉ lệ chủ đề; cái được so sánh là *tỉ lệ giữa các chiều*, tức nội dung nói về cái gì. Khi các vector đã chuẩn hóa L2 (độ dài bằng 1) thì Cosine chính là tích vô hướng.

**Lỗi đã sửa trong script do AI viết:** bản đầu đếm từ khóa bằng `str.count`, nên `"ăn"` khớp cả trong `"tăng"` và `"ho"` khớp cả trong `"cho"`, làm lệch vector. Đã đổi sang tách từ rồi so khớp theo từ nguyên vẹn (hàm `count_phrase`).

---

## 6. Đối chiếu sản phẩm bàn giao

| Yêu cầu của đề | Vị trí |
| --- | --- |
| Bảng Architectural Drivers có cột Nguồn (≥ 8 dòng; có TTFT, phân quyền theo vai trò, thay embedding, dữ liệu không rời mạng) | Mục 1.2 — 12 dòng; DR-04, DR-03, DR-06, DR-05 |
| Bảng so sánh 3 điểm quyết định kèm kết quả kiểm chứng | Mục 2.1–2.4 |
| Sơ đồ luồng RAG và Sequence Diagram (mã Mermaid và ảnh) | Mục 3.1, 3.2; `diagrams/`, `images/` |
| Danh sách lỗi đã phát hiện và sửa trong sơ đồ AI sinh | Mục 3.3 |
| `adr/0001-chon-vector-store.md`, `adr/0002-co-che-phan-quyen-truy-xuat.md` | Thư mục `adr/` |
| `AI_LOG.md` ≥ 5 mục cho Lab 4 | `AI_LOG.md` |
