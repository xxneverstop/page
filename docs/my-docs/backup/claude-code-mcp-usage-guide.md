# Claude Code MCP 全面指南

> 整理日期：2026-07-03 | 适用于 Claude Code CLI

---

## 1. MCP 是什么

**Model Context Protocol (MCP)** 是一个开放标准协议，由 Anthropic 提出并开源。它定义了 AI 应用（如 Claude Code）与外部工具、数据源、API 服务之间的标准化通信方式。

**核心概念：**

| 概念 | 说明 |
|------|------|
| **MCP 服务器** | 一个暴露 "工具 (tools)" 或 "资源 (resources)" 的进程或服务。Claude Code 可以调用这些工具来完成各种任务 |
| **MCP 客户端** | Claude Code 本身，根据用户需求自动选择合适的 MCP 工具并调用 |
| **工具 (Tools)** | MCP 服务器暴露的功能单元。每个工具有名称、描述、输入参数 schema。Claude 基于这些描述决定何时调用哪个工具 |

**MCP 解决的核心问题**：告别碎片化的工具集成方式。过去每个 AI 工具/API 都需要自定义集成代码；MCP 提供了统一的接口标准，任何 MCP 兼容的客户端都可以连接任何 MCP 服务器。

---

## 2. 添加/配置 MCP 服务器

### 2.1 通过 `claude mcp add` 命令添加（推荐）

这是官方推荐的方式，自动处理配置文件格式。

**基本语法：**

```bash
claude mcp add <server-name> [options] -- <command> [args...]
```

`--` 之后的部分是启动 MCP 服务器的实际命令。

**选择作用域：**

| 作用域 | 命令参数 | 配置文件 | 说明 |
|--------|----------|----------|------|
| **user** (全局) | `-s user` | `~/.claude.json` 的 `mcpServers` 段 | 所有项目可用 |
| **project** (项目级) | `-s project` | `.mcp.json` (项目根目录) | 可提交 Git 共享给团队 |
| **local** (本地) | `-s local` (默认) | `~/.claude.json` 的项目条目下 | 仅当前项目，不提交 Git |

**传输方式：**

```bash
# stdio (默认) — 本地进程
claude mcp add my-server -- node /path/to/server.js

# HTTP — 远程服务器
claude mcp add my-server --transport http https://example.com/mcp

# SSE (旧版远程传输，逐步被 HTTP 取代)
claude mcp add my-server --transport sse https://api.example.com/sse
```

**带环境变量：**

```bash
claude mcp add my-server \
  -e API_KEY=sk-abc123 \
  -e DATABASE_URL=postgres://localhost/mydb \
  -- npx -y @some/mcp-server
```

### 2.2 手动编辑配置文件

**项目级配置 `.mcp.json`：**

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/allowed/path"],
      "env": {}
    },
    "my-api": {
      "type": "http",
      "url": "https://api.example.com/mcp",
      "headers": {
        "Authorization": "Bearer ${MY_TOKEN}"
      }
    }
  }
}
```

**用户级配置 `~/.claude.json`：**

```json
{
  "mcpServers": {
    "my-global-server": {
      "command": "python",
      "args": ["/path/to/server.py"],
      "env": {
        "PYTHONUNBUFFERED": "1"
      }
    }
  }
}
```

**作用域优先级**：`project` > `local` > `user`。当同一名称的服务器在多个作用域存在时，更精确的作用域优先。

### 2.3 从 Claude Desktop 导入

如果已在 Claude Desktop 中配置了 MCP 服务器，可以直接导入：

```bash
claude mcp add-from-claude-desktop
```

---

## 3. MCP 服务器传输类型

| 传输类型 | 配置 `type` | 通信方式 | 适用场景 | 延迟 |
|----------|-------------|----------|----------|------|
| **stdio** | `"stdio"` (默认) | stdin/stdout JSON-RPC | 本地工具、自定义服务器、npm 包 | < 50ms |
| **HTTP** | `"http"` | HTTP POST/Response | 远程 API 服务、云服务、无状态交互 | 80-250ms |
| **SSE** | `"sse"` | HTTP 流式 (Server-Sent Events) | 远程流式服务（旧版，逐步被 HTTP 取代） | 100-300ms |
| **WebSocket** | `"ws"` | 双向实时 WebSocket | 实时推送、双向通信 | 低 |

**各传输类型配置示例：**

```json
{
  "mcpServers": {
    "stdio-server": {
      "command": "node",
      "args": ["server.js"]
    },
    "http-server": {
      "type": "http",
      "url": "https://api.example.com/mcp"
    },
    "sse-server": {
      "type": "sse",
      "url": "https://old-api.example.com/sse"
    },
    "ws-server": {
      "type": "ws",
      "url": "wss://realtime.example.com/mcp"
    }
  }
}
```

**推荐**：新项目优先使用 **stdio**（本地）或 **HTTP**（远程）。SSE 正在被 Streamable HTTP 协议取代。

---

## 4. 管理 MCP 服务器

### 常用管理命令

```bash
# 列出所有已配置的 MCP 服务器及健康状态
claude mcp list

