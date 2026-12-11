# -*- coding: utf-8 -*-
"""真实车牌图片识别测试。"""
from app01.utils.plate import recognize_bytes

cases = [
    ("scripts/test_chuan.jpg", "川ABOR36"),
    ("scripts/test_lu.jpg", "鲁A88888"),
]
for path, expect in cases:
    with open(path, "rb") as f:
        r = recognize_bytes(f.read())
    hit = r.get("plate_no") == expect
    print(("[OK] " if hit else "[CHECK] ") + path
          + " -> 识别=" + str(r.get("plate_no"))
          + "，置信度=" + str(r.get("confidence"))
          + "，耗时=" + str(r.get("elapsed_ms")) + "ms"
          + "，期望=" + expect)
