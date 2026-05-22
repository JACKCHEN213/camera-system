# 二次开发文档

## 后端开发

新增业务模块推荐流程：

1. 在 `backend/app/schemas` 添加请求与响应模型。
2. 在 `backend/app/services` 添加业务服务。
3. 在 `backend/app/api` 添加路由。
4. 在 `backend/app/api/__init__.py` 注册 router。
5. 给敏感接口添加 `require_permission("resource:action")`。
6. 在 `tests/backend` 增加 API 测试。

## Repository 替换

当前 `InMemoryRepository` 用于演示和测试。生产可创建 `MySQLRepository`，保持方法签名一致：

- `authenticate`
- `list_devices`
- `create_device`
- `update_device`
- `list_videos`
- `list_alarms`
- `add_log`

然后在 `backend/app/main.py` 中替换：

```python
app.state.repo = MySQLRepository(settings.database_url)
```

## OpenCV 智能分析扩展

入口：`backend/app/services/video.py`

`MotionDetectionService.detect_motion_score()` 当前提供帧差检测骨架。生产建议：

- `cv2.createBackgroundSubtractorMOG2()` 做背景建模。
- 形态学开闭运算过滤噪声。
- `cv2.findContours()` 找运动目标。
- 对目标框做面积、持续时间、区域规则判断。
- 触发报警后写入 `alarms` 并推送前端。

## LLM 与 OCR 集成

可新增 `analytics` 插件：

- OCR：识别门禁屏幕、车牌、票据编号。
- LLM：对报警上下文生成摘要，例如“连续 3 次越界移动”。
- 接口建议异步化，避免阻塞视频分析 worker。

## 前端开发规范

- 不引入 Vue/React。
- 页面状态集中在 `frontend/assets/js/app.js` 的 `state`。
- API 统一通过 `api(path, options)` 调用。
- 新视图采用 `<section id="xxxView" class="view">`。
- 导航按钮使用 `data-view="xxx"`。
- 图标按钮优先使用 Lucide。

## 测试策略

- 单元测试：认证、安全、RBAC、存储策略、移动检测阈值。
- 集成测试：登录、设备 CRUD、视频控制、回放导出、报警确认。
- 性能测试：并发登录、设备列表查询、报警查询、视频文件分页查询。
- UX 测试：PC 1366x768、移动端 390x844、常见 Android WebView。

目标覆盖率：`coverage report` 不低于 80%。