# 查看指定服务器详情
claude mcp get <server-name>

# 删除服务器
claude mcp remove <server-name> -s user     # 从全局删除
claude mcp remove <server-name> -s project  # 从项目配置删除
```

### 在活动会话中管理

在 Claude Code 会话中输入 `/mcp` 命令，可以：

- 查看当前会话中已连接的所有 MCP 服务器
- 重新连接断开的服务器
- 查看每个服务器暴露的工具列表

### 启用/禁用

目前 `claude mcp` 命令没有直接的 `enable/disable` 功能。可以通过以下方式实现：

- **临时禁用**：在会话中使用 `/mcp` 查看状态，断开不需要的连接
- **永久禁用**：从配置文件中删除对应条目，或重命名服务器名称使其不会被自动加载

---

## 5. 使用场景示例

### 5.1 文件系统操作

```bash
# 允许 Claude 在指定目录内读写文件
claude mcp add filesystem -- npx -y @modelcontextprotocol/server-filesystem /workspace/allowed-dir
```

### 5.2 数据库连接

**PostgreSQL：**

```bash
claude mcp add postgres -- npx -y @modelcontextprotocol/server-postgres
```

配置文件方式：

```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres"],
      "env": {
        "POSTGRES_CONNECTION_STRING": "postgresql://user:pass@localhost:5432/mydb"
      }
    }
  }
}
```

**SQLite：**

```bash
claude mcp add sqlite -- npx -y @modelcontextprotocol/server-sqlite /path/to/database.db
```

### 5.3 浏览器自动化

```bash
# 使用 Playwright
claude mcp add playwright -- npx @anthropic-ai/mcp-server-playwright@latest

# 使用 Puppeteer
claude mcp add puppeteer -- npx @anthropic-ai/mcp-server-puppeteer@latest
```

### 5.4 GitHub API

```bash
# 方式一：本地 stdio 服务器
claude mcp add github -- npx -y @modelcontextprotocol/server-github

# 方式二：远程 HTTP（推荐，自动 OAuth 认证）
claude mcp add github --transport http https://api.githubcopilot.com/mcp/
```

### 5.5 其他服务

```bash
# Slack
claude mcp add slack -- npx -y @modelcontextprotocol/server-slack

# Notion
claude mcp add notion --transport http https://mcp.notion.com/mcp
```

### 5.6 Docker 容器作为 MCP 服务器

```bash
claude mcp add my-server -- docker run -i --rm \
  -e API_KEY=value \
  some-image:latest
```

注意：`-i` (交互模式) 对于 stdio 传输是必需的；`--rm` 确保容器退出后自动清理。

### 5.7 Python 包

```bash
# 使用 uvx（Python 生态的 npx）
claude mcp add my-tool -- uvx some-mcp-package

