## MYT_TG — Telegram 自动转发器

将你订阅的频道或群组中的新消息，自动转发到指定好友（或任意对话）。支持文本、链接、文档（如 PDF）等常见消息类型。基于用户账号（MTProto）实现，无需将机器人加入目标频道。

### 功能

- 监听多个来源频道/群组的新消息
- 自动转发到单个目标对话（好友/自己/群/频道）
- 支持文本、链接、媒体与文档（PDF 等）
- 支持“转发”模式（保留来源）或“复制”模式（不带来源）
- 可忽略自己发送的消息，避免循环

### 需要的敏感信息（请自行准备）

- **API_ID / API_HASH**: 前往 `https://my.telegram.org` 登录后，在 API Development Tools 创建应用获取
- **PHONE_NUMBER**: 你的 Telegram 账号手机号（国际格式，例如 +852...），用于首次登录
- **TG_2FA_PASSWORD（可选）**: 若账号开启两步验证
- **SOURCE_CHATS**: 需要监听的来源聊天，支持 `@用户名`、`t.me` 链接或数值 ID（频道/超级群常见为 `-100xxxxxxxxxx`）
- **DESTINATION_PEER**: 你的好友（或任意目标对话）的 `@用户名` 或数值 ID

> 提示：如果你无法确定 ID，可使用下文的“解析与查看 ID”脚本来获取。

### 快速开始

1. 克隆/进入项目目录（本仓库已初始化）

2. 安装 Python 依赖与虚拟环境

```bash
bash scripts/install.sh
```

3. 复制并填写环境变量

```bash
cp .env.example .env
# 按注释填写 API_ID, API_HASH, PHONE_NUMBER, SOURCE_CHATS, DESTINATION_PEER 等
```

4. 首次登录授权（交互式输入验证码）

```bash
source .venv/bin/activate
python scripts/login.py
```

5. 解析与查看 ID（可选，帮助你获取 `SOURCE_CHATS`/`DESTINATION_PEER`）

```bash
# 解析任意 @用户名 或 t.me 链接，输出数值 ID 和基本信息
python scripts/resolve.py --peer @some_channel
python scripts/resolve.py --peer https://t.me/some_user

# 列出你的会话（前 200 个），查看名称与 ID
python scripts/resolve.py --list
```

6. 运行转发服务

```bash
bash scripts/run.sh
```

### 后台运行

- 简单方式：

```bash
nohup bash scripts/run.sh > logs/run.out 2>&1 &
```

- 或者将其配置为 macOS `launchd` 任务（可根据需要自行添加）。

### 配置说明（`.env`）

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
