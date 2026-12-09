#!/usr/bin/env bash
# Lenh chay mau cho CodeExecutionTool. Moi lan chay ma = mot container moi, dung xong xoa.
# Cach dung: ./run_sandbox.sh /duong/dan/thu-muc-job     (thu muc chua main.py va du lieu dau vao)
set -euo pipefail
JOB_DIR="$(realpath "$1")"

timeout --signal=KILL 15s \
docker run --rm \
  --user 10001:10001 \
  --network none \
  --memory=256m --memory-swap=256m \
  --cpus=0.5 \
  --pids-limit=64 \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=16m \
  --cap-drop=ALL \
  --security-opt no-new-privileges \
  --mount type=bind,source="${JOB_DIR}",target=/work/job,readonly \
  imrs-code-sandbox:1.0