# 或直接使用 Python
claude mcp add my-tool -- python /path/to/server.py
```

---

## 6. 环境变量和参数传递

### 通过命令行传递

```bash
claude mcp add my-server \
  -e API_KEY=sk-abc123 \
  -e DB_URL=postgres://localhost/mydb \
  -- npx -y @some/server
```

### 在配置文件中设置

```json
{
  "mcpServers": {
    "my-server": {
      "command": "npx",
      "args": ["-y", "@some/server"],
      "env": {
        "API_KEY": "sk-abc123",
        "DB_URL": "postgres://localhost/mydb"
      }
    }
  }
}
```

### HTTP 服务器添加请求头

```bash
claude mcp add my-api --transport http https://api.example.com/mcp \
  --header "Authorization:Bearer your-token"
```

```json
{
  "mcpServers": {
    "my-api": {
      "type": "http",
      "url": "https://api.example.com/mcp",
      "headers": {
        "Authorization": "Bearer your-token"
      }
    }
  }
}
```

### 最佳实践

- **不将密钥提交到 Git**：项目级 `.mcp.json` 中可以引用环境变量，实际值放在 `.env` 文件中
- **使用 secret 管理工具**：对于团队场景，考虑使用外部密钥管理服务
- **最少权限原则**：为 MCP 服务器提供仅满足需求的最低权限凭据

---

## 7. 权限和安全

### 7.1 Claude Code 内建权限系统

在 `settings.json` 中可以配置允许和拒绝规则：

```json
{
  "permissions": {
    "allow": ["mcp__*"],
    "deny": ["mcp__filesystem__write"]
  }
}
```

注意：内建的 `deny` 规则对部分工具有限，主要作用是抑制提示而非真正的安全边界。

### 7.2 MCP 工具审批流程

当 Claude 尝试调用 MCP 工具时，Claude Code 会：

1. 检查 `permissions.allow` 列表 — 匹配则自动批准
2. 检查 `permissions.deny` 列表 — 匹配则自动拒绝
3. 都不匹配时：弹窗询问用户是否批准

用户可以在会话中记忆批准决定，后续相同工具调用不再询问。

### 7.3 企业级策略控制 (Managed MCP)

Anthropic 为企业提供了托管式 MCP 控制：

| 机制 | 说明 |
|------|------|
| `managed-mcp.json` | 通过 MDM/GPO 部署的独占服务器列表，用户无法自行添加 |
| `allowedMcpServers` / `deniedMcpServers` | 基于 URL、命令或名称的策略过滤 |
| `allowManagedMcpServersOnly` | 锁定仅允许托管服务器 |
| `allowManagedPermissionRulesOnly` | 锁定权限规则仅来自托管来源 |
| `allowManagedHooksOnly` | 限制 hooks 仅来自批准来源 |
| `disableBypassPermissionsMode` | 禁止绕过权限提示模式 |

### 7.4 社区安全工具

由于内建权限系统的局限，社区开发了多种增强方案：

- **tool-guard** (`npm: tool-guard`)：基于 PreToolUse hook 的强制权限系统，支持 glob 模式匹配
- **AgentLock** (`npm: @idevelopers/agentlock`)：提供"权限胶囊"，控制文件、shell 命令、密钥读取、网络出口等
- **cc-setup** (`GitHub: cc-deck/cc-setup`)：交互式 CLI，集中管理 MCP 服务器/插件/权限

### 7.5 安全最佳实践

1. **版本锁定** — 永远不要使用 `@latest` 或 `main`，指定确切版本号
2. **校验验证** — `sha256sum <mcp-binary>` 匹配发布校验值
3. **只读凭据** — 数据库使用只读账号，避免生产凭据
4. **PreToolUse hooks** — 作为内建权限之外的二级拦截层
5. **密钥远离项目目录** — 使用外部密钥管理
6. **监控 MCP 使用** — 通过 OpenTelemetry 导出（`OTEL_LOG_TOOL_DETAILS=1`）

---

## 8. 调试和故障排查

### 8.1 诊断命令

| 命令/操作 | 说明 |
|-----------|------|
| `/doctor` | 在 Claude Code 会话中运行，检查整体健康状态 |
| `claude mcp list` | 列出所有服务器及健康状态 |
| `/mcp` | 在会话中管理 MCP 连接和查看工具列表 |

### 8.2 常见问题及解决

**"MCP error -32000: Connection closed"** — 最常见错误：

| 原因 | 解决方案 |
|------|----------|
| **stdout 污染** | MCP stdio 传输使用 stdout 传递 JSON-RPC 消息。任何 `console.log()` / `print()` 都会破坏协议流。用 `console.error()` 或 `sys.stderr.write()` 输出日志 |
| **Progress 通知 Bug** | Claude Code 注入 `_meta.progressToken` 但未注册处理者，导致合规服务器断开连接。在自定义 MCP 服务器中禁用进度通知 |
| **Windows + npx 问题** | `npx` 在 Windows 上是 `.cmd` 批处理脚本，需要 `cmd.exe` 支持。用 `cmd /c npx -y <package>` 包装 |
| **PATH 环境问题** | GUI 应用启动的 Claude Code 子进程不继承 shell PATH（特别是 nvm）。使用绝对路径或在配置中显式设置环境变量 |
| **服务器过早退出** | Node.js 服务器需要调用 `process.stdin.resume()` 防止进程在初始化完成后退出 |

**Windows 专用修复：**

```json
{
  "mcpServers": {
    "my-server": {
      "command": "cmd",
      "args": ["/c", "npx", "-y", "@modelcontextprotocol/server-github"]
    }
  }
}
```

**"Connected but no tools appear"**：
- 服务器启动时需要特定 flags（如 `--enable-write`）
- 会话需要重启才能看到新服务器
- 运行 `/mcp reconnect`

### 8.3 检查服务器日志

```bash
# macOS
tail -f ~/Library/Logs/Claude/mcp*.log

