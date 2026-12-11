# -*- coding: utf-8 -*-
"""停车记录台账：筛选、分页、导出 Excel。"""
from django.http import HttpResponse
from django.shortcuts import render

from app01.models import ParkingRecord, RecordStatus
from app01.utils.excel import records_to_excel
from app01.utils.helpers import paginate


def _filter_qs(request):
    qs = ParkingRecord.objects.select_related("vehicle", "operator").all()
    plate = request.GET.get("plate", "").strip()
    status = request.GET.get("status", "").strip()
    start = request.GET.get("start", "").strip()
    end = request.GET.get("end", "").strip()
    if plate:
        qs = qs.filter(plate_no__icontains=plate)
    if status:
        qs = qs.filter(status=status)
    if start:
        qs = qs.filter(entry_time__date__gte=start)
    if end:
        qs = qs.filter(entry_time__date__lte=end)
    return qs


def record_list(request):
    page = paginate(request, _filter_qs(request))
    filters = {
        key: request.GET.get(key, "")
        for key in ("plate", "status", "start", "end")
    }
    return render(
        request,
        "app01/record_list.html",
        {
            "page": page,
            "filters": filters,
            "status_choices": RecordStatus.choices,
        },
    )


def record_export(request):
    data = records_to_excel(_filter_qs(request))
    response = HttpResponse(
        data,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="parking_records.xlsx"'
    return response
