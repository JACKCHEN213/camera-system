# API 接口说明

服务根路径：`/api`

认证方式：除 `/api/auth/login` 与 `/api/health` 外，接口使用：

```http
Authorization: Bearer <access_token>
```

## 认证

### POST `/auth/login`

请求：

```json
{
  "username": "admin",
  "password": "admin123",
  "otp_code": null
}
```

响应：

```json
{
  "access_token": "...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "admin",
    "display_name": "系统管理员",
    "roles": ["admin"],
    "is_active": true,
    "two_factor_enabled": false,
    "created_at": "2026-05-21T00:00:00Z"
  },
  "permissions": ["device:create"]
}
```

### GET `/auth/me`

返回当前用户资料。

### POST `/auth/verify`

请求：

```json
{ "permission": "device:create" }
```

返回当前用户是否具备权限。

## 设备

### GET `/devices`

查询设备列表。

### POST `/devices`

权限：`device:create`

```json
{
  "name": "北门摄像头",
  "location": "园区北门",
  "device_type": "camera",
  "protocol": "RTSP",
  "stream_url": "rtsp://user:pass@host:554/stream1",
  "username": "user",
  "password": "pass",
  "metadata": { "vendor": "Hikvision", "channel": 1 },
  "enabled": true
}
```

### PATCH `/devices/{device_id}`

权限：`device:manage`

支持修改名称、位置、协议、流地址、启用状态、元数据。

### DELETE `/devices/{device_id}`

权限：`device:delete`

### GET `/devices/{device_id}/status`

返回在线状态、延迟、码率、最后在线时间。

### POST `/devices/{device_id}/share`

权限：`device:share`

```json
{
  "target_user_id": 2,
  "permissions": ["view", "operate"]
}
```

## 视频流控制

### GET `/streams/layouts`

返回支持的网格布局：`1/2/4/6/9`。

### POST `/streams/{device_id}/ptz`

权限：`stream:control`

```json
{ "direction": "left", "speed": 3 }
```

方向：`up`、`down`、`left`、`right`、`home`、`stop`。

### POST `/streams/{device_id}/quality`

```json
{ "profile": "hd" }
```

清晰度：`fluent`、`standard`、`hd`。

### POST `/streams/{device_id}/zoom`

```json
{ "zoom": 2.5 }
```

### POST `/streams/{device_id}/snapshot`

生成截图并返回保存路径。

### POST `/streams/{device_id}/talk`

```json
{ "enabled": true, "codec": "opus" }
```

## 历史回放

### GET `/playback/videos?device_id=1&bucket=day`

`bucket` 支持 `day`、`week`、`month`、`year`。

### POST `/playback/videos/{video_id}/markers`

```json
{ "label": "重点片段", "offset_seconds": 120 }
```

### POST `/playback/videos/{video_id}/export`

```json
{
  "start_offset_seconds": 0,
  "end_offset_seconds": 300,
  "format": "mp4"
}
```

## 用户与权限

### GET `/users`

权限：`user:read`

### POST `/users`

权限：`user:create`

```json
{
  "username": "viewer01",
  "password": "Viewer@123",
  "display_name": "观察员01",
  "roles": ["viewer"],
  "two_factor_enabled": false
}
```

### PATCH `/users/{user_id}`

权限：`user:manage`

### DELETE `/users/{user_id}`

权限：`user:delete`

### GET `/users/roles/matrix`

返回 RBAC 角色权限矩阵。

## 报警与日志

### GET `/alarms?acknowledged=false`

查询报警。

### PATCH `/alarms/{alarm_id}`

```json
{ "acknowledged": true }
```

### GET `/logs`

权限：`logs:read`

