/* global bootstrap, lucide, $ */
const state = {
  token: localStorage.getItem("surv_token"),
  user: null,
  permissions: [],
  devices: [],
  videos: [],
  alarms: [],
  logs: [],
  layout: 4,
  page: 0,
  selectedDeviceId: null,
  talkEnabled: false,
  playbackRunning: false,
};

const titles = {
  monitor: ["视频监控", "多路视频、云台控制、截图、语音对讲与历史入口"],
  devices: ["设备管理", "RTSP、ONVIF、HTTP 流与设备元数据"],
  playback: ["历史回放", "按天、周、月、年筛选视频片段"],
  users: ["用户权限", "RBAC、设备分享与操作权限"],
  alarms: ["报警日志", "移动检测、异常行为与关键操作记录"],
};

function refreshIcons() {
  if (window.lucide) {
    lucide.createIcons();
  }
}

function toast(message) {
  const el = document.getElementById("appToast");
  $(el).find(".toast-body").text(message);
  bootstrap.Toast.getOrCreateInstance(el, { delay: 2200 }).show();
}

function modal(id) {
  return bootstrap.Modal.getOrCreateInstance(document.getElementById(id));
}

async function api(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const response = await fetch(`/api${path}`, { ...options, headers });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const payload = await response.json();
      detail = payload.detail || detail;
    } catch (error) {
      detail = response.statusText;
    }
    throw new Error(detail);
  }
  if (response.status === 204) {
    return null;
  }
  return response.json();
}

function fmtTime(value) {
  return new Date(value).toLocaleString("zh-CN", { hour12: false });
}

function currentDevice() {
  return state.devices.find((item) => item.id === state.selectedDeviceId) || state.devices[0];
}

function redirectToLogin() {
  const next = encodeURIComponent("/app");
  window.location.replace(`/login?next=${next}`);
}

async function loadHealth() {
  const health = await api("/health");
  $("#healthText").text(health.status === "ok" ? "在线" : "异常");
}

async function bootstrapData() {
  await loadHealth();
  const [devices, videos, alarms] = await Promise.all([
    api("/devices"),
    api("/playback/videos"),
    api("/alarms"),
  ]);
  state.devices = devices;
  state.videos = videos;
  state.alarms = alarms;
  if (!state.selectedDeviceId && devices.length) {
    state.selectedDeviceId = devices[0].id;
  }
  renderAll();
}

function renderAll() {
  renderDeviceStrip();
  renderVideoGrid();
  renderDeviceTable();
  renderPlayback();
  renderAlarms();
  loadUsers().catch(() => undefined);
  refreshIcons();
}

function visibleDevices() {
  const start = state.page * state.layout;
  return state.devices.slice(start, start + state.layout);
}

function renderDeviceStrip() {
  const html = state.devices.map((device) => `
    <button class="device-chip ${device.id === state.selectedDeviceId ? "active" : ""}" data-device-id="${device.id}">
      <strong>${device.name}</strong>
      <span>${device.location} · ${device.protocol}</span>
    </button>
  `).join("");
  $("#deviceStrip").html(html);
}

function drawVideo(canvas, device, tick) {
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  const hue = (device.id * 47 + tick) % 360;
  const gradient = ctx.createLinearGradient(0, 0, w, h);
  gradient.addColorStop(0, `hsl(${hue}, 36%, 22%)`);
  gradient.addColorStop(1, `hsl(${(hue + 80) % 360}, 44%, 13%)`);
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = "rgba(255,255,255,0.10)";
  ctx.lineWidth = 1;
  for (let x = 0; x < w; x += 80) {
    ctx.beginPath();
    ctx.moveTo(x + (tick % 80), 0);
    ctx.lineTo(x - 90 + (tick % 80), h);
    ctx.stroke();
  }

  ctx.fillStyle = "rgba(15,159,122,0.68)";
  const cx = (Math.sin((tick + device.id * 21) / 24) * 0.35 + 0.5) * w;
  const cy = (Math.cos((tick + device.id * 11) / 29) * 0.22 + 0.5) * h;
  ctx.fillRect(cx - 38, cy - 24, 76, 48);
  ctx.strokeStyle = "#f8d37a";
  ctx.strokeRect(cx - 38, cy - 24, 76, 48);

  ctx.fillStyle = "rgba(255,255,255,0.86)";
  ctx.font = "14px Segoe UI";
  ctx.fillText(device.location, 16, h - 18);
}

