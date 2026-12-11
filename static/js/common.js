/* 公共脚本：Ajax 封装、CSRF、提示、字段级错误。 */
function getCookie(name) {
    let value = null;
    if (document.cookie && document.cookie !== "") {
        document.cookie.split(";").forEach(function (item) {
            const cookie = item.trim();
            if (cookie.substring(0, name.length + 1) === name + "=") {
                value = decodeURIComponent(cookie.substring(name.length + 1));
            }
        });
    }
    return value;
}

function api(url, data, method) {
    return fetch(url, {
        method: method || "POST",
        body: data,
        headers: {"X-CSRFToken": getCookie("csrftoken")}
    }).then(function (resp) {
        return resp.json();
    });
}

function toast(message, type) {
    const el = document.getElementById("globalToast");
    document.getElementById("globalToastBody").textContent = message;
    el.className = "toast align-items-center text-bg-" + (type || "danger") + " border-0 show";
    bootstrap.Toast.getOrCreateInstance(el, {delay: 2500}).show();
}

function clearFieldErrors(form) {
    form.querySelectorAll(".is-invalid").forEach(function (e) {
        e.classList.remove("is-invalid");
    });
    form.querySelectorAll(".field-error").forEach(function (e) {
        e.remove();
    });
}

function showFieldErrors(form, errors) {
    clearFieldErrors(form);
    Object.keys(errors).forEach(function (name) {
        const field = form.querySelector('[name="' + name + '"]');
        if (!field) return;
        field.classList.add("is-invalid");
        const tip = document.createElement("div");
        tip.className = "invalid-feedback field-error d-block";
        tip.textContent = errors[name][0];
        field.parentNode.appendChild(tip);
    });
}

function goPage(num) {
    const url = new URL(window.location.href);
    url.searchParams.set("page", num);
    window.location.href = url.toString();
}
