# -*- coding: utf-8 -*-
"""月卡管理：列表、弹窗 Ajax 增删改、Excel 批量导入。"""
import datetime as dt

from django.shortcuts import render

from app01.forms import MonthlyCardForm
from app01.models import CardStatus, MonthlyCard, Vehicle
from app01.utils.excel import parse_monthly_cards
from app01.utils.helpers import log_operation, paginate
from app01.utils.response import fail, form_errors, ok


def _to_date(value):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str) and value.strip():
        return dt.datetime.strptime(value.strip(), "%Y-%m-%d").date()
    return None


def _filter_qs(request):
    keyword = request.GET.get("q", "").strip()
    qs = MonthlyCard.objects.select_related("vehicle").all()
    if keyword:
        qs = qs.filter(vehicle__plate_no__icontains=keyword)
    return qs, keyword


def card_list(request):
    qs, keyword = _filter_qs(request)
    page = paginate(request, qs)
    vehicles = Vehicle.objects.all()
    return render(
        request,
        "app01/card_list.html",
        {"page": page, "q": keyword, "vehicles": vehicles},
    )


def card_table(request):
    qs, keyword = _filter_qs(request)
    page = paginate(request, qs)
    return render(request, "app01/part/card_table.html", {"page": page, "q": keyword})


def card_detail(request):
    obj = MonthlyCard.objects.select_related("vehicle").filter(
        pk=request.GET.get("id")
    ).first()
    if not obj:
        return fail("月卡不存在")
    return ok(data={
        "id": obj.id,
        "vehicle": obj.vehicle_id,
        "start_date": obj.start_date.strftime("%Y-%m-%d"),
        "end_date": obj.end_date.strftime("%Y-%m-%d"),
        "amount": float(obj.amount),
        "status": obj.status,
    })


def card_save(request):
    pk = request.POST.get("id")
    instance = MonthlyCard.objects.filter(pk=pk).first() if pk else None
    form = MonthlyCardForm(request.POST, instance=instance)
    if not form.is_valid():
        return form_errors(form.errors)
    obj = form.save()
    log_operation(
        request.user,
        "编辑月卡" if instance else "新增月卡",
        obj.vehicle.plate_no,
    )
    return ok(data={"id": obj.id})


def card_delete(request):
    obj = MonthlyCard.objects.filter(pk=request.POST.get("id")).first()
    if not obj:
        return fail("月卡不存在")
    plate = obj.vehicle.plate_no
    obj.delete()
    log_operation(request.user, "删除月卡", plate)
    return ok()


def card_import(request):
    upload = request.FILES.get("file")
    if not upload:
        return fail("请选择要导入的 Excel 文件")
    rows = parse_monthly_cards(upload.read())
    created = skipped = failed = 0
    for row in rows:
        if not row or not row[0]:
            continue
        plate = str(row[0]).strip().upper()
        try:
            start = _to_date(row[1])
            end = _to_date(row[2])
            amount = row[3] or 0
            vehicle = Vehicle.objects.filter(plate_no=plate).first()
            if not vehicle or start is None or end is None:
                failed += 1
                continue
            if vehicle.has_valid_card(start):
                skipped += 1  # 已存在有效月卡，跳过
                continue
            MonthlyCard.objects.create(
                vehicle=vehicle, start_date=start, end_date=end,
                amount=amount, status=CardStatus.VALID,
            )
            created += 1
        except Exception:
            failed += 1
    log_operation(
        request.user, "导入月卡",
        detail=f"新增 {created}，跳过 {skipped}，失败 {failed}",
    )
    return ok(data={"created": created, "skipped": skipped, "failed": failed})
