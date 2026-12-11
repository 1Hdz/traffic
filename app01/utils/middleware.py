# -*- coding: utf-8 -*-
"""登录拦截中间件：未登录访问业务页面强制跳转登录页。"""
from django.conf import settings
from django.shortcuts import redirect


class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if not request.user.is_authenticated:
            in_white = any(path.startswith(item) for item in settings.LOGIN_WHITE_LIST)
            is_asset = path.startswith("/static/") or path.startswith("/media/")
            if not in_white and not is_asset:
                return redirect("/login/")
        return self.get_response(request)
