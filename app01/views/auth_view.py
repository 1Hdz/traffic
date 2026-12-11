# -*- coding: utf-8 -*-
"""认证：登录、图片验证码、注销。"""
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.shortcuts import redirect, render

from app01.utils.captcha import generate_captcha
from app01.utils.response import fail, ok


def captcha_image(request):
    """图片验证码，文本存 session，点击可刷新。"""
    code, png = generate_captcha()
    request.session["captcha_code"] = code
    return HttpResponse(png, content_type="image/png")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("/")
    if request.method == "GET":
        return render(request, "app01/login.html")

    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    captcha = request.POST.get("captcha", "").strip().upper()
    expected = request.session.get("captcha_code", "").upper()

    if not expected or captcha != expected:
        return fail("验证码错误")
    user = authenticate(request, username=username, password=password)
    if user is None:
        return fail("用户名或密码错误")
    login(request, user)
    return ok(data={"redirect": "/"})


def logout_view(request):
    logout(request)
    return redirect("/login/")
