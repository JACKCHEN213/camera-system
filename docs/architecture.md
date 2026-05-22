# 系统架构设计

## 总体架构

系统采用前后端分离架构：

- Web 前端：Bootstrap5 + jQuery，负责监控台、设备管理、历史回放、用户权限、报警日志。
- API 服务：FastAPI 提供 RESTful API，统一处理认证、权限、设备、视频控制、回放、报警、日志。
- 视频服务：FFmpeg 负责 RTSP/HTTP/ONVIF 接入后的转码、切片、转发；接口位于 `backend/app/services/video.py`。
- 智能分析：OpenCV 负责背景建模、前景提取、移动检测、目标跟踪和报警触发。
- 数据库：MySQL 保存用户、角色、设备、分享、视频文件、报警、日志、配置与备份任务。
- 存储：热数据使用本地或 NAS 磁盘，归档可迁移至对象存储；截图与录像路径写入数据库。

## 模块划分

```text
frontend
  index.html              主工作台
  assets/js/app.js        页面状态、API 调用、视频网格控制
  assets/css/styles.css   响应式界面

backend/app
  api/                    REST API 路由
  core/                   配置、安全、RBAC
  schemas/                Pydantic 输入输出模型
  services/               仓储、视频、智能分析、存储策略
  plugins/                插槽式扩展模块
```

## 请求流程

1. 用户登录 `/api/auth/login`，后端校验密码与可选 OTP，返回 HMAC 签名 Token。
2. 前端把 Token 放入 `Authorization: Bearer <token>`。
3. API 依赖层解析 Token，获取用户角色。
4. `require_permission()` 按 RBAC 权限矩阵拦截敏感操作。
5. 业务路由调用 repository 与 service。
6. 操作日志写入 `operation_logs`。

## 视频流处理方案

推荐生产链路：

1. 设备通过 RTSP、ONVIF、HTTP-FLV 或 HLS 接入。
2. 采集进程为每路设备启动独立 FFmpeg worker。
3. 实时预览采用 HLS 或 WebRTC：
   - HLS：部署简单，延迟约 2 到 6 秒。
   - WebRTC：低延迟，适合云台控制场景。
4. 录像切片按设备与日期分目录：
   - `recordings/{device_id}/{yyyy}/{mm}/{dd}/{hour}/{segment}.mp4`
5. 元数据写入 `video_files`，正文落盘或对象存储。
6. 加密存储使用 AES-GCM，密钥由 KMS 或环境变量托管。

## 磁盘优化策略

- 按时间切片，推荐 5 到 10 分钟一个文件，降低单文件损坏风险。
- 热数据保留在 SSD/NAS，超过 `archive_after_days` 的文件压缩或迁移。
- 超过 `retention_days` 的文件进入删除队列。
- `video_files.archive_status` 跟踪 `hot`、`archived`、`delete_queued`。
- 每路设备限制最大码率，清晰度配置在 `backend/config/app.json`。

## 插槽式扩展

配置入口：`backend/config/modules.json`。

内置插槽：

- `video_ingest`：视频接入插件，例如 RTSP、ONVIF、HTTP-FLV。
- `analytics`：智能分析插件，例如移动检测、人脸识别、异常行为。
- `notification`：报警推送插件，例如 WebSocket、短信、移动端通知。

