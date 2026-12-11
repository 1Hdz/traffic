# -*- coding: utf-8 -*-
"""车辆档案：列表、搜索分页、弹窗 Ajax 新增/编辑、删除、局部刷新。"""
from django.db.models import Q
from django.shortcuts import render

from app01.forms import VehicleForm
from app01.models import Vehicle
from app01.utils.helpers import log_operation, paginate
from app01.utils.response import fail, form_errors, ok


def _filter_qs(request):
    keyword = request.GET.get("q", "").strip()
    qs = Vehicle.objects.all()
    if keyword:
        qs = qs.filter(
            Q(plate_no__icontains=keyword)
            | Q(owner__icontains=keyword)
            | Q(phone__icontains=keyword)
        )
    return qs, keyword


def vehicle_list(request):
    qs, keyword = _filter_qs(request)
    page = paginate(request, qs)
    return render(
        request,
        "app01/vehicle_list.html",
        {"page": page, "q": keyword},
    )


def vehicle_table(request):
    """表格片段，供初始渲染与操作后局部刷新。"""
    qs, keyword = _filter_qs(request)
    page = paginate(request, qs)
    return render(
        request,
        "app01/part/vehicle_table.html",
        {"page": page, "q": keyword},
    )


def vehicle_detail(request):
    obj = Vehicle.objects.filter(pk=request.GET.get("id")).first()
    if not obj:
        return fail("车辆不存在")
    return ok(data={
        "id": obj.id,
        "plate_no": obj.plate_no,
        "owner": obj.owner,
        "phone": obj.phone,
        "vehicle_type": obj.vehicle_type,
        "photo": obj.photo.url if obj.photo else "",
    })


def vehicle_save(request):
    pk = request.POST.get("id")
    instance = Vehicle.objects.filter(pk=pk).first() if pk else None
    form = VehicleForm(request.POST, request.FILES, instance=instance)
    if not form.is_valid():
        return form_errors(form.errors)
    obj = form.save()
    log_operation(
        request.user,
        "编辑车辆" if instance else "新增车辆",
        obj.plate_no,
    )
    return ok(data={"id": obj.id})


def vehicle_delete(request):
    obj = Vehicle.objects.filter(pk=request.POST.get("id")).first()
    if not obj:
        return fail("车辆不存在")
    plate = obj.plate_no
    obj.delete()
    log_operation(request.user, "删除车辆", plate)
    return ok()