# Linux
tail -f ~/.claude/logs/mcp*.log

# Windows (PowerShell)
Get-Content "$env:APPDATA\Claude\Logs\mcp*.log" -Tail 50
```

### 8.4 手动测试 MCP 服务器

在终端中直接运行配置中的命令，看是否能正常启动：

```bash
npx -y @modelcontextprotocol/server-filesystem /allowed/path
```

如果手动运行正常但在 Claude Code 中失败，通常是环境变量或 PATH 问题。

---

## 9. IDE 集成中的 MCP 支持

### 9.1 VS Code

- 通过 **Claude Code VS Code 扩展** 使用 MCP 服务器
- 项目级 `.mcp.json` 配置完全兼容
- 可在 VS Code 设置中管理 MCP 连接

### 9.2 JetBrains IDE

自 **2025.2 版本起**，JetBrains IDE（IntelliJ IDEA, CLion, GoLand, DataGrip, PhpStorm, Rider 等）内置 MCP Server 插件（默认启用）。

**暴露的工具类型：**

| 工具 | 功能 |
|------|------|
| `execute_run_configuration` | 运行配置的启动/调试 |
| `get_run_configurations` | 列出可用的运行配置 |
| `get_file_problems` | 运行代码检查 |
| `get_project_dependencies` | 列出项目依赖 |
| `create_new_file` | 创建新文件 |
| `find_files_by_glob` | 按 glob 模式搜索文件 |
| `open_file_in_editor` | 在 IDE 编辑器中打开文件 |
| `reformat_file` | 格式化代码 |
| `replace_text_in_file` | 查找替换文本 |
| `search_in_files_by_regex` | 正则搜索 |
| `rename_refactoring` | 重命名重构 |
| `execute_terminal_command` | 在 IDE 终端执行命令 |

**配置步骤：**

1. 打开 **Settings → Tools → MCP Server**
2. 启用 MCP Server
3. 点击 **Auto-Configure** 选择目标客户端（Claude Code / VS Code / Cursor 等）
4. 重启客户端生效

**"Brave Mode"（无确认执行模式）**：在 Settings → Tools → MCP Server → Command execution 中启用，允许 AI 客户端无需用户确认即可执行命令。

### 9.3 Claude Code 插件/Plugin 市场

自 Claude Code v2 起，引入插件系统：

```bash
claude plugins install <plugin-name>
```

Claude Code 插件可以像 MCP 服务器一样暴露工具，同时还能：
- 定义自定义 slash 命令（skills）
- 管理自己的生命周期和依赖
- 在特定 session 事件上触发 hooks

---

## 10. 工具搜索 (Tool Search) — 上下文优化

当一个项目配置了大量 MCP 服务器（导致工具定义占用大量上下文）时，可以启用 **Tool Search**：

- **功能**：动态加载当前任务需要的工具定义，而不是一次性加载所有工具
- **效果**：从 ~72,000 tokens 减少到 ~8,700 tokens（减少 85% 上下文消耗）
- **要求**：Claude Sonnet 4 或 Opus 4 模型

```bash
# 自动模式（默认）：当 MCP 工具超过上下文 10% 时激活
ENABLE_TOOL_SEARCH=auto claude

