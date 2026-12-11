# -*- coding: utf-8 -*-
"""异常台账：列表、标记处理。"""
import datetime as dt

from django.shortcuts import render

from app01.models import Anomaly, HandleStatus
from app01.utils.helpers import log_operation, paginate
from app01.utils.response import fail, ok


def anomaly_list(request):
    qs = Anomaly.objects.select_related("handler").all()
    status = request.GET.get("status", "").strip()
    if status:
        qs = qs.filter(handle_status=status)
    page = paginate(request, qs)
    current = request.GET.get("status", "")
    return render(
        request,
        "app01/anomaly_list.html",
        {"page": page, "current": current},
    )


def anomaly_handle(request):
    obj = Anomaly.objects.filter(pk=request.POST.get("id")).first()
    if not obj:
        return fail("异常记录不存在")
    obj.handle_status = HandleStatus.HANDLED
    obj.handler = request.user
    obj.handle_time = dt.datetime.now()
    obj.save()
    log_operation(request.user, "处理异常", obj.plate_no, obj.get_anomaly_type_display())
    return ok()
