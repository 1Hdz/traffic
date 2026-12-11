# -*- coding: utf-8 -*-
"""添加演示数据：车辆、月卡、近 7 天停车记录、今日在场/付费/免费、异常台账。
可重复执行（先清理本脚本产生的演示数据再重建）。"""
import datetime as dt
from decimal import Decimal

from django.contrib.auth.models import User

from app01.models import (
    Vehicle, MonthlyCard, ParkingRecord, Anomaly, BillingRule,
    RecordStatus, SourceType, CardStatus, HandleStatus, AnomalyType,
)
from app01.utils.billing import calculate_fee

# 车牌、车主、手机、车型
VEHICLES = [
    ("川A12345", "张伟", "13800001111", "fuel"),
    ("川A23456", "李娜", "13800002222", "new_energy"),
    ("川A34567", "王强", "13800003333", "fuel"),
    ("川A45678", "赵敏", "13800004444", "new_energy"),
    ("川A56789", "陈杰", "13800005555", "fuel"),
    ("川A67890", "刘洋", "13800006666", "fuel"),
    ("川A78901", "孙丽", "13800007777", "new_energy"),
    ("川A89012", "周涛", "13800008888", "fuel"),
    ("川A90123", "吴芳", "13800009999", "fuel"),
    ("川AD12345", "郑昊", "13800010000", "new_energy"),
    ("川AD23456", "冯雪", "13800011111", "new_energy"),
    ("川A11111", "褚健", "13800012222", "other"),
]
PLATES = [item[0] for item in VEHICLES]

# 月卡：车牌、生效偏移(天)、到期偏移(天)、金额、状态
CARDS = [
    ("川A12345", -5, 25, 300, CardStatus.VALID),
    ("川A23456", -10, 20, 300, CardStatus.VALID),
    ("川A34567", -40, -5, 300, CardStatus.EXPIRED),
    ("川A45678", -3, 27, 300, CardStatus.DISABLED),
]

# 历史付费记录：(天数偏移, 入场小时, 停车分钟)
HISTORY = [
    (6, 9, 120), (6, 15, 240),
    (5, 10, 75), (5, 14, 300),
    (4, 8, 90), (4, 16, 180),
    (3, 11, 60), (3, 17, 420),
    (2, 9, 150), (2, 13, 200),
    (1, 10, 100), (1, 15, 260),
]

# 历史月卡记录：(天数偏移, 入场小时, 停车分钟, 车牌)
HISTORY_CARD = [
    (5, 9, 180, "川A12345"),
    (2, 14, 150, "川A23456"),
]

# 异常：车牌、类型、说明、是否已处理
ANOMALIES = [
    ("川A56789", AnomalyType.LOW_CONF, "[演示] 识别置信度 0.72 偏低，需人工确认", False),
    ("川A89012", AnomalyType.NO_ENTRY, "[演示] 出场时无在场记录，需人工补录入场时间", False),
    ("川A67890", AnomalyType.DUPLICATE_ENTRY, "[演示] 车辆已有在场记录，再次触发入场", True),
    ("川A78901", AnomalyType.LOT_FULL, "[演示] 车位已满，拒绝入场", True),
    ("川A90123", AnomalyType.OVERTIME, "[演示] 车辆超时未出场，已联系车主", True),
]

admin = User.objects.get(username="admin")
rule = BillingRule.get_rule()
now = dt.datetime.now()
today = now.replace(hour=0, minute=0, second=0, microsecond=0)

# ===== 清理旧演示数据，保证可重复执行 =====
ParkingRecord.objects.filter(plate_no__in=PLATES).delete()
MonthlyCard.objects.filter(vehicle__plate_no__in=PLATES).delete()
Anomaly.objects.filter(description__startswith="[演示]").delete()

# ===== 1. 车辆档案 =====
for plate, owner, phone, vtype in VEHICLES:
    Vehicle.objects.update_or_create(
        plate_no=plate,
        defaults={"owner": owner, "phone": phone, "vehicle_type": vtype},
    )

# ===== 2. 月卡 =====
for plate, start_off, end_off, amount, status in CARDS:
    MonthlyCard.objects.create(
        vehicle=Vehicle.objects.get(plate_no=plate),
        start_date=today.date() + dt.timedelta(days=start_off),
        end_date=today.date() + dt.timedelta(days=end_off),
        amount=Decimal(amount), status=status,
    )

