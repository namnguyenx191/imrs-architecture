"""Trinh chay trong sandbox: thuc thi /work/job/main.py voi gioi han thoi gian CPU.

Lop gioi han thu hai ben trong container (lop thu nhat la `timeout` va cac co cua docker run).
"""
import resource
import runpy
import sys

CPU_SECONDS = 5                      # gioi han thoi gian CPU cua ma duoc chay
resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))        # so tep mo toi da
resource.setrlimit(resource.RLIMIT_FSIZE, (1_000_000, 1_000_000))  # tep ghi ra toi da 1 MB

try:
    runpy.run_path("/work/job/main.py", run_name="__main__")
except SystemExit:
    raise
except BaseException as exc:         # in loi gon, khong lo duong dan noi bo
    print(f"SANDBOX_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
    sys.exit(1)
