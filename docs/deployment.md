# 系统实施文档

## 开发环境

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --port 8000
```

打开 `http://127.0.0.1:8000` 进入独立登录页，认证成功后跳转到 `/app` 监控工作台。

## MySQL 初始化

```powershell
mysql -uroot -p < database/schema.sql
```

生产环境建议：

- 独立数据库账号，最小权限授权。
- `utf8mb4` 字符集。
- 打开慢查询日志，重点关注 `video_files`、`alarms`、`operation_logs`。
- 按月对 `video_files` 与 `operation_logs` 做分区或归档。

## 配置

主配置：`backend/config/app.json`

关键项：

- `database_url`：MySQL 连接串。
- `auth_secret`：生产必须更换。
- `recording_mode`：`continuous` 或 `motion`。
- `retention_days`：视频保留天数。
- `archive_after_days`：归档阈值。
- `snapshot_dir`、`recording_dir`：截图和录像路径。

模块配置：`backend/config/modules.json`

## 生产部署建议

推荐组件：

- Nginx：TLS、静态文件、HLS 文件服务、反向代理。
- Uvicorn/Gunicorn：FastAPI API 进程。
- Supervisor 或 systemd：API、FFmpeg worker、智能分析 worker。
- MySQL 8：业务数据。
- Redis：会话黑名单、任务队列、WebSocket 广播。
- 对象存储：归档录像与截图备份。

## FFmpeg worker 示例

```powershell
ffmpeg -rtsp_transport tcp -i rtsp://user:pass@host/stream `
  -vf scale=1280:720 -b:v 1800k `
  -f hls -hls_time 2 -hls_list_size 6 `
  backend/storage/hls/device-1/index.m3u8
```

## 数据库备份

每日数据库备份：

```powershell
mysqldump -uroot -p surveillance > backups/surveillance-%DATE%.sql
```

录像备份策略：

- 热录像保留在本地高速盘。
- 超过归档阈值后压缩并迁移。
- 迁移完成后更新 `video_files.archive_status = 'archived'`。

## 性能优化建议

- 视频预览优先使用 HLS，低延迟控制场景使用 WebRTC。
- 每路设备单独 worker，避免某一路异常影响全局。
- `video_files` 按 `device_id + started_at` 查询，索引已在 schema 中提供。
- 报警列表按 `acknowledged + created_at` 查询。
- 前端一次只渲染当前网格页的视频源。
- 截图与导出走后台任务，API 只返回任务 ID。

## 安全建议

- 生产替换 `auth_secret`。
- 设备密码使用 KMS 或 AES-GCM 加密，数据库只保存密文。
- 录像文件启用加密存储。
- 管理员启用双因素认证。
- 所有外网访问启用 HTTPS。
