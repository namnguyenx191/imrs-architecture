# ADR-0001: Chọn kho lưu trữ vector cho phân hệ RAG

## Status

Accepted (2026-11-14)

## Context

Phân hệ "Trợ lý tra cứu phác đồ" cần một kho lưu vector nhúng của các đoạn văn bản cắt ra từ khoảng 5.000 tài liệu PDF nội bộ, kèm metadata (`doc_id`, `doc_type`, `allowed_role`, số trang) để lọc theo quyền và trích dẫn nguồn.

Các driver chi phối quyết định (xem bảng ở `lab4/LAB4_RAG_DESIGN.md`, mục 1):

- **DR-05 / TC-2 (PII):** dữ liệu không được rời mạng nội bộ bệnh viện.
- **DR-04 / ASR-1 (Performance):** bước truy xuất nằm trên đường đi của TTFT nên phải nhanh và ổn định lúc 100 kết nối đồng thời.
- **DR-03 / ASR-2 (Security):** phải lọc được theo `allowed_role` ngay trong truy vấn vector (xem ADR-0002).
- **DR-06 (Modifiability):** đổi mô hình embedding (đổi số chiều) không được kéo theo sửa `QueryOrchestrator`.
- **DR-10, DR-11 (ngân sách 15.000 USD, 4 tháng):** không mua thêm phần cứng hay giấy phép; nhóm nhỏ nên vận hành phải đơn giản.
- **DR-12:** Lab 2 đã có `VectorDBConnector` và Qdrant ở Database Layer; PostgreSQL đang chứa dữ liệu nghiệp vụ.

## Decision

Dùng **Qdrant tự triển khai trong mạng nội bộ bệnh viện** (một node, chạy trên máy chủ ứng dụng hoặc máy chủ CSDL sẵn có) làm kho vector của phân hệ RAG.

Phạm vi áp dụng:

- Một collection `guideline_chunks`, độ đo Cosine.
- Tạo payload index kiểu `keyword` cho trường `allowed_role` **trước khi nạp dữ liệu**, vì Qdrant chỉ dựng các cạnh phục vụ lọc cho trường đã được index tại thời điểm dựng đồ thị HNSW.
- Chỉ `VectorDBConnector` được nói chuyện với Qdrant (gRPC). Các thành phần khác không biết sản phẩm cụ thể phía sau.
- PostgreSQL vẫn là nguồn sự thật cho người dùng, vai trò, danh mục tài liệu và audit log.

## Alternatives Considered

| Phương án | Lý do loại bỏ |
| --- | --- |
| **pgvector trên PostgreSQL sẵn có** | Thỏa ràng buộc PII và ít thành phần hơn, nên đây là phương án dự phòng hợp lệ. Bị loại vì: (1) với chỉ mục xấp xỉ (HNSW/IVFFlat), điều kiện `WHERE` được áp sau khi quét chỉ mục, nên truy vấn có lọc quyền có thể trả về ít hơn k dòng; muốn khắc phục phải bật iterative index scan (từ bản 0.8.0) hoặc dựng partial index/partition theo vai trò — thêm việc cấu hình và kiểm thử; (2) tải tìm kiếm vector dùng chung tài nguyên với CSDL nghiệp vụ đang phục vụ bệnh án; (3) Lab 2 đã thiết kế `VectorDBConnector` → Qdrant, đổi sang pgvector làm lệch các khung nhìn đã nộp. |
| **Dịch vụ vector DB đám mây (managed)** | **Vi phạm TC-2:** payload chứa nguyên văn đoạn tài liệu nội bộ và vector sinh từ nội dung đó phải gửi ra ngoài mạng bệnh viện. Ngoài ra phát sinh phí thuê bao hằng tháng trong ngân sách cố định và phụ thuộc đường truyền Internet trên đường đi của TTFT. Loại ngay từ vòng đầu, không xét tiếp các tiêu chí khác. |

## Consequences

### Tích cực

- Dữ liệu và vector nằm hoàn toàn trong mạng nội bộ → thỏa TC-2.
- Lọc theo `allowed_role` diễn ra ngay trong lúc duyệt đồ thị HNSW, không phải lấy thừa rồi lọc lại → phục vụ ASR-1 và ASR-2 cùng lúc.
- Tải truy vấn vector tách khỏi PostgreSQL nghiệp vụ.
- Nhất quán với Layered View của Lab 2.

### Tiêu cực / rủi ro

- **Thêm một dịch vụ có trạng thái phải vận hành.** Nhóm phải tự lo sao lưu (snapshot), giám sát, nâng cấp phiên bản Qdrant. Với thời hạn 4 tháng và không có nhân sự vận hành riêng, đây là chi phí thật: nếu Qdrant hỏng mà không có snapshot thì phải chạy lại toàn bộ luồng nạp tri thức cho 5.000 PDF.
- **Hai nguồn dữ liệu phải giữ đồng bộ.** Quyền của tài liệu được lưu ở PostgreSQL (danh mục) và lặp lại trong payload của từng chunk ở Qdrant. Khi đổi quyền một tài liệu mà chỉ cập nhật một bên, hệ thống hoặc để lộ tài liệu, hoặc giấu nhầm tài liệu. Không có transaction chung giữa hai kho.
- **Một node là điểm lỗi đơn (SPOF)** của tính năng tra cứu. ASR-3 mới chỉ nói về LLM; nếu Qdrant ngừng thì tra cứu ngừng theo.
- Nhóm phải học thêm một sản phẩm mới trong lịch 4 tháng.

### Việc cần làm tiếp theo

1. Viết job đối soát định kỳ: so `allowed_role` trong payload với danh mục tài liệu ở PostgreSQL, báo động khi lệch.
2. Lập lịch snapshot Qdrant hằng ngày và diễn tập khôi phục một lần trước kiểm thử lâm sàng.
3. Đo số chunk thực tế sau khi chạy thử `Chunker` trên một mẫu tài liệu, từ đó ước lượng RAM cho Qdrant (hiện chưa có số đo).
4. Xem lại quyết định này nếu số đo cho thấy pgvector với iterative scan đủ nhanh — khi đó có thể bỏ bớt một dịch vụ.

## Nguồn kiểm chứng

- Qdrant — Filtering in Vector Search: <https://qdrant.tech/articles/vector-search-filtering/>
- Qdrant — Indexing (payload index): <https://qdrant.tech/documentation/indexing/>
- pgvector — Filtering và Iterative Index Scans (README): <https://github.com/pgvector/pgvector>