function renderVideoGrid() {
  const devices = visibleDevices();
  $("#videoGrid")
    .removeClass("grid-1 grid-2 grid-4 grid-6 grid-9")
    .addClass(`grid-${state.layout}`);
  const html = devices.map((device) => `
    <button class="video-tile ${device.id === state.selectedDeviceId ? "active" : ""}" data-device-id="${device.id}">
      <canvas width="960" height="540"></canvas>
      <div class="video-meta">
        <div class="video-title">
          <strong>${device.name}</strong>
          <span>${device.status}</span>
        </div>
        <div class="video-bottom">
          <span><i class="rec-dot"></i>REC</span>
          <span>${device.protocol}</span>
        </div>
      </div>
    </button>
  `).join("");
  $("#videoGrid").html(html);
  animateVideos();
}

let animationTick = 0;
let animationFrame = null;
function animateVideos() {
  if (animationFrame) {
    cancelAnimationFrame(animationFrame);
  }
  const loop = () => {
    animationTick += 1;
    $("#videoGrid .video-tile").each(function () {
      const id = Number($(this).data("device-id"));
      const device = state.devices.find((item) => item.id === id);
      if (device) {
        drawVideo($(this).find("canvas")[0], device, animationTick);
      }
    });
    animationFrame = requestAnimationFrame(loop);
  };
  loop();
}

function renderDeviceTable() {
  const html = state.devices.map((device) => `
    <tr>
      <td><strong>${device.name}</strong></td>
      <td>${device.location}</td>
      <td>${device.protocol}</td>
      <td><span class="badge-status ${device.enabled ? "" : "disabled"}">${device.status}</span></td>
      <td class="text-truncate" style="max-width: 300px;">${device.stream_url}</td>
      <td class="text-end">
        <button class="btn icon-btn select-device" data-device-id="${device.id}" title="查看"><i data-lucide="eye"></i></button>
        <button class="btn icon-btn toggle-device" data-device-id="${device.id}" title="启用/禁用"><i data-lucide="power"></i></button>
        <button class="btn icon-btn delete-device" data-device-id="${device.id}" title="删除"><i data-lucide="trash-2"></i></button>
      </td>
    </tr>
  `).join("");
  $("#deviceTable").html(html);
}

async function loadUsers() {
  const users = await api("/users");
  const html = users.map((user) => `
    <div class="user-item">
      <strong>${user.display_name}</strong>
      <span>${user.username} · ${user.roles.join(", ")}</span>
      <div class="mt-2">
        <span class="badge-status ${user.is_active ? "" : "disabled"}">${user.is_active ? "启用" : "禁用"}</span>
        ${user.two_factor_enabled ? '<span class="badge text-bg-info ms-1">2FA</span>' : ""}
      </div>
    </div>
  `).join("");
  $("#userGrid").html(html);
}

