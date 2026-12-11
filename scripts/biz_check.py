# -*- coding: utf-8 -*-
"""业务链路验证：入场/幂等/免费出场/无入场异常/月卡免费。"""
import io
import json
from datetime import date, timedelta

from django.test import Client
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from app01.models import Vehicle, MonthlyCard, ParkingRecord, Anomaly

# 清理上一次的测试数据
ParkingRecord.objects.filter(plate_no__startswith="川T9").delete()
Anomaly.objects.filter(plate_no__startswith="川T9").delete()
Vehicle.objects.filter(plate_no__startswith="川T9").delete()


def make_image():
    buf = io.BytesIO()
    Image.new("RGB", (320, 240), (90, 90, 90)).save(buf, "JPEG")
    return SimpleUploadedFile("cap.jpg", buf.getvalue(), content_type="image/jpeg")


client = Client()
client.force_login(User.objects.get(username="admin"))
results = []


def check(name, cond, extra=""):
    results.append(cond)
    print(("[OK] " if cond else "[FAIL] ") + name + ("  " + extra if extra else ""))


# 1. 普通车辆人工入场
r = json.loads(client.post("/gate/entry/", {"image": make_image(), "plate_no": "川T9001"}).content)
check("普通车辆入场", r["status"] and r["data"]["action"] == "entry")

# 2. 60 秒内重复入场 -> 幂等
r = json.loads(client.post("/gate/entry/", {"image": make_image(), "plate_no": "川T9001"}).content)
check("重复入场幂等", r["status"] and r["data"]["action"] == "idempotent")

# 3. 立即出场，时长 0 分钟 -> 免费
r = json.loads(client.post("/gate/exit/", {"image": make_image(), "plate_no": "川T9001"}).content)
check("短时出场免费", r["status"] and r["data"]["amount"] == 0
      and r["data"]["status"] == "free", "金额=%s" % r["data"]["amount"])

# 4. 无入场记录直接出场（不补录）-> 失败并记异常
r = json.loads(client.post("/gate/exit/", {"image": make_image(), "plate_no": "川T9002"}).content)
anom = Anomaly.objects.filter(plate_no="川T9002", anomaly_type="no_entry").exists()
check("无入场异常", (not r["status"]) and anom)

# 5. 月卡车辆入场再出场 -> 月卡免费
v = Vehicle.objects.create(plate_no="川T9003", owner="月卡测试")
MonthlyCard.objects.create(
    vehicle=v, start_date=date.today() - timedelta(days=1),
    end_date=date.today() + timedelta(days=30), amount=200,
)
client.post("/gate/entry/", {"image": make_image(), "plate_no": "川T9003"})
r = json.loads(client.post("/gate/exit/", {"image": make_image(), "plate_no": "川T9003"}).content)
check("月卡车辆免费", r["status"] and r["data"]["amount"] == 0
      and r["data"]["status"] == "monthly")

print("业务验证：", "全部通过" if all(results) else "存在失败项")
