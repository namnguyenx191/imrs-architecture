# ADR-0006: Quản lý phiên bản mô hình, prompt và chỉ mục RAG

## Status

Proposed (2026-12-09)

## Context

Khung nhìn LLMOps (mục 8.2 của `docs/SAD.md`) đòi hỏi mọi thay đổi mô hình, prompt và chỉ mục RAG đều có phiên bản, đánh giá được bằng golden set và rollback được. Máy chủ không có đường ra Internet (TC-2), nên không thể tải lại phiên bản cũ khi cần rollback.

## Decision

- Mô hình: Model Registry kiểu MLflow, alias `production` và `canary` trỏ tới phiên bản cụ thể; giữ sẵn phiên bản liền trước trên đĩa máy chủ.
- Prompt: thư mục `prompts/` version bằng Git, đổi qua Pull Request có người duyệt, gắn tag `prompt-vX.Y`.
- Chỉ mục RAG: mỗi lần nạp lại tạo collection Qdrant mới có hậu tố phiên bản; alias trỏ tới collection đang dùng.
- Rollback = trỏ alias về phiên bản trước; mọi lần đổi alias ghi vào audit log.
