# ADR-0002: Cơ chế phân quyền truy xuất tài liệu trong phân hệ RAG

## Status

Accepted (2026-11-14)

## Context

Kho tri thức có hai loại tài liệu: phác đồ chuyên môn (chỉ bác sĩ được xem) và tài liệu hướng dẫn cho bệnh nhân. Câu trả lời của LLM được ghép từ các đoạn truy xuất được, nên **một đoạn đã lọt vào prompt thì coi như đã lộ** — LLM có thể diễn đạt lại nội dung đó cho người hỏi.

Các driver liên quan:

- **DR-03 / ASR-2 (Security):** người không có thẩm quyền không được nhận nội dung ngoài quyền của mình; 0% rò rỉ.
- **DR-04 / ASR-1 (Performance):** bước lọc quyền nằm trên đường đi của TTFT.
- **DR-08 (Auditability):** mọi truy vấn phải ghi lại được ai hỏi, tài liệu nào được dùng.
- **ADR-0001:** kho vector là Qdrant, hỗ trợ lọc payload ngay trong truy vấn.

Chiến thuật bảo mật áp dụng là **Authorize Actors** (nhóm Resist Attacks trong danh mục của Bass, Clements & Kazman): chỉ tác nhân đã được xác thực và có quyền mới được truy cập dữ liệu.

## Decision

Áp dụng **lọc metadata ngay trong truy vấn vector (pre-filter)**, với vai trò do máy chủ xác định:

1. `AccessPolicy` (phía máy chủ) xác thực JWT và tra vai trò của người dùng từ PostgreSQL. **Không dùng** bất kỳ trường vai trò nào do client gửi lên trong thân yêu cầu.
2. `QueryOrchestrator` truyền vai trò đã xác thực cho `VectorDBConnector`.
3. `VectorDBConnector` **luôn** gắn điều kiện `allowed_role = <vai trò>` vào truy vấn Qdrant. Hàm tìm kiếm không có biến thể "không lọc"; thiếu vai trò thì từ chối (fail-closed).
4. Trong luồng nạp tri thức, `Chunker` gán `allowed_role` cho từng chunk theo loại tài liệu; tài liệu thiếu nhãn bị từ chối nạp.
5. `ResponseCache` dùng khóa gồm cả vai trò, để câu trả lời sinh cho bác sĩ không bị phát lại cho bệnh nhân.

## Alternatives Considered

| Phương án | Lý do loại bỏ |
| --- | --- |
| **Lọc sau khi truy xuất (post-filter)** | (1) *Bảo mật:* các đoạn ngoài quyền đã được tải về bộ nhớ của backend trước khi bị loại; chỉ cần một lỗi lập trình ở bước lọc, một dòng log debug hay một lần ghi cache là nội dung lộ ra. Ranh giới Authorize Actors nằm sau điểm dữ liệu đã rời kho. (2) *Chất lượng:* lấy top-k rồi mới loại, nên số kết quả còn lại có thể ít hơn k, thậm chí bằng 0, dù trong kho vẫn có tài liệu hợp lệ nằm ngoài top-k. (3) Muốn bù phải lấy dư (k×n), làm tăng độ trễ mà vẫn không bảo đảm đủ k. |
| **Tách collection riêng theo vai trò** | Cách ly mạnh nhất và dễ kiểm toán, nhưng: (1) tài liệu hướng dẫn bệnh nhân mà bác sĩ cũng được xem phải nhân bản sang collection của bác sĩ, hoặc bác sĩ phải truy vấn hai collection rồi trộn điểm; (2) thêm một vai trò mới (điều dưỡng, dược sĩ) là thêm một collection và sửa luồng nạp; (3) đổi quyền một tài liệu nghĩa là chuyển dữ liệu giữa các collection. Với 2 vai trò hiện tại thì làm được, nhưng đánh đổi Modifiability không xứng với lợi ích. Giữ làm phương án nâng cấp nếu kiểm toán yêu cầu cách ly vật lý. |

## Consequences

### Tích cực

- Đoạn ngoài quyền không bao giờ rời khỏi Qdrant, nên không thể rơi vào prompt, log hay cache.
- Luôn nhận đủ k kết quả hợp lệ nếu kho có đủ, không phải lấy dư.
- Thêm vai trò mới chỉ là thêm một giá trị payload, không đổi cấu trúc kho.
- Quyền được thực thi ở một điểm duy nhất (`VectorDBConnector`), dễ rà soát mã.

### Tiêu cực / rủi ro

- **An toàn phụ thuộc hoàn toàn vào nhãn lúc nạp.** Cơ chế chỉ đúng khi `allowed_role` đúng. Một phác đồ chuyên môn bị gán nhầm nhãn `patient` sẽ bị trả cho bệnh nhân mà hệ thống không báo lỗi gì — đây là kiểu lỗi im lặng. Rủi ro chuyển từ lúc truy vấn sang lúc nạp, nơi ít được kiểm thử hơn.
- **Đổi quyền tài liệu tốn công.** Phải cập nhật payload của mọi chunk thuộc tài liệu đó. Trong khoảng thời gian cập nhật dở dang, một phần tài liệu vẫn mang quyền cũ.
- **Phụ thuộc vào thứ tự triển khai.** Payload index cho `allowed_role` phải có trước khi nạp dữ liệu; nếu tạo sau, phải dựng lại chỉ mục HNSW mới có lợi ích về tốc độ lọc.
- **Chỉ có một lớp bảo vệ.** Nếu ai đó viết đường truy vấn mới đi vòng qua `VectorDBConnector`, không còn gì chặn. Tách collection sẽ cho thêm một lớp, nhưng đã bị loại ở trên.
- Lọc theo vai trò chỉ giải quyết quyền ở mức *loại tài liệu*. Nó không xử lý quyền theo *từng bệnh nhân* (bác sĩ A xem bệnh án của bệnh nhân không do mình điều trị) — phần này nằm ngoài phạm vi kho phác đồ và phải xử lý riêng khi RAG mở rộng sang bệnh án.

### Việc cần làm tiếp theo

1. Viết test tự động: với vai trò `patient`, tìm kiếm bằng nguyên văn một câu trong phác đồ chuyên môn phải trả về 0 kết quả.
2. Thêm bước duyệt nhãn (người duyệt thứ hai) cho tài liệu loại "phác đồ chuyên môn" trong luồng nạp.
3. `AuditLogger` ghi `user_id`, vai trò, danh sách `doc_id` đã dùng cho mỗi truy vấn để đối soát.
4. Rà soát mã: không thành phần nào ngoài `VectorDBConnector` được import client của Qdrant.

## Nguồn kiểm chứng

- Qdrant — Filtering in Vector Search (lọc trong lúc duyệt HNSW, yêu cầu payload index): <https://qdrant.tech/articles/vector-search-filtering/>
- pgvector README — mục Filtering (lọc sau khi quét chỉ mục xấp xỉ có thể trả về ít kết quả hơn): <https://github.com/pgvector/pgvector>
- Bass, Clements & Kazman, *Software Architecture in Practice* — Security tactics, "Authorize Actors".
