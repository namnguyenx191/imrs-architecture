# imrs-architecture — Hồ sơ kiến trúc IMRS

Repository của nhóm cho các Lab 1–7 môn **CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)**, hệ thống *Intelligent Medical Record System (IMRS)*.

Nhóm: Nguyễn Nam, Nguyễn Hữu Phước, Lê Đình Gia Bảo, Nguyễn Văn Nhật Huy, Nguyễn Hoàng Thắng.

## Đọc từ đâu

| Muốn xem | Tệp |
| --- | --- |
| Báo cáo đầy đủ Lab 1–7 bằng tiếng Anh | [`docs/REPORT_EN.md`](docs/REPORT_EN.md) |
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
│   ├── REPORT_EN.md           # báo cáo đầy đủ Lab 1–7 bằng tiếng Anh (sinh từ docs/report-en/)
│   ├── report-en/             # các chương nguồn của REPORT_EN.md
│   ├── src/SAD.src.md         # bản nguồn của SAD
│   ├── images/                # ảnh render của sơ đồ PlantUML (Lab 2, 3, 5)
│   ├── scripts/               # build_sad.js, build_report.js, ks_drift.js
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
npx --yes markdownlint-cli2@0.24.2 "**/*.md"
```

## Minh chứng workflow thất bại / thành công

Pull Request minh chứng: [#1 — ADR-0006 thiếu mục Consequences](https://github.com/namnguyenx191/imrs-architecture/pull/1).

| Lần chạy | Kết quả | Ảnh |
| --- | --- | --- |
| [Run #3](https://github.com/namnguyenx191/imrs-architecture/actions/runs/48222001457) — commit thêm ADR-0006 thiếu `## Consequences` | **Thất bại** ở bước "Kiểm tra cấu trúc ADR": `Thiếu mục ## Consequences` | [ci-fail](docs/images/evidence/ci-fail-adr-thieu-consequences.jpg) |
| [Run #4](https://github.com/namnguyenx191/imrs-architecture/actions/runs/48222132177) — commit bổ sung Consequences trên cùng nhánh | **Thành công** | [ci-pass](docs/images/evidence/ci-pass-adr-sua-consequences.jpg) |

![Workflow thất bại](docs/images/evidence/ci-fail-adr-thieu-consequences.jpg)

![Workflow thành công](docs/images/evidence/ci-pass-adr-sua-consequences.jpg)

Ghi chú: lần push đầu tiên lên `main` cũng báo đỏ vì workflow mẫu gọi bản markdownlint-cli2 mới nhất (0.24.2) có thêm quy tắc MD060; nhóm đã sửa 111 dòng phân cách bảng và ghim phiên bản trong workflow (xem `AI_LOG.md`, mục Lab 7). Pull Request #1 để mở; merge vào `main` khi nhóm muốn đưa ADR-0006 vào bộ ADR chính thức.