function drawPlayback() {
  const canvas = document.getElementById("playbackCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.fillStyle = "#111820";
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = "#1f5f8b";
  ctx.fillRect(0, h * 0.62, w, h * 0.38);
  ctx.fillStyle = "#2c9f7c";
  const progress = Number($("#timeline").val()) / 100;
  ctx.fillRect(progress * w - 50, h * 0.44, 100, 80);
  ctx.strokeStyle = "#f4cf73";
  ctx.strokeRect(progress * w - 50, h * 0.44, 100, 80);
  ctx.fillStyle = "#f8fafc";
  ctx.font = "20px Segoe UI";
  ctx.fillText("历史回放", 24, 38);
}

function renderPlayback() {
  drawPlayback();
  const html = state.videos.map((video, index) => `
    <div class="clip-item ${index === 0 ? "active" : ""}" data-video-id="${video.id}">
      <strong>设备 #${video.device_id} · ${Math.round(video.duration_seconds / 60)} 分钟</strong>
      <span>${fmtTime(video.started_at)} - ${fmtTime(video.ended_at)}</span>
      <div class="d-flex gap-2 mt-2">
        <button class="btn btn-outline-secondary btn-sm marker-video" data-video-id="${video.id}"><i data-lucide="flag"></i><span>标记</span></button>
        <button class="btn btn-outline-secondary btn-sm export-video" data-video-id="${video.id}"><i data-lucide="download"></i><span>导出</span></button>
      </div>
    </div>
  `).join("");
  $("#clipList").html(html);
}

function renderAlarms() {
  const html = state.alarms.map((alarm) => `
    <div class="alarm-item ${alarm.severity}" data-alarm-id="${alarm.id}">
      <strong>${alarm.message}</strong>
      <span>设备 #${alarm.device_id} · ${alarm.alarm_type} · ${fmtTime(alarm.created_at)}</span>
      <div class="mt-2">
        <button class="btn btn-outline-secondary btn-sm ack-alarm" data-alarm-id="${alarm.id}">
          <i data-lucide="${alarm.acknowledged ? "check-check" : "check"}"></i>
          <span>${alarm.acknowledged ? "已确认" : "确认"}</span>
        </button>
      </div>
    </div>
  `).join("");
  $("#alarmGrid").html(html);
}

async function loadLogs() {
  state.logs = await api("/logs");
  const html = state.logs.map((log) => `
    <tr>
      <td>${log.actor}</td>
      <td>${log.action}</td>
      <td>${log.resource}</td>
      <td>${log.detail}</td>
      <td>${fmtTime(log.created_at)}</td>
    </tr>
  `).join("");
  $("#logTable").html(html);
}

function switchView(name) {
  $(".view").removeClass("active-view");
  $(`#${name}View`).addClass("active-view");
  $("#mainNav .nav-link").removeClass("active");
  $(`#mainNav .nav-link[data-view="${name}"]`).addClass("active");
  $("#viewTitle").text(titles[name][0]);
  $("#viewSubtitle").text(titles[name][1]);
  $(".sidebar").removeClass("open");
  refreshIcons();
}

function selectedDeviceRequired() {
  const device = currentDevice();
  if (!device) {
    toast("请选择设备");
    return null;
  }
  return device;
}

async function sendStreamCommand(kind, body = {}) {
  const device = selectedDeviceRequired();
  if (!device) return;
  const result = await api(`/streams/${device.id}/${kind}`, { method: "POST", body: JSON.stringify(body) });
  toast(result.accepted ? "指令已发送" : "指令未接受");
}

function bindEvents() {
  $("#logoutBtn").on("click", async () => {
    try {
      await api("/auth/logout", { method: "POST", body: "{}" });
    } catch (error) {
      undefined;
    }
    localStorage.removeItem("surv_token");
    state.token = null;
    document.body.classList.remove("app-ready");
    redirectToLogin();
  });

  $("#sidebarToggle").on("click", () => $(".sidebar").toggleClass("open"));
  $("#mainNav").on("click", ".nav-link", function () {
    switchView($(this).data("view"));
  });

  $("#layoutButtons").on("click", "button", function () {
    state.layout = Number($(this).data("layout"));
    state.page = 0;
    $("#layoutButtons button").removeClass("active");
    $(this).addClass("active");
    renderVideoGrid();
  });

  $("#prevPage").on("click", () => {
    state.page = Math.max(0, state.page - 1);
    renderVideoGrid();
  });
  $("#nextPage").on("click", () => {
    const maxPage = Math.max(0, Math.ceil(state.devices.length / state.layout) - 1);
    state.page = Math.min(maxPage, state.page + 1);
    renderVideoGrid();
  });
  $("#refreshStreams").on("click", () => bootstrapData().then(() => toast("已刷新")));

  $(document).on("click", ".video-tile, .device-chip, .select-device", function () {
    state.selectedDeviceId = Number($(this).data("device-id"));
    renderDeviceStrip();
    renderVideoGrid();
  });

  $(".ptz-pad").on("click", "button", function () {
    sendStreamCommand("ptz", { direction: $(this).data("ptz"), speed: 3 }).catch((error) => toast(error.message));
  });
  $("#zoomRange").on("change", function () {
    sendStreamCommand("zoom", { zoom: Number($(this).val()) }).catch((error) => toast(error.message));
  });
  $("#qualityButtons").on("click", "button", function () {
    $("#qualityButtons button").removeClass("active");
    $(this).addClass("active");
    sendStreamCommand("quality", { profile: $(this).data("quality") }).catch((error) => toast(error.message));
  });
  $("#snapshotBtn").on("click", async () => {
    const device = selectedDeviceRequired();
    if (!device) return;
    const result = await api(`/streams/${device.id}/snapshot`, { method: "POST", body: "{}" });
    toast(result.saved ? "截图已保存" : "截图失败");
  });
  $("#talkBtn").on("click", () => {
    state.talkEnabled = !state.talkEnabled;
    sendStreamCommand("talk", { enabled: state.talkEnabled, codec: "opus" }).catch((error) => toast(error.message));
  });
  $("#historyBtn").on("click", () => switchView("playback"));

  $("#openDeviceModal").on("click", () => modal("deviceModal").show());
  $("#deviceForm").on("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    payload.enabled = form.get("enabled") === "on";
    payload.device_type = "camera";
    payload.metadata = {};
    await api("/devices", { method: "POST", body: JSON.stringify(payload) });
    modal("deviceModal").hide();
    event.currentTarget.reset();
    await bootstrapData();
    toast("设备已保存");
  });
  $(document).on("click", ".toggle-device", async function () {
    const id = Number($(this).data("device-id"));
    const device = state.devices.find((item) => item.id === id);
    await api(`/devices/${id}`, { method: "PATCH", body: JSON.stringify({ enabled: !device.enabled }) });
    await bootstrapData();
  });
  $(document).on("click", ".delete-device", async function () {
    const id = Number($(this).data("device-id"));
    await api(`/devices/${id}`, { method: "DELETE" });
    await bootstrapData();
    toast("设备已删除");
  });

  $("#loadPlayback").on("click", async () => {
    state.videos = await api(`/playback/videos?bucket=${$("#playbackBucket").val()}`);
    renderPlayback();
    refreshIcons();
  });
  $("#timeline").on("input", drawPlayback);
  $("#playPause").on("click", () => {
    state.playbackRunning = !state.playbackRunning;
    $("#playPause").html(`<i data-lucide="${state.playbackRunning ? "pause" : "play"}"></i>`);
    refreshIcons();
  });
  $(document).on("click", ".marker-video, #markBtn", async function () {
    const id = Number($(this).data("video-id")) || (state.videos[0] && state.videos[0].id);
    if (!id) return;
    await api(`/playback/videos/${id}/markers`, {
      method: "POST",
      body: JSON.stringify({ label: "重点片段", offset_seconds: Number($("#timeline").val()) }),
    });
    toast("片段已标记");
  });
  $(document).on("click", ".export-video", async function () {
    const id = Number($(this).data("video-id"));
    const result = await api(`/playback/videos/${id}/export`, {
      method: "POST",
      body: JSON.stringify({ start_offset_seconds: 0, format: "mp4" }),
    });
    toast(`导出任务：${result.status}`);
  });

  $("#openUserModal").on("click", () => modal("userModal").show());
  $("#userForm").on("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = {
      username: form.get("username"),
      display_name: form.get("display_name"),
      password: form.get("password"),
      roles: [form.get("role")],
    };
    await api("/users", { method: "POST", body: JSON.stringify(payload) });
    modal("userModal").hide();
    event.currentTarget.reset();
    await loadUsers();
    refreshIcons();
    toast("用户已创建");
  });

  $(document).on("click", ".ack-alarm", async function () {
    const id = Number($(this).data("alarm-id"));
    await api(`/alarms/${id}`, { method: "PATCH", body: JSON.stringify({ acknowledged: true }) });
    state.alarms = await api("/alarms");
    renderAlarms();
    refreshIcons();
  });
  $("#loadLogs").on("click", () => loadLogs().then(refreshIcons));
}

async function restoreSession() {
  if (!state.token) {
    redirectToLogin();
    return;
  }
  try {
    state.user = await api("/auth/me");
    await bootstrapData();
    document.body.classList.add("app-ready");
  } catch (error) {
    localStorage.removeItem("surv_token");
    state.token = null;
    document.body.classList.remove("app-ready");
    redirectToLogin();
  }
}

$(async function () {
  bindEvents();
  refreshIcons();
  drawPlayback();
  await restoreSession();
});
