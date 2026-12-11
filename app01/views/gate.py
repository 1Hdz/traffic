# -*- coding: utf-8 -*-
"""车辆入场、出场与计费。"""
import datetime as dt
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.shortcuts import render

from app01.models import (
    Anomaly,
    AnomalyType,
    BillingRule,
    HandleStatus,
    ParkingLot,
    ParkingRecord,
    RecordStatus,
    SourceType,
    Vehicle,
)
from app01.utils.billing import calculate_fee
from app01.utils.helpers import log_operation
from app01.utils.plate import recognize_bytes
from app01.utils.response import fail, ok


def _get_or_create_vehicle(plate):
    vehicle = Vehicle.objects.filter(plate_no=plate).first()
    if vehicle is None:
        vehicle = Vehicle.objects.create(plate_no=plate, owner="待补录")
    return vehicle


def _open_records(plate):
    return ParkingRecord.objects.filter(plate_no=plate, status=RecordStatus.IN)


def _is_lot_full():
    lot = ParkingLot.objects.first()
    if lot is None:
        return False
    used = ParkingRecord.objects.filter(status=RecordStatus.IN).count()
    return used >= lot.total_spaces


@transaction.atomic
def gate_entry(request):
    if request.method == "GET":
        return render(request, "app01/gate_entry.html")
    upload = request.FILES.get("image")
    if not upload:
        return fail("未收到抓拍图片")
    manual_plate = request.POST.get("plate_no", "").strip().upper()
    recog = recognize_bytes(upload.read())
    plate = manual_plate or recog.get("plate_no", "")
    is_manual = bool(manual_plate)
    upload.seek(0)

    if not plate:
        Anomaly.objects.create(
            plate_no="", anomaly_type=AnomalyType.LOW_CONF,
            description="入场车牌识别失败，需人工处理",
        )
        return fail("未识别到车牌，请人工确认", data={"recog": recog})

    now = dt.datetime.now()
    if _open_records(plate).exists():
        last = _open_records(plate).order_by("-entry_time").first()
        if (now - last.entry_time).total_seconds() <= settings.PLATE_IDEMPOTENT_SECONDS:
            return ok(data={"action": "idempotent", "plate_no": plate,
                            "record_id": last.id, "recog": recog})
        Anomaly.objects.create(
            record=last, plate_no=plate,
            anomaly_type=AnomalyType.DUPLICATE_ENTRY,
            description="车辆已有在场记录，再次触发入场",
        )
        return fail("该车辆已有在场记录，已记重复入场异常", data={"recog": recog})

    if _is_lot_full():
        Anomaly.objects.create(
            plate_no=plate, anomaly_type=AnomalyType.LOT_FULL,
            description="车位已满，拒绝入场",
        )
        return fail("车位已满，拒绝入场", data={"recog": recog})

    vehicle = _get_or_create_vehicle(plate)
    record = ParkingRecord.objects.create(
        plate_no=plate, vehicle=vehicle, entry_time=now,
        status=RecordStatus.IN, confidence=recog.get("confidence"),
        source=SourceType.MANUAL if is_manual else SourceType.AUTO,
        operator=request.user,
    )
    record.entry_image.save(f"entry_{record.id}.jpg", upload)

    conf = recog.get("confidence", 0)
    if not is_manual and conf < settings.PLATE_CONFIDENCE_THRESHOLD:
        Anomaly.objects.create(
            record=record, plate_no=plate, anomaly_type=AnomalyType.LOW_CONF,
            description=f"识别置信度 {conf} 偏低，需人工确认",
        )
    log_operation(request.user, "车辆入场", plate)
    return ok(data={"action": "entry", "plate_no": plate,
                    "record_id": record.id, "recog": recog})


@transaction.atomic
def gate_exit(request):
    if request.method == "GET":
        return render(request, "app01/gate_exit.html")
    upload = request.FILES.get("image")
    if not upload:
        return fail("未收到抓拍图片")
    manual_plate = request.POST.get("plate_no", "").strip().upper()
    manual_entry = request.POST.get("entry_time", "").strip()
    recog = recognize_bytes(upload.read())
    plate = manual_plate or recog.get("plate_no", "")
    is_manual = bool(manual_plate)
    upload.seek(0)

    if not plate:
        Anomaly.objects.create(
            anomaly_type=AnomalyType.LOW_CONF, description="出场车牌识别失败"
        )
        return fail("未识别到车牌，请人工确认", data={"recog": recog})

    now = dt.datetime.now()
    record = _open_records(plate).order_by("entry_time").first()

    if record is None:
        if not manual_entry:
            Anomaly.objects.create(
                plate_no=plate, anomaly_type=AnomalyType.NO_ENTRY,
                description="出场时无在场记录，需人工补录入场时间",
            )
            return fail("无入场记录，请补录入场时间后结算", data={"recog": recog})
        entry_time = dt.datetime.strptime(manual_entry, "%Y-%m-%d %H:%M")
        record = ParkingRecord.objects.create(
            plate_no=plate, vehicle=_get_or_create_vehicle(plate),
            entry_time=entry_time, status=RecordStatus.IN,
            source=SourceType.MANUAL, operator=request.user,
        )

    rule = BillingRule.get_rule()
    duration = int((now - record.entry_time).total_seconds() // 60)
    is_monthly = bool(record.vehicle and record.vehicle.has_valid_card(now.date()))

    if is_monthly:
        amount, new_status = Decimal("0.00"), RecordStatus.MONTHLY
        detail = f"月卡车辆（有效期内），出场免收停车费，停车 {duration} 分钟。"
    else:
        amount, detail = calculate_fee(record.entry_time, now, rule)
        new_status = RecordStatus.FREE if amount == 0 else RecordStatus.PAID

    record.exit_time = now
    record.duration_minutes = duration
    record.amount = amount
    record.billing_detail = detail
    record.status = new_status
    record.confidence = recog.get("confidence")
    if is_manual:
        record.source = SourceType.MANUAL
    record.save()
    record.exit_image.save(f"exit_{record.id}.jpg", upload)

    log_operation(request.user, "车辆出场", plate, detail)
    return ok(data={
        "action": "exit", "plate_no": plate, "record_id": record.id,
        "amount": float(amount), "duration": duration,
        "status": new_status, "detail": detail, "recog": recog,
    })
