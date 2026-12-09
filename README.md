# imrs-architecture — Hồ sơ kiến trúc IMRS

Repository của nhóm cho các Lab 1–7 môn **CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)**, hệ thống *Intelligent Medical Record System (IMRS)*.

Nhóm: Nguyễn Nam, Nguyễn Hữu Phước, Lê Đình Gia Bảo, Nguyễn Văn Nhật Huy, Nguyễn Hoàng Thắng.

## Đọc từ đâu

| Muốn xem | Tệp |
| --- | --- |
| Hồ sơ kiến trúc đầy đủ (arc42, 12 mục, ma trận truy vết, Executive Summary, LLMOps) | [`docs/SAD.md`](docs/SAD.md) |
| Quyết định kiến trúc | [`adr/`](adr/) — ADR-0001 đến ADR-0005 |
| Nhật ký sử dụng AI Lab 4–7 | [`AI_LOG.md`](AI_LOG.md) |
| Bài phản tư 1 trang | [`docs/REFLECTION.md`](docs/REFLECTION.md) |
| AI review và peer review | [`docs/AI_REVIEW.md`](docs/AI_REVIEW.md), [`docs/PEER_REVIEW.md`](docs/PEER_REVIEW.md) |

## Cấu trúc

```text
imrs-architecture/
├── README.md
├── AI_LOG.md                  # nhật ký AI Lab 4–7
├── context-pack.md            # gói ngữ cảnh dùng để prompt
├── adr/                       # ADR-0001 … ADR-0005
├── lab1/ … lab6/              # sản phẩm từng Lab (báo cáo, sơ đồ, script)
├── docs/
│   ├── SAD.md                 # hồ sơ kiến trúc (được sinh từ docs/src/SAD.src.md)
│   ├── src/SAD.src.md         # bản nguồn của SAD
│   ├── images/                # ảnh render của sơ đồ PlantUML (Lab 2, 3, 5)
│   ├── scripts/               # build_sad.js, ks_drift.js
│   ├── REFLECTION.md, AI_REVIEW.md, PEER_REVIEW.md
├── .markdownlint.jsonc
└── .github/workflows/docs-check.yml
```

## Docs-as-code

Mỗi lần push lên `main` hoặc mở Pull Request, workflow `Docs Quality Check` chạy ba bước: lint Markdown, kiểm tra mỗi ADR có đủ mục Status / Context / Decision / Consequences, quét chuỗi giống API key.

Sơ đồ Mermaid trong `docs/SAD.md` được chép từ tệp nguồn của từng Lab để luôn khớp với sơ đồ gốc. Sau khi sửa `docs/src/SAD.src.md` hoặc một tệp `.mmd`, sinh lại SAD:

```bash
node docs/scripts/build_sad.js docs/src/SAD.src.md docs/SAD.md
```

Chạy kiểm tra giống workflow trên máy:

```bash
npx --yes markdownlint-cli2 "**/*.md"
```

## Minh chứng workflow thất bại / thành công

Hai nhánh đã chuẩn bị sẵn:

- `demo/adr-thieu-consequences`: thêm ADR-0006 **thiếu** mục Consequences → bước "Kiểm tra cấu trúc ADR" báo lỗi (đỏ).
- `demo/adr-sua-consequences`: cùng nhánh trên cộng một commit bổ sung Consequences → workflow xanh.

Trình tự trên GitHub: đẩy `main`; đẩy `demo/adr-thieu-consequences` và mở Pull Request vào `main` → chụp ảnh đỏ; sau đó đẩy commit sửa lên cùng nhánh (`git push origin demo/adr-sua-consequences:demo/adr-thieu-consequences`) → chụp ảnh xanh.
