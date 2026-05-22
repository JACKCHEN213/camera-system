/* global lucide, $ */
const tokenKey = "surv_token";

function refreshIcons() {
  if (window.lucide) {
    lucide.createIcons();
  }
}

function nextPath() {
  const params = new URLSearchParams(window.location.search);
  const next = params.get("next");
  if (next && next.startsWith("/") && !next.startsWith("//")) {
    return next;
  }
  return "/app";
}

async function login(username, password, otpCode) {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password, otp_code: otpCode || null }),
  });
  if (!response.ok) {
    let detail = "登录失败";
    try {
      const payload = await response.json();
      detail = payload.detail || detail;
    } catch (error) {
      detail = response.statusText || detail;
    }
    throw new Error(detail);
  }
  return response.json();
}

async function restoreIfValid() {
  const token = localStorage.getItem(tokenKey);
  if (!token) return;
  const response = await fetch("/api/auth/me", {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (response.ok) {
    window.location.replace(nextPath());
    return;
  }
  localStorage.removeItem(tokenKey);
}

$(async function () {
  refreshIcons();
  await restoreIfValid();

  $("#loginForm").on("submit", async (event) => {
    event.preventDefault();
    $("#loginError").text("");
    try {
      const result = await login($("#username").val(), $("#password").val(), $("#otpCode").val());
      localStorage.setItem(tokenKey, result.access_token);
      window.location.replace(nextPath());
    } catch (error) {
      $("#loginError").text(error.message);
    }
  });
});
