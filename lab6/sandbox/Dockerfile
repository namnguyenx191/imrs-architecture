# Sandbox cho CodeExecutionTool (Lab 6) - cau hinh mau o muc thiet ke.
# Image chi chua Python va vai thu vien phan tich; khong co shell tool, khong co pip luc chay.
FROM python:3.12-slim

# Cai san thu vien can cho phan tich chi so xet nghiem TRONG LUC BUILD,
# vi luc chay container khong co mang (--network none) nen khong the pip install.
RUN pip install --no-cache-dir numpy==2.1.3 pandas==2.2.3

# Tao nguoi dung khong co quyen root, khong co thu muc home ghi duoc, khong co shell dang nhap.
RUN groupadd --gid 10001 sandbox \
 && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin sandbox

WORKDIR /work
# Trinh chay nho: doc ma tu /work/job/main.py, chay voi gioi han thoi gian phia trong.
COPY runner.py /opt/runner.py

# Tu day moi lenh chay bang tai khoan sandbox (chong leo thang dac quyen neu ma doc thoat ra).
USER sandbox

ENTRYPOINT ["python", "-I", "/opt/runner.py"]
