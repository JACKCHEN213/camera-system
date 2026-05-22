# 插件开发规范

## 配置入口

插件声明位于 `backend/config/modules.json`。

```json
{
  "slots": {
    "analytics": [
      {
        "name": "motion_detection",
        "entrypoint": "backend.app.services.video.MotionDetectionService",
        "threshold": 0.025
      }
    ]
  }
}
```

## 插槽类型

- `video_ingest`：接入 RTSP、ONVIF、HTTP-FLV、HLS。
- `analytics`：移动检测、人脸识别、目标检测、异常行为识别。
- `notification`：WebSocket、移动端通知、短信、邮件。
- `storage`：本地磁盘、NAS、对象存储、加密归档。

## 插件接口建议

### 视频接入插件

```python
class VideoIngestPlugin:
    name = "rtsp_gateway"

    async def open(self, device: dict) -> dict:
        ...

    async def close(self, session_id: str) -> None:
        ...
```

### 智能分析插件

```python
class AnalyticsPlugin:
    name = "motion_detection"

    async def analyze(self, frame, context: dict) -> list[dict]:
        ...
```

返回事件：

```json
{
  "device_id": 1,
  "event_type": "motion",
  "severity": "medium",
  "message": "检测到移动目标",
  "payload": {
    "boxes": [[10, 20, 120, 90]],
    "confidence": 0.86
  }
}
```

## 插件约束

- 插件不得直接绕过 RBAC 修改业务数据。
- 长耗时任务必须异步执行。
- 插件配置必须可序列化为 JSON/YAML。
- 插件异常要隔离，不能影响主 API 进程。
- 敏感配置通过环境变量或密钥服务注入。

## 人脸识别插件扩展

推荐流程：

1. 视频帧抽样。
2. 人脸检测。
3. 特征向量提取。
4. 与白名单/黑名单向量库比对。
5. 触发 `alarms` 事件。

数据库可扩展：

```sql
CREATE TABLE face_identities (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(80) NOT NULL,
  group_name VARCHAR(80) NOT NULL,
  embedding VARBINARY(4096) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
);
```