# 自定义阈值
ENABLE_TOOL_SEARCH=auto:5 claude

# 始终启用
ENABLE_TOOL_SEARCH=true claude

# 禁用
ENABLE_TOOL_SEARCH=false claude
```

---

## 11. 自定义 MCP 服务器开发

### Node.js / TypeScript 版本

使用 `@modelcontextprotocol/sdk`：

```typescript
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new Server({
  name: "my-custom-server",
  version: "1.0.0",
}, {
  capabilities: { tools: {} },
});

server.setToolHandler({
  name: "greet",
  description: "Greet someone",
  inputSchema: {
    type: "object",
    properties: {
      name: { type: "string" },
    },
    required: ["name"],
  },
}, async (request) => {
  const { name } = request.params.arguments;
  return {
    content: [{ type: "text", text: `Hello, ${name}!` }],
  };
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

### Python 版本

使用 `mcp` 包：

```python
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

server = Server("my-custom-server")

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="greet",
            description="Greet someone",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                },
                "required": ["name"],
            },
        )
    ]

@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict
) -> list[types.TextContent]:
    return [types.TextContent(type="text", text=f"Hello, {arguments['name']}!")]

async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream, write_stream,
            InitializationOptions(
                server_name="my-custom-server",
                server_version="1.0.0",
            ),
        )
```

### 多种传输方式支持

自定义服务器可以同时支持 stdio 和 HTTP：

```typescript
// Stdio 模式
const stdioTransport = new StdioServerTransport();
await server.connect(stdioTransport);

// HTTP 模式
import { HttpServerTransport } from "@modelcontextprotocol/sdk/server/http.js";
const httpTransport = new HttpServerTransport({ port: 3000 });
await server.connect(httpTransport);
```

---

## 关键总结

1. **使用 `claude mcp add` 命令**，而非手动编辑配置文件
2. **选择合适的作用域**：团队共享用 `-s project`（生成 `.mcp.json`），个人全局用 `-s user`
3. **stdio 传输适合本地工具**，HTTP 传输适合远程服务
4. **启用 Tool Search** 可在多 MCP 服务器场景下节省大量上下文
5. **安全方面**：内建权限系统有限，生产环境建议配合社区工具或企业级 Managed MCP
6. **调试三连**：`/doctor` → `claude mcp list` → 手动测试命令
7. **JetBrains IDE 2025.2+** 和 **VS Code** 原生支持 MCP，可双向集成

---

*本指南基于 2025-2026 年的官方文档和社区资源整理。*

**参考资源：**
- Claude Code 官方文档: https://code.claude.com/docs
- MCP 协议规范: https://modelcontextprotocol.io
- JetBrains MCP: https://www.jetbrains.com/help/idea/mcp-server.html
- Claude Code GitHub Issues: https://github.com/anthropics/claude-code/issues
