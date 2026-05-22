# uni-app 移动端适配

Web 端不使用 Vue/React；移动端按需求采用 uni-app。此目录提供迁移约定与最小骨架，便于把监控台封装为 iOS/Android 应用。

## 页面建议

- `pages/login/login`：登录与双因素认证。
- `pages/monitor/monitor`：视频网格、滑动切换、触摸云台。
- `pages/devices/devices`：设备列表、启用禁用、添加设备。
- `pages/playback/playback`：历史回放、片段标记、导出。
- `pages/alarms/alarms`：报警列表、本地通知入口。
- `pages/profile/profile`：账号、权限、退出。

## 原生能力

- 本地通知：报警通过 WebSocket 或轮询接收后调用 `uni.createPushMessage` 或厂商推送 SDK。
- 后台持续连接：使用 App 端后台任务或厂商推送保持报警实时性。
- 相机/麦克风权限：语音对讲前调用 `uni.authorize`。
- 触摸操作：云台方向使用长按事件，松开发送 `stop`。

## API 复用

移动端复用 Web API：

- `/api/auth/login`
- `/api/devices`
- `/api/streams/{device_id}/ptz`
- `/api/streams/{device_id}/snapshot`
- `/api/playback/videos`
- `/api/alarms`

