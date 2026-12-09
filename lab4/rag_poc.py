#!/usr/bin/env python3
"""Lab 4 - Mo rong tuy chon: kiem chung khai niem RAG tren laptop.

Chi dung thu vien chuan cua Python (khong can pip install).
- 5 tai lieu mau (du lieu gia lap, khong co du lieu benh nhan that)
- Rule-Based Embedder: vector dac trung 5 chieu, chuan hoa L2
- Cosine Similarity + loc theo allowed_role (pre-filter)

Chay:  python3 rag_poc.py
"""
import math
import re

# Moi chieu cua vector ung voi mot chu de; gia tri = so tu khoa cua chu de xuat hien.
FEATURES = [
    ("tim_mach",   ["huyết áp", "tim", "mạch", "tăng huyết áp"]),
    ("tieu_duong", ["đường huyết", "tiểu đường", "insulin", "hba1c"]),
    ("ho_hap",     ["phổi", "hen", "ho", "khó thở"]),
    ("khang_sinh", ["kháng sinh", "nhiễm khuẩn", "amoxicillin", "liều"]),
    ("dinh_duong", ["ăn", "chế độ ăn", "muối", "dinh dưỡng"]),
]

DOCUMENTS = [
    {"id": "PD-001", "allowed_role": ["doctor"],
     "text": "Phác đồ điều trị tăng huyết áp: đánh giá nguy cơ tim mạch, chọn thuốc hạ huyết áp."},
    {"id": "PD-002", "allowed_role": ["doctor"],
     "text": "Phác đồ tiểu đường típ 2: mục tiêu HbA1c, chỉnh liều insulin theo đường huyết."},
    {"id": "PD-003", "allowed_role": ["doctor"],
     "text": "Phác đồ kháng sinh cho nhiễm khuẩn hô hấp: amoxicillin, liều theo cân nặng, viêm phổi."},
    {"id": "HD-101", "allowed_role": ["doctor", "patient"],
     "text": "Hướng dẫn bệnh nhân tăng huyết áp: chế độ ăn giảm muối, theo dõi huyết áp tại nhà."},
    {"id": "HD-102", "allowed_role": ["doctor", "patient"],
     "text": "Hướng dẫn bệnh nhân hen: cách dùng bình xịt khi khó thở, ho về đêm."},
]


def l2_normalize(vec):
    """Chia vector cho do dai (chuan L2) de vector co do dai bang 1."""
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec] if norm > 0 else vec


def count_phrase(tokens, phrase):
    """Dem so lan cum tu xuat hien theo TU nguyen ven (khong khop chuoi con:
    'ho' khong duoc khop voi 'cho', 'ăn' khong duoc khop voi 'tăng')."""
    words = phrase.split()
    n = len(words)
    return sum(1 for i in range(len(tokens) - n + 1) if tokens[i:i + n] == words)


def embed(text):
    """Rule-Based Embedder: dem tu khoa cua tung chu de -> vector 5 chieu -> chuan hoa L2."""
    tokens = re.findall(r"\w+", text.lower())
    raw = [float(sum(count_phrase(tokens, kw) for kw in keywords)) for _, keywords in FEATURES]
    return l2_normalize(raw)


def cosine_similarity(a, b):
    """cos(a, b) = (a . b) / (|a| * |b|). Chi phu thuoc goc giua hai vector."""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na > 0 and nb > 0 else 0.0


# "Ingestion": sinh vector cho tung tai lieu va luu kem metadata.
INDEX = [dict(doc, vector=embed(doc["text"])) for doc in DOCUMENTS]


def search(question, role, k=2, min_score=0.1):
    """Pre-filter: loai tai lieu khong duoc phep TRUOC khi xep hang, roi moi lay top-k."""
    q = embed(question)
    allowed = [d for d in INDEX if role in d["allowed_role"]]
    scored = [(cosine_similarity(q, d["vector"]), d["id"]) for d in allowed]
    scored = [s for s in scored if s[0] >= min_score]
    return sorted(scored, reverse=True)[:k]


def search_post_filter(question, role, k=2, min_score=0.1):
    """Post-filter (de so sanh): lay top-k tren TOAN BO kho roi moi loc quyen."""
    q = embed(question)
    scored = sorted(((cosine_similarity(q, d["vector"]), d) for d in INDEX),
                    key=lambda s: s[0], reverse=True)[:k]
    return [(s, d["id"]) for s, d in scored if role in d["allowed_role"] and s >= min_score]


if __name__ == "__main__":
    questions = [
        ("Liều insulin khi đường huyết cao?", "doctor"),
        ("Bệnh nhân tăng huyết áp nên ăn thế nào?", "patient"),
        ("Liều kháng sinh amoxicillin cho viêm phổi?", "patient"),
    ]
    for question, role in questions:
        print(f"\nCâu hỏi: {question}  | vai trò: {role}")
        print("  vector câu hỏi :", [round(x, 3) for x in embed(question)])
        pre = search(question, role)
        post = search_post_filter(question, role)
        print("  pre-filter     :", [(round(s, 3), i) for s, i in pre] or "KHÔNG TÌM THẤY")
        print("  post-filter    :", [(round(s, 3), i) for s, i in post] or "KHÔNG TÌM THẤY",
              f"({len(post)}/2 kết quả)")

    # Minh hoa: post-filter co the tra ve IT HON k ket qua.
    q, role = "Liều kháng sinh amoxicillin cho viêm phổi?", "patient"
    print("\nVới k = 1, vai trò patient, câu hỏi:", q)
    print("  pre-filter  :", [(round(s, 3), i) for s, i in search(q, role, k=1)])
    print("  post-filter :", search_post_filter(q, role, k=1) or "0 kết quả (top-1 là PD-003, bị loại sau khi truy xuất)")

    # Cosine so sanh HUONG chu khong phai DO DAI: nhan vector voi 10 thi cosine khong doi.
    a = [1.0, 2.0, 0.0, 0.0, 0.0]
    b = [10.0, 20.0, 0.0, 0.0, 0.0]
    c = [2.0, 1.0, 0.0, 0.0, 0.0]
    print("\ncos(a, 10a) =", round(cosine_similarity(a, b), 6), "(cùng hướng, khác độ dài)")
    print("cos(a, c)   =", round(cosine_similarity(a, c), 6), "(cùng độ dài, khác hướng)")
