# -*- coding: utf-8 -*-
"""登录图片验证码，PIL 生成。"""
import io
import random
import string

from PIL import Image, ImageDraw, ImageFont


def generate_captcha(width=130, height=42):
    """返回 (验证码文本, PNG 字节)。"""
    code = "".join(
        random.choice(string.ascii_uppercase + string.digits) for _ in range(4)
    )
    image = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except OSError:
        font = ImageFont.load_default()

    # 干扰线
    for _ in range(5):
        points = [
            (random.randint(0, width), random.randint(0, height))
            for _ in range(2)
        ]
        draw.line(
            points,
            fill=(
                random.randint(60, 180),
                random.randint(60, 180),
                random.randint(60, 180),
            ),
            width=1,
        )
    # 干扰点
    for _ in range(40):
        draw.point(
            (random.randint(0, width), random.randint(0, height)),
            fill=(random.randint(0, 120), random.randint(0, 120), random.randint(0, 120)),
        )

    # 文本，逐字符轻微错位
    x = 18
    for ch in code:
        draw.text(
            (x, random.randint(4, 8)),
            ch,
            font=font,
            fill=(random.randint(0, 60), random.randint(0, 60), random.randint(80, 160)),
        )
        x += 26

    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return code, buffer.getvalue()