# ===== 3. 历史付费记录（近 6 天）=====
fuel_pool = [p for p in PLATES if p not in {"川A12345", "川A23456"}]
for idx, (day_off, hour, minutes) in enumerate(HISTORY):
    entry = today - dt.timedelta(days=day_off) + dt.timedelta(hours=hour)
    exit_ = entry + dt.timedelta(minutes=minutes)
    amount, detail = calculate_fee(entry, exit_, rule)
    ParkingRecord.objects.create(
        plate_no=fuel_pool[idx % len(fuel_pool)],
        vehicle=Vehicle.objects.get(plate_no=fuel_pool[idx % len(fuel_pool)]),
        entry_time=entry, exit_time=exit_, duration_minutes=minutes,
        amount=amount, billing_detail=detail, status=RecordStatus.PAID,
        source=SourceType.AUTO, operator=admin,
    )

# ===== 4. 历史月卡记录 =====
for day_off, hour, minutes, plate in HISTORY_CARD:
    entry = today - dt.timedelta(days=day_off) + dt.timedelta(hours=hour)
    exit_ = entry + dt.timedelta(minutes=minutes)
    ParkingRecord.objects.create(
        plate_no=plate, vehicle=Vehicle.objects.get(plate_no=plate),
        entry_time=entry, exit_time=exit_, duration_minutes=minutes,
        amount=Decimal("0.00"),
        billing_detail="月卡车辆（有效期内），出场免收停车费。",
        status=RecordStatus.MONTHLY, source=SourceType.AUTO, operator=admin,
    )

# ===== 5. 今日在场记录（3 条，未出场）=====
for plate, off_min in [("川A34567", 180), ("川A67890", 120), ("川AD12345", 60)]:
    ParkingRecord.objects.create(
        plate_no=plate, vehicle=Vehicle.objects.get(plate_no=plate),
        entry_time=now - dt.timedelta(minutes=off_min),
        status=RecordStatus.IN, source=SourceType.AUTO, operator=admin,
    )

# ===== 6. 今日已付费记录（2 条）=====
for plate, entry_min, exit_min in [("川A56789", 300, 90), ("川A78901", 240, 60)]:
    entry = now - dt.timedelta(minutes=entry_min)
    exit_ = now - dt.timedelta(minutes=exit_min)
    if entry >= today:
        amount, detail = calculate_fee(entry, exit_, rule)
        ParkingRecord.objects.create(
            plate_no=plate, vehicle=Vehicle.objects.get(plate_no=plate),
            entry_time=entry, exit_time=exit_,
            duration_minutes=int((exit_ - entry).total_seconds() // 60),
            amount=amount, billing_detail=detail, status=RecordStatus.PAID,
            source=SourceType.AUTO, operator=admin,
        )

# ===== 7. 今日免费记录（1 条，10 分钟）=====
free_entry = now - dt.timedelta(minutes=30)
free_exit = now - dt.timedelta(minutes=20)
ParkingRecord.objects.create(
    plate_no="川A90123", vehicle=Vehicle.objects.get(plate_no="川A90123"),
    entry_time=free_entry, exit_time=free_exit, duration_minutes=10,
    amount=Decimal("0.00"),
    billing_detail="停车 10 分钟，未超过免费时长 15 分钟，免收停车费。",
    status=RecordStatus.FREE, source=SourceType.AUTO, operator=admin,
)

# ===== 8. 今日月卡出场（1 条）=====
mc_entry = now - dt.timedelta(minutes=200)
mc_exit = now - dt.timedelta(minutes=110)
ParkingRecord.objects.create(
    plate_no="川A12345", vehicle=Vehicle.objects.get(plate_no="川A12345"),
    entry_time=mc_entry, exit_time=mc_exit, duration_minutes=90,
    amount=Decimal("0.00"),
    billing_detail="月卡车辆（有效期内），出场免收停车费。",
    status=RecordStatus.MONTHLY, source=SourceType.AUTO, operator=admin,
)

# ===== 9. 异常台账 =====
for plate, atype, desc, handled in ANOMALIES:
    anomaly = Anomaly.objects.create(
        plate_no=plate, anomaly_type=atype, description=desc,
        handle_status=HandleStatus.HANDLED if handled else HandleStatus.PENDING,
    )
    if handled:
        anomaly.handler = admin
        anomaly.handle_time = now - dt.timedelta(hours=2)
        anomaly.save()

print("演示数据添加完成：")
print("车辆总数:", Vehicle.objects.count())
print("月卡总数:", MonthlyCard.objects.count())
print("停车记录:", ParkingRecord.objects.count())
print("异常总数:", Anomaly.objects.count())
