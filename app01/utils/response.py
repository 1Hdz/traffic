# -*- coding: utf-8 -*-
"""统一 Ajax 响应：{"status": bool, "data": ..., "error": ...}。"""
from django.http import JsonResponse


def ok(data=None, error=""):
    return JsonResponse({"status": True, "data": data, "error": error})


def fail(error="操作失败", data=None):
    return JsonResponse({"status": False, "data": data, "error": error})


def form_errors(errors):
    return JsonResponse(
        {"status": False, "errors": errors, "error": "表单校验失败"}
    )
