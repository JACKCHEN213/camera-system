# 智能视频监控平台

一个前后端分离的监控中台工程骨架，覆盖用户认证、RBAC 权限、视频监控网格、设备管理、历史回放、报警日志、视频控制 API、FFmpeg 转码方案、OpenCV 移动检测扩展点、MySQL schema 与 uni-app 移动端适配说明。

## 技术栈

- 后端：FastAPI、Pydantic、异步 API 友好架构、HMAC Token、PBKDF2 密码哈希
- 前端：HTML5、CSS3、Bootstrap5、jQuery、Lucide Icons
- 数据库：MySQL 8，schema 位于 `database/schema.sql`
- 视频：FFmpeg RTSP/HLS 转换接口、截图、清晰度切换、云台控制扩展点
- 智能分析：OpenCV 移动检测服务骨架
- 移动端：uni-app 适配骨架与说明

## 快速启动

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

浏览器打开 `http://127.0.0.1:8000` 进入独立登录页，认证成功后跳转到 `/app` 监控工作台。

默认账号：

- 管理员：`admin` / `admin123`
- 值班员：`operator` / `operator123`

## 目录

```text
backend/              FastAPI 应用
frontend/             Bootstrap5 + jQuery 前端
database/schema.sql   MySQL 初始化脚本
docs/                 实施、API、二开、插件与用户文档
mobile/               uni-app 移动端适配骨架
tests/                pytest 测试
```

## 当前实现边界

当前版本是可运行 MVP 和二开基座：设备、用户、报警、回放数据使用内存仓储，便于测试和演示。生产环境应按 `database/schema.sql` 接入 MySQL repository，并将 RTSP/HLS、WebRTC、ONVIF、语音对讲、云端备份等能力替换为真实基础设施。

## 常用命令

```powershell
pytest
coverage run -m pytest
coverage report
python -m backend.app.main
```

更多说明见：

- `docs/architecture.md`
- `docs/api.md`
- `docs/deployment.md`
- `docs/development.md`
- `docs/user-guide.md`
- `docs/plugin-spec.md`
