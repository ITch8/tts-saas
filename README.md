# Kokoro 文本 TTS SaaS（Docker 版）

基于 **Kokoro** 本地推理的纯文本转语音服务：提交文本 → 异步合成 → 下载 MP3。当前默认使用 Hugging Face 模型 **`hexgrad/Kokoro-82M-v1.1-zh`**（中文，`lang_code=z`），权重缓存在 Docker 卷中，便于离线复用。

## 功能概览（当前版本）

- 仅支持 **纯文本** 输入（不含网页抓取）。
- **异步任务**：`POST /api/jobs` 创建任务，Worker 使用 **RQ + Redis** 消费队列。
- **数据持久化**：PostgreSQL 记录任务状态；音频文件写入共享卷 `audio-data`。
- **反向代理**：Nginx 对外暴露 HTTP，转发至 FastAPI。
- **模型预拉取**：Worker 启动时执行 `preload_model.py`，将指定 `repo_id` 下载到 `hf-cache` 卷（可通过环境变量覆盖）。

## 架构

```
用户 → Nginx :8080 → FastAPI (api)
                          ↓ 入队
                     Redis (队列)
                          ↓
                     RQ Worker → Kokoro 推理 → ffmpeg → MP3 → /data/audio
                          ↑
                     PostgreSQL（任务元数据）
```

## 环境要求

- Docker / Docker Compose
- 建议 Worker **≥ 4GB** 内存（PyTorch CPU + Kokoro）；首次拉模型需可访问 Hugging Face（或配置 `HF_TOKEN`）

## 快速开始

1. 复制环境变量模板：

   ```bash
   cp .env.example .env
   ```

   请修改 `.env` 中的 `POSTGRES_PASSWORD` 等敏感项。

2. 构建并启动：

   ```bash
   docker compose build
   docker compose up -d
   ```

3. 访问：

   - API 文档：`http://localhost:8080/docs`（端口由 `HTTP_PORT` 决定，默认 `8080`）
   - 健康检查：`GET /healthz`

4. 创建任务示例：

   ```bash
   curl -s -X POST http://localhost:8080/api/jobs \
     -H "Content-Type: application/json" \
     -d '{"text":"你好，这是一段测试。","voice":"zf_001","speed":1.0}'
   ```

5. 查询任务与下载音频：

   ```bash
   curl -s http://localhost:8080/api/jobs/<job_id>
   curl -L -o out.mp3 http://localhost:8080/api/jobs/<job_id>/audio
   ```

## 主要 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/jobs` | 提交文本，返回 `job_id` |
| GET | `/api/jobs/{id}` | 查询状态：`pending` / `running` / `succeeded` / `failed` |
| GET | `/api/jobs/{id}/audio` | 成功后可下载 MP3 |
| GET | `/healthz` | 存活探测 |

## 环境变量（摘要）

| 变量 | 说明 |
|------|------|
| `HTTP_PORT` | 宿主机映射端口，默认 `8080` |
| `POSTGRES_*` | 数据库库名、用户、密码 |
| `KOKORO_REPO_ID` | 默认 `hexgrad/Kokoro-82M-v1.1-zh` |
| `KOKORO_LANG_CODE` | 默认 `z`（中文） |
| `MAX_TEXT_CHARS` | 单次提交最大字符数 |
| `HF_TOKEN` | 可选，访问需授权的 HF 资源时使用 |

完整示例见 `.env.example`。

## 数据卷

- `postgres-data`：数据库
- `redis-data`：Redis AOF
- `audio-data`：生成的 MP3
- `hf-cache`：Hugging Face 模型缓存（**删除后下次会重新下载**）

## 目录说明

- `docker-compose.yml`：编排 Nginx / Postgres / Redis / api / worker
- `nginx/nginx.conf`：反代与超时配置
- `app/`：FastAPI、RQ 任务、Kokoro 推理与 `preload_model.py`

---

## 下一期计划（Roadmap）

以下按优先级排列，可在不破坏当前「文本闭环」的前提下迭代。

1. **网页朗读（URL）**  
   - 正文抽取（Readability / 可选无头浏览器用于复杂页面）  
   - 任务类型扩展：`source=text | url`，TTS 链路复用现有 Worker  

2. **简单 Web 控制台**  
   - 粘贴文本、选择音色/语速、展示任务列表与播放器  
   - 仍走现有 REST API，无需改核心推理逻辑  

3. **鉴权与配额**  
   - 用户体系（邮箱 / API Key）  
   - 按字符数或音频分钟数限流，为商业化打基础  

4. **可观测性与运维**  
   - 结构化日志、任务耗时指标、失败率告警  
   - Worker 水平扩展时的队列与存储一致性说明  

5. **可选对象存储**  
   - 将 MP3 上传 S3/R2，API 返回签名 URL，减轻单机磁盘压力  

---

## 远期规划：本地桌面应用（.exe）与内置模型

目标：提供 **Windows 可执行安装包**，用户 **无需自行安装 Docker/Python**，在本地完成文本（及后续 URL）转语音；**模型文件打包进应用或通过首次启动向导释放到本地目录**，实现完全离线或弱网可用（在许可允许范围内）。

### 技术方向（混合式开发）

- **推荐组合**：**Tauri 2** 或 **Electron** + 现有 Web 前端（Vue/React/Svelte 等）  
  - UI 层：Web 技术，迭代快、与后续 SaaS 页面可复用组件  
  - 原生层：调用本地进程、文件系统、系统托盘、自动更新  

- **推理后端嵌入方式（择一或组合）**  
  - **内嵌 Python 运行时**：安装包内含精简 Python + `kokoro`、`torch`（CPU）、`espeak-ng` 等依赖，由 Shell 启动 `tts_worker` 子进程，桌面壳通过 **本地 HTTP（如 127.0.0.1:随机端口）** 或 **stdin/stdout JSON** 通信  
  - **ONNX / 其他推理运行时**：若后续有官方或社区 ONNX 导出，可减小体积、去掉完整 PyTorch（需单独评估质量与维护成本）  

- **模型放置策略**  
  - **安装包内嵌**：首次安装即带 `Kokoro-82M-v1.1-zh`（注意安装包体积与更新策略）  
  - **首次启动下载**：引导用户选择缓存目录，下载到 `%LOCALAPPDATA%\YourApp\models\`，与当前 Docker 卷思路一致  
  - **许可与合规**：在应用内与文档中明确模型 **Apache-2.0** 及第三方依赖许可，商用场景建议法务复核  

### 与当前 SaaS 的关系

- **共享**：文本规范化、分段策略、ffmpeg 参数、音色列表、API 契约（可抽象为 OpenAPI）  
- **差异**：桌面版弱化 Postgres/Redis（可用 SQLite + 本地队列或同步小任务），云端版保留多租户与横向扩展  

---

## 许可说明

- 本项目代码以你仓库为准自行约定许可。  
- **Kokoro** 及 **`hexgrad/Kokoro-82M-v1.1-zh`** 权重请遵循其官方与 Hugging Face 页面声明（含 **Apache-2.0** 等）。  
- 分发桌面安装包时，请在「关于」或安装文档中列出所捆绑模型与依赖的许可证链接。
