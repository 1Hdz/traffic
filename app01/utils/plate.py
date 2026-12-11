# -*- coding: utf-8 -*-
"""车牌识别封装：hyperlpr3，CPU 推理，模型只加载一次。"""
import os
import time

# 修正 hyperlpr3 在 Windows 下使用 HOMEPATH（不含盘符）导致路径随当前盘符变化的问题：
# 导入前临时把 HOMEPATH 指向绝对的用户目录，导入后立即恢复。
_ABS_HOME = os.environ.get("USERPROFILE") or (
    os.environ.get("HOMEDRIVE", "") + os.environ.get("HOMEPATH", "")
)
_ORIG_HOMEPATH = os.environ.get("HOMEPATH", "")
os.environ["HOMEPATH"] = _ABS_HOME

import cv2
import numpy as np
import hyperlpr3 as lpr3

os.environ["HOMEPATH"] = _ORIG_HOMEPATH

_catcher = None


def get_catcher():
    """全局单例识别器，避免每次请求重复加载 ONNX 模型。"""
    global _catcher
    if _catcher is None:
        _catcher = lpr3.LicensePlateCatcher(detect_level=lpr3.DETECT_LEVEL_LOW)
    return _catcher


def recognize_array(image):
    """对 BGR numpy 图像识别，返回结构化结果。"""
    start = time.time()
    try:
        results = get_catcher()(image)
    except Exception as exc:  # 识别异常不抛 500
        return {
            "found": False, "plate_no": "", "confidence": 0,
            "box": [], "elapsed_ms": 0, "error": f"识别异常: {exc}",
        }
    elapsed = round((time.time() - start) * 1000, 1)
    if not results:
        return {
            "found": False, "plate_no": "", "confidence": 0,
            "box": [], "elapsed_ms": elapsed,
        }
    # 多块车牌时取识别置信度最高的一块
    code, conf, plate_type, box = max(results, key=lambda item: item[1])
    return {
        "found": True,
        "plate_no": code,
        "confidence": round(float(conf), 4),
        "plate_type": int(plate_type),
        "box": [int(v) for v in box],
        "elapsed_ms": elapsed,
    }


def recognize_bytes(file_bytes):
    """对上传的图片字节进行识别。"""
    arr = np.frombuffer(file_bytes, np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        return {
            "found": False, "plate_no": "", "confidence": 0,
            "box": [], "elapsed_ms": 0, "error": "图片解码失败",
        }
    return recognize_array(image)
