## MYT_TG — Telegram 自动转发器

将你订阅的频道或群组中的新消息，自动转发到指定好友（或任意对话）。支持文本、链接、文档（如 PDF）等常见消息类型。基于用户账号（MTProto）实现，无需将机器人加入目标频道。

### 功能

- 监听多个来源频道/群组的新消息
- 自动转发到单个目标对话（好友/自己/群/频道）
- 支持文本、链接、媒体与文档（PDF 等）
- 支持“转发”模式（保留来源）或“复制”模式（不带来源）
- 可忽略自己发送的消息，避免循环
- 支持“无数据库模式”：使用 `SESSION_STRING` 存储会话，不在本地创建任何 `.session` 文件

### 需要的敏感信息（请自行准备）

- **API_ID / API_HASH**: 前往 `https://my.telegram.org` 登录后，在 API Development Tools 创建应用获取
- **PHONE_NUMBER**: 你的 Telegram 账号手机号（国际格式，例如 +852...），用于首次登录
- **TG_2FA_PASSWORD（可选）**: 若账号开启两步验证
- **SOURCE_CHATS**: 需要监听的来源聊天，支持 `@用户名`、`t.me` 链接或数值 ID（频道/超级群常见为 `-100xxxxxxxxxx`）
- **DESTINATION_PEER**: 你的好友（或任意目标对话）的 `@用户名` 或数值 ID

### 关于会话与“无数据库模式”

- 推荐使用 `SESSION_STRING`（字符串会话），不会在磁盘创建数据库文件，更易部署。
- 如何获取 `SESSION_STRING`：
  ```bash
  source .venv/bin/activate
  python scripts/login.py
  # 终端将打印一段长字符串，复制后写入你的 .env：
  # SESSION_STRING=粘贴刚才的字符串
  ```
- 若未配置 `SESSION_STRING`，程序会退回到本地 `.session` 文件（SQLite），已内置 WAL/busy_timeout 降低锁冲突。

### 快速开始

1. 安装依赖

```bash
bash scripts/install.sh
```

2. 复制并填写环境变量

```bash
cp .env.example .env
```

3. 首次登录并获取 `SESSION_STRING`

```bash
source .venv/bin/activate
python scripts/login.py
# 将打印的 SESSION_STRING 填入 .env 后可删除本地 session 文件（可选）
```

4. 运行服务

```bash
bash scripts/run.sh
```

### 后台运行与管理

- 单实例管理脚本：

```bash
bash scripts/manage.sh start    # 启动
bash scripts/manage.sh status   # 查看状态
bash scripts/manage.sh logs     # 实时日志
bash scripts/manage.sh stop     # 停止
```

- 如使用本地 session 并发生锁：

```bash
bash scripts/manage.sh stop
bash scripts/manage.sh cleanup-session
bash scripts/manage.sh start
```

### 配置说明（`.env`）

- `SESSION_STRING`: 设置后启用无数据库模式；未设置则用 `SESSION_NAME` 的 .session 文件
- `SOURCE_CHATS`: 多个来源用逗号分隔；支持 `@username`、`t.me/...` 或数值 ID（如 `-1001234567890`）
- `DESTINATION_PEER`: 目标对话 `@username` 或数值 ID
- `FORWARD_MODE`: `forward`（保留“转发自”）或 `copy`（复制成新消息）
- `SKIP_OWN_MESSAGES`: `true/false`，是否忽略自己发送的消息
- `LOG_LEVEL`: `DEBUG/INFO/WARNING/ERROR`

### 注意事项

- 使用用户账号监听消息需确保你已加入相应频道/群组。
- 若要转发到某位好友，请先与该好友至少聊过一次，以确保会话存在。
- 遵守 Telegram 使用条款，避免滥用导致封禁（例如过高频率转发）。

### 许可证

MIT
