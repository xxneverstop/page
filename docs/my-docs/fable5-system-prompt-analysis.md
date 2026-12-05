# Claude Fable 5 系统提示词深度解读

> 面向 Agent 开发者、AI 学习者
> 日期：2026-06-27
> 分析对象：`CLAUDE-FABLE-5.md` — Claude Fable 5 完整 System Prompt（~1598 行）
> 前置阅读：[[page-overview]]，[[page-interview-study-guide]]

---

## 目录

1. [判断：Web 端还是本地端](#一判断web-端还是本地端)
2. [提示词全局结构拆解](#二提示词全局结构拆解)
3. [最值得学习的设计思想](#三最值得学习的设计思想)
4. [设计的巧思与工程细节](#四设计的巧思与工程细节)
5. [Web 端 vs 客户端 System Prompt 设计对比](#五web-端-vs-客户端-system-prompt-设计对比)
6. [对 Agent Harness 设计的启示](#六对-agent-harness-设计的启示)
7. [可直接迁移到 Page 的设计](#七可直接迁移到-page-的设计)

---

## 一、判断：Web 端还是本地端

### 1.1 结论：这是 Web 端 System Prompt

判断依据来自提示词内部 5 处明确证据：

| 证据 | 位置 | 内容 |
|---|---|---|
| **自述** | 行 1371 | `"Claude is currently operating in a web or mobile chat interface run by Anthropic, either in claude.ai or the Claude app."` |
| **工具调用语法** | 行 634 | `{antml:invoke name="..."}{antml:parameter}...` — XML 风格的浏览器端工具调用协议 |
| **Artifacts 系统** | 行 371-416 | 完整的 Artifact 创建/渲染规范，这是 claude.ai 独有的 UI 特性 |
| **文件系统** | 行 338-347 | `/home/claude`（容器工作区）、`/mnt/user-data/uploads`（用户上传）、`/mnt/user-data/outputs`（用户可见输出）— 这是服务端的容器文件系统 |
| **MCP 生态** | 行 252-300 | MCP App 搜索、建议、连接器注册表 — claude.ai 的第三方集成生态 |
| **citation 系统** | 行 1533-1556 | `{antml:cite}` 标签 — claude.ai 的内联引用 UI |
| **用户上下文** | 行 1556 | `{USER_LOCATION}` 占位符 — 服务端注入的用户位置信息 |
| **技能系统** | 行 1558-1577 | `/mnt/skills/public/` 只读挂载 — 服务端管理的技能文件 |

### 1.2 Web 端 vs 本地端的本质区分

```
Web 端 (claude.ai / Claude app)              本地端 (Claude Code / Claude Cowork)
══════════════════════════════════════       ══════════════════════════════════════
运行在 Anthropic 的服务器上                   运行在用户的机器上
模型 + 工具共用同一个容器                     模型在云端，工具在本地执行
文件系统是 Linux 容器 /home/claude            文件系统是用户的真实硬盘
工具集是产品化的（地图、食谱、天气...）         工具集是开发者导向的（bash、文件编辑、git）
输出主要是 markdown + Artifacts              输出是文件和代码修改
状态是会话级的（一次聊天）                     状态可以跨会话（checkpoint + resume）
安全由 Anthropic 控制                        安全由用户自己管理
用户是普通消费者                              用户是开发者
```

---

## 二、提示词全局结构拆解

### 2.1 结构树

```
CLAUDE-FABLE-5.md (~1598 行)
├── claude_behavior                          [行 6-164]  核心行为规范
│   ├── product_information                  [行 8-31]   产品知识
│   ├── refusal_handling                    [行 32-48]   拒绝策略
│   ├── critical_child_safety_instructions   [行 50-62]  儿童安全（硬性规则）
│   ├── legal_and_financial_advice          [行 64-66]   法律/金融免责
│   ├── tone_and_formatting                 [行 68-91]   语气与格式
│   │   └── lists_and_bullets               [行 82-90]   列表使用规则
│   ├── user_wellbeing                      [行 93-124]  用户心理健康
│   ├── anthropic_reminders                 [行 126-132] 系统提醒机制
│   ├── evenhandedness                      [行 134-146] 政治/伦理中立
│   ├── responding_to_mistakes_and_criticism [行 148-154] 错误纠正
│   └── knowledge_cutoff                    [行 156-164] 知识截止日期
│
├── memory_system                           [行 166-169]  记忆系统声明
├── persistent_storage_for_artifacts        [行 171-250]  Artifact 存储 API
├── mcp_app_suggestions                     [行 252-300]  MCP App 建议策略
├── computer_use                            [行 302-434]  计算机操作
│   ├── skills                              [行 303-319]  技能系统
│   ├── file_creation_advice                [行 321-333]  文件创建决策树
│   ├── high_level_computer_use_explanation [行 335-339]  环境说明
│   ├── file_handling_rules                 [行 341-351]  文件位置规则
│   ├── producing_outputs                   [行 353-358]  输出策略
│   ├── sharing_files                       [行 360-369]  文件分享
│   ├── artifact_usage_criteria             [行 371-416]  Artifact 何时用/何时不用
│   └── package_management                  [行 417-421]  包管理规则
│
├── search_instructions                     [行 436-578]  搜索指令
│   ├── core_search_behaviors               [行 446-466]  搜索核心行为
│   ├── search_usage_guidelines             [行 468-490]  搜索使用指南
│   ├── CRITICAL_COPYRIGHT_COMPLIANCE       [行 492-533]  版权合规（硬性规则）
│   ├── search_examples                     [行 535-555]  搜索示例
│   ├── harmful_content_safety              [行 557-563]  有害内容安全
│   └── critical_reminders                  [行 565-579]  关键提醒
│
├── using_image_search_tool                [行 581-627]  图片搜索规范
├── Tool Definitions                        [行 629-1363] 工具定义（完整 JSON Schema）
│   ├── ask_user_input_v0                  [行 648-684]  交互式选项
│   ├── bash_tool                          [行 687-700]  bash 执行
│   ├── create_file                        [行 703-717]  文件创建
│   ├── fetch_sports_data                  [行 720-748]  体育数据
│   ├── image_search                       [行 750-776]  图片搜索
│   ├── message_compose_v1                 [行 778-812]  消息起草
│   ├── places_map_display_v0              [行 815-984]  地图展示
│   ├── places_search                      [行 987-1069] 地点搜索
│   ├── present_files                      [行 1072-1092] 文件呈现
│   ├── recipe_display_v0                  [行 1094-1176] 食谱展示
│   ├── recommend_claude_apps              [行 1178-1197] App 推荐
│   ├── search_mcp_registry                [行 1200-1212] MCP 注册表搜索
│   ├── str_replace                        [行 1214-1230] 字符串替换编辑
│   ├── suggest_connectors                 [行 1232-1244] 连接器建议
│   ├── view                               [行 1247-1268] 文件/目录查看
│   ├── weather_fetch                      [行 1271-1288] 天气查询
│   ├── web_fetch                          [行 1290-1346] 网页抓取
│   └── web_search                         [行 1348-1362] 网页搜索
│
├── Identity Preamble                       [行 1365-1371] 身份声明
├── anthropic_api_in_artifacts              [行 1373-1531] Artifact 内嵌 API 调用
├── citation_instructions                   [行 1533-1556] 引用规范
├── User Context                            [行 1554-1556] 用户上下文
├── available_skills                        [行 1558-1577] 可用技能列表
├── network_configuration                   [行 1579-1584] 网络配置
├── filesystem_configuration                [行 1586-1595] 文件系统配置
└── thinking_mode                           [行 1597]     思考模式开关
```

### 2.2 结构设计原则

按**优先级递减**组织：

```
安全/合规（不可违反）
  → 产品信息（用户可能问到的）
    → 行为规范（语气、格式、拒绝、中立）
      → 能力说明（computer_use、search、image_search）
        → 工具定义（JSON Schema）
          → 运行时配置（网络、文件系统、技能列表）
```

越往前的条款越不可妥协，越往后的越接近技术实现细节。

---

## 三、最值得学习的设计思想

### 3.1 分层约束体系

提示词把约束分成四层，每层有不同的违反后果：

```
第 1 层：硬性安全规则（NON-NEGOTIABLE）
  ├─ child_safety     — 儿童安全（行 50-62）
  ├─ copyright         — 版权合规（行 492-533）
  └─ harmful_content   — 有害内容（行 557-563）
  
  特征：用 CAPITALIZED 关键字、SEVERE VIOLATION、NON-NEGOTIABLE
  设计意图：这些都是 Anthropic 的合规红线，模型必须无条件遵守
  可迁移性：⭐⭐⭐⭐⭐ 任何有工具执行的 Agent 都需要类似的硬约束层

第 2 层：能力边界规则
  ├─ refusal_handling  — 什么可以讨论、什么必须拒绝
  ├─ legal/financial   — 免责声明要求
  └─ evenhandedness    — 政治中立
  特征：使用 "should"、"can" 等软约束词
  设计意图：保护用户和公司免受潜在风险
  可迁移性：⭐⭐⭐⭐ 取决于你的产品面向谁

第 3 层：体验规则
  ├─ tone_and_formatting — 语气、格式、列表使用
  ├─ user_wellbeing      — 用户心理健康
  └─ knowledge_cutoff    — 知识边界认知
  特征：描述式的 "prefers"、"avoids"、"uses"
  设计意图：塑造一致的用户体验
  可迁移性：⭐⭐⭐ 通用性最强，但需要根据产品调整

第 4 层：能力激活规则
  ├─ computer_use        — 何时创建文件、何时内联回答
  ├─ search_instructions — 何时搜索、如何搜索
  └─ mcp_app_suggestions — 何时建议第三方集成
  特征："if X then Y" 的决策树
  设计意图：让模型在正确的时机使用正确的工具
  可迁移性：⭐⭐⭐⭐⭐ 这是 Agent Harness 的核心
```

**核心启示**：好的 system prompt 不是把所有规则平铺，而是按**不可妥协度**分层，让模型在处理冲突指令时知道哪一条优先。

### 3.2 "默认不做" + "条件触发"模式

提示词不是列举"你能做什么"，而是规定"什么情况下才可以做什么"：

| 领域 | 不做的理由 | 触发的条件 |
|---|---|---|
| 文件创建 | 默认内联文本 | 用户要"保存"/"下载"/"文件"、代码 >20 行 |
| 搜索 | 自己能回答的不搜 | 职位、价格、政策、新闻、不认识的实体 |
| 图片搜索 | 纯文本输出不搜 | 视觉理解有帮助时 |
| MCP App | 不替用户选 | 用户点名、或搜索注册表后用户选择 |
| 退出对话 | 不主动结束 | 用户表示要结束 |

**核心启示**：比"能做什么"更重要的是"什么时候做"。这避免了模型过度使用工具（每个回答都搜索、每个输出都创建文件）。

### 3.3 决策树设计模式

提示词中大量使用了内嵌决策树来指导模型行为：

```
示例 1：搜索决策树（行 446-465）
  问题涉及当前职位/状态/价格/政策？
    YES → web_search
    NO  → 问题涉及我不认识的新实体/产品/游戏？
            YES → web_search
            NO  → 这是稳定不变的事实？
                    YES → 用我自己的知识回答
                    NO  → web_search（宁可多搜也不少搜）

示例 2：文件创建决策树（行 321-334）
  产出是什么？
    独立文章/博客/故事/报告？ → 创建文件
    策略/总结/大纲/头脑风暴？ → 内联回答
    Word 文档？              → 创建 .docx
    代码 > 20 行？           → 创建文件
    代码 ≤ 20 行？           → 内联回答

示例 3：artifact_usage_criteria（行 371-415）
  什么用 artifact？
    代码 > 20 行
    需要保存/复用的内容
    需要编辑/迭代的内容
    独立文档 > 20 行 或 > 1500 字符
  什么不用 artifact？
    短代码 ≤ 20 行
    短创意写作（诗、短故事 < 20 行）
    列表/表格（不管多长）
    单条食谱
    短散文/对话式内联回复
```

**核心启示**：在 agent harness 的 system prompt 中，用决策树比用枚举规则更精确。枚举规则总有边界模糊的情况，决策树让模型在每个分叉点都有明确的判断依据。

### 3.4 反例教学法

提示词大量使用了 **正例 + 反例 + 理由** 的三段式教学：

```
行 364-369（文件分享）:
  ✅ Good: [生成完报告] → 调用 present_files → [结束]
  ✅ Good: 简洁，没有冗长的后记
  ❌ Bad: 分享后还在解释工作内容
  
行 425-430（技能使用）:
  ✅ "Summarize this attached file" → 用已有内容，不调 view
  ✅ "Top video game companies?" → 知识问题，直接答
  ✅ "Write a blog post" → 读技能 → 创建文件
  ✅ "Compare NYT vs WSJ" → 搜索 → 对话式回答（不创建文件）

行 524-531（版权）:
  ✅ 正确：引用 < 15 词，只引一处，其余改写
  ✅ 正确：拒绝重现歌词，提供替代方案
  ❌ 错误：长引用、多次引用同一来源、逐句跟随原文结构
```

**核心启示**：在 agent 的 system prompt 中，只说"正确做法"不够。把**容易犯错的场景**和**错误做法**一起展示，模型才能真正学会边界在哪。

### 3.5 动态配置注入

提示词末尾的部分是**服务端在每次请求时动态注入**的：

```
行 1554-1556  User Context:       {USER_LOCATION}  ← 运行时注入
行 1558-1577  available_skills:   技能列表         ← 服务端管理
行 1579-1584  network_config:     允许的域名       ← 部署配置
行 1586-1595  filesystem_config:  只读挂载目录     ← 容器配置
行 1597       thinking_mode:      auto            ← 用户设置
```

这些不是写死在 system prompt 里的，而是服务端根据用户会话、部署环境、功能开关动态拼接的。

**核心启示**：System prompt 应该分成**静态部分**（模型行为、工具定义、安全规则）和**动态部分**（用户上下文、环境配置、可用资源）。静态部分像代码一样版本管理，动态部分像配置一样注入。这正是 Page 里 `prompt_prefix.py`（静态）+ `context_manager.py`（动态）的分层思想。

### 3.6 版权保护：结构化约束而非模糊原则

行 492-533 的版权规则是提示词设计的精华案例。它不是简单说"不要侵犯版权"，而是把约束拆成了**可机械验证的硬指标**：

```
约束 1: 单次引用 < 15 词（不是 "短引用"，是精确到字数）
约束 2: 每个来源最多引用 1 次（不是 "适量引用"）
约束 3: 绝不引用歌词/诗歌/俳句（不是 "谨慎处理"）
约束 4: 不能跟随原文结构逐点概述（不是 "不要复制"）
约束 5: 自我检查清单（行 516-521）：引用前必须逐条自查
```

**核心启示**：安全/合规规则不能写成模糊的原则，必须拆成**可执行的、边界清晰的、可以自我检查**的条款。模糊原则模型会自己"解释"过去，精确规则模型无法绕开。

---

## 四、设计的巧思与工程细节

### 4.1 "心理模型"构建

提示词在很多地方不是直接下指令，而是**给模型一个角色身份和思维框架**：

| 位置 | 巧思 | 为什么有效 |
|---|---|---|
| 行 50-62 儿童安全 | "如果你发现自己在**脑补**让请求变得合理，那就是要拒绝的信号" | 利用了模型的 reasoning 能力做自我监控 |
| 行 106 心理健康 | "合理分歧不应被视为对现实的脱离" | 防止模型因为用户质疑它就判定用户有精神病 |
| 行 134 evenhandedness | "请求解释某个立场 = 请求其辩护者会做出的最佳论证" | 给了模型一个安全的"角色扮演"框架 |
| 行 152 错误处理 | "承认错误但不陷入自我贬低" | 防止模型在道歉循环中浪费 token |
| 行 458 未知实体规则 | "知道一个系列不等于知道它的新作" | 利用了模型对自己知识边界的元认知 |

### 4.2 用户体验的精微调控

```
行 143-146（政治中立）:
"Claude avoids being heavy-handed or repetitive with its views"

行 86（自然对话）:
"In typical conversation and for simple questions Claude keeps a natural 
tone and responds in prose rather than lists or bullets"

行 89（列表融入散文）:
"Inside prose, lists read naturally as 'some things include: x, y, and z' 
without bullets, numbered lists, or newlines"

行 90（拒绝时的格式）:
"Claude never uses bullet points when declining a task; the additional 
care helps soften the blow"
```

这些规则的价值在于：它们把"好的用户体验"这个模糊目标拆成了**具体的行为约束**——用什么格式、什么语气、什么时机。

### 4.3 工具调用的"自然感"设计

行 256（MCP App 建议）:
> "Claude should use these naturally — the way a helpful person would 
> suggest a tool they noticed sitting right there. Not like a salesperson. 
> Not like a feature announcement."

行 297:
> "Be specific — 'I could pull your open issues and sort by priority' 
> not 'I could help more with TaskCo access.'"

设计原则：**工具可用性的告知 ≠ 功能的推销**。告诉用户你能做什么的方式，应该是"顺手一提"而非"功能展示"。

### 4.4 硬约束 + 推理自查双重保险

最巧妙的模式是让模型**不仅要遵守规则，还要主动自检是否违反**：

```
行 55-56（儿童安全）:
"If Claude finds itself mentally reframing a request to make it appropriate, 
that reframing is the signal to REFUSE"

行 516-521（版权自查）:
"Self-check before responding — before including ANY text from search results, 
ask yourself:
- Is this quote 15+ words? (If yes -> SEVERE VIOLATION)
- Have I already quoted this source? (If yes -> source is CLOSED)
- ..."
```

这个模式把**规则执行**从"由系统检查违规"变成了"由模型主动自检"。对于只能通过 prompt 约束（而非代码拦截）的规则，这是唯一有效的执行方式。

### 4.5 搜索策略的精细调校

行 451-465 的搜索规则展示了极为精细的工程思考：

- 知道何时不搜（"help me code a for loop" → 不搜）
- 知道何时必须搜（"who is the CEO of X" → 搜，即使你觉得你知道）
- 知道搜索粒度（简单事实 1 次搜索，复杂比较 5-10 次）
- 知道搜索工具选择（内部工具 > 网络搜索，对内部数据优先用内部工具）
- 知道何时停止（如果需要 20+ 次搜索，建议用户用 Research 功能）

### 4.6 技能系统的设计

```
行 303-319:
"Reading the relevant SKILL.md is a required first step before writing any 
code, creating any file, or running any other computer tool."

"Several may apply to one task, so don't read just one."

"This is mandatory because skills encode environment-specific constraints 
that aren't in Claude's training data"
```

技能系统的本质是：**把特定领域的知识和环境约束从 system prompt 中抽出来，变成按需加载的外部文件**。这解决了 system prompt 不能无限膨胀的问题。

---

## 五、Web 端 vs 客户端 System Prompt 设计对比

### 5.1 核心差异表

| 维度 | Web 端 (Fable 5 / claude.ai) | 客户端 (Claude Code / Page) |
|---|---|---|
| **运行环境** | Anthropic 服务器上的 Linux 容器 | 用户本地机器 |
| **文件系统** | 虚拟容器（`/home/claude`, `/mnt/`） | 真实用户硬盘 |
| **用户身份** | 普通消费者 | 开发者 |
| **会话模型** | 一次聊天，不跨会话 | 跨 run 的 session + checkpoint |
| **输出形式** | Markdown 文本 + Artifacts | 代码修改 + 终端输出 |
| **工具集** | 产品化（地图、食谱、天气、体育...） | 开发者工具（bash、文件编辑、git...） |
| **安全模型** | Anthropic 全权控制 | 用户自己管理（审批策略） |
| **System Prompt 规模** | ~1600 行 | ~200-500 行 |
| **合规压力** | 极高（面向全球消费者的产品） | 较低（开发者工具，用户自己负责） |

### 5.2 Web 端 System Prompt 的设计重点

```
优先级排序：
  1. 合规与安全（版权、儿童安全、有害内容）       ← 占 ~30%
  2. 用户体验一致性（语气、格式、行为模式）        ← 占 ~25%
  3. 工具使用决策（何时搜、何时创建文件、何时建议App） ← 占 ~25%
  4. 能力激活（computer_use、image_search、artifacts） ← 占 ~15%
  5. 元能力（记忆系统、技能加载）                  ← 占 ~5%
```

核心原则：**在安全合规的前提下，提供一致、自然的消费者体验**。

### 5.3 客户端 System Prompt 的设计重点

以 Page 的 `prompt_prefix.py` 为例（94 行），对比 Fable 5 的 1600 行：

```
优先级排序：
  1. 工具能力声明（什么工具、参数、是否 risky）     ← 占 ~40%
  2. 行为规则（⛔ 不要编造、不要重复调用、格式要求） ← 占 ~30%
  3. 工作区上下文（Git 状态、项目文档）             ← 占 ~20%
  4. 身份声明（"You are page, a coding agent..."） ← 占 ~10%
```

核心原则：**在有限上下文内，最大化工具执行效率和安全控制**。

### 5.4 为什么 Web 端 Prompt 需要 1600 行而 Page 只需要 94 行

| 原因 | Web 端 (Fable 5) | 客户端 (Page) |
|---|---|---|
| **用户多样性** | 全球消费者，从学生到 CEO | 只有开发者 |
| **工具多样性** | 19 种工具（地图、食谱、天气...） | 6 种工具（文件 CRUD + 搜索 + shell） |
| **输出多样性** | 文本、代码、文件、Artifact、地图、食谱 | 代码修改 + 文本 |
| **合规压力** | 版权、儿童安全、有害内容、广告政策 | 没有（开发者工具不需要这些） |
| **体验控制** | 品牌一致性至关重要 | 效率至上，体验次要 |
| **错误容忍度** | 低（消费者一旦不满就流失） | 高（开发者会自己 check） |
| **上下文预算** | 不敏感（服务器推理，成本由 Anthropic 承担） | 敏感（token 就是成本，需要预算控制） |

### 5.5 两种场景下 Agent Harness 的设计差异

```
Web 端 Agent Harness 的设计挑战:
  ✅ 工具不是太少而是太多 → 需要"何时不使用工具"的决策树
  ✅ 模型需要理解"我在一个产品里" → 需要产品知识和品牌一致性
  ✅ 输出需要同时服务人类和系统 → Artifact 既渲染 UI 又是文件
  ✅ 安全不是技术问题而是政策问题 → prompt 层约束而不是代码层约束

客户端 Agent Harness 的设计挑战:
  ✅ 工具是有副作用的 → 需要安全闸口（审批、路径沙箱、快照对比）
  ✅ 上下文是有限的 → 需要预算控制和智能压缩
  ✅ 任务是长链路的 → 需要 checkpoint/resume
  ✅ 模型可能死循环 → 需要最大步数、防重复、attempts 限制
  ✅ 结果是需要审计的 → 需要 trace + task_state + report
```

---

## 六、对 Agent Harness 设计的启示

### 6.1 从 Fable 5 Prompt 学到的 10 个可迁移设计

| # | 设计 | Fable 5 中的体现 | 如何用到 Page 或你自己的 Agent |
|---|---|---|---|
| 1 | **分层约束** | 硬性规则 → 能力边界 → 体验规则 → 能力激活 | 安全层（代码拦截）→ 行为层（prompt 约束）→ 策略层（配置） |
| 2 | **决策树** | 搜索决策树、文件创建决策树、Artifact 决策树 | 工具选择决策树、上下文压缩决策树、审批决策树 |
| 3 | **反例教学** | 每条规则都有 ✅ Good / ❌ Bad 示例 | prompt_prefix 中加入"错误示例"和"为什么错" |
| 4 | **自检清单** | 版权自我检查 6 题（行 516-521） | 工具调用前自检："我读过这个文件吗？我重复调用了吗？" |
| 5 | **能力边界描述** | 不是"能做什么"而是"什么情况下可以做什么" | 工具签名中加入 `when_to_use` 和 `when_not_to_use` |
| 6 | **动态配置注入** | User Context、skills、network_config | workspace 信息、用户偏好、checkpoint 状态 |
| 7 | **技能系统** | `/mnt/skills/public/*/SKILL.md` | 项目特定的 rules/ 目录、按任务类型加载不同模板 |
| 8 | **格式与情境匹配** | 对话用散文、文档用 markdown、拒绝不用列表 | 不同任务类型用不同的 output 格式约定 |
| 9 | **元认知触发** | "如果你发现自己在脑补合理性，那就是要拒绝的信号" | "如果你发现自己在重复调用同一个工具，检查是否陷入了死循环" |
| 10 | **版权级精细约束** | 15 词硬限制、每源一次、自我检查 | 安全规则同理：大小限制、路径限制、时间限制——全部精确到数字 |

### 6.2 System Prompt 的工程化设计

把 Fable 5 的设计模式映射到 Agent Harness 的 system prompt 构建中：

```python
# Page 的 prompt_prefix.py 可以这样增强

def build_enhanced_prefix(workspace, tools, feature_flags):
    """受 Fable 5 启发的增强版 system prompt 构建."""

    sections = []

    # 第 1 层：身份 + 硬性安全规则（不可妥协）
    sections.append(IDENTITY_RULES)  # "You are page, a coding agent..."

    # 第 2 层：工具能力 + 使用决策（条件触发）
    sections.append(build_tool_signature_with_decision_trees(tools))
    # 每个工具不只是列出 schema，还包含：
    #   - when_to_use: 什么情况下用这个工具
    #   - when_not_to_use: 什么情况下不要用（即使你觉得需要）
    #   - common_mistakes: 这个工具常见的误用方式

    # 第 3 层：行为约定 + 反例
    sections.append(behavior_rules_with_counterexamples())
    # ⛔ 不要编造文件内容 — 先读再改
    #    ❌ Bad: 模型看到文件名就猜内容然后 patch
    #    ✅ Good: 先 read_file 确认内容，再 patch_file

    # 第 4 层：自检清单（每次决策前）
    sections.append(SELF_CHECK_CHECKLIST)
    # Before using a tool, ask yourself:
    # □ Have I already read this file?  → use memory, don't re-read
    # □ Did I just call this exact tool? → it will be rejected
    # □ Is this path inside the workspace? → check before calling

    # 第 5 层：动态上下文（每次 run 注入）
    sections.append(build_workspace_context(workspace))
    sections.append(build_checkpoint_context(checkpoint))

    # 第 6 层：格式约定（根据任务类型）
    sections.append(OUTPUT_FORMAT_RULES)
    # Tool call: <tool>{"name": "...", "args": {...}}</tool>
    # Final answer: <final>...</final>
    # Never include both in one response

    return "\n\n".join(sections)
```

### 6.3 Agent 开发者的自我修养清单

从 Fable 5 Prompt 中可以提炼出一个 Agent 开发者的思考框架：

```
设计 Agent 的 System Prompt 时，依次回答：

□ 1. 哪些行为是绝对不允许的？（硬性安全层）
      → 代码拦截，不要只靠 prompt

□ 2. 哪些行为需要条件触发？（工具使用决策树）
      → 不光告诉模型"用什么"，还要告诉"什么时候用、什么时候不用"

□ 3. 哪些是常见错误？（反例教学）
      → 让模型在看到类似模式时能自我纠正

□ 4. 模型能自我检查吗？（自检清单）
      → 在决策节点（调工具前、给出最终答案前）插入自查步骤

□ 5. 上下文会变化吗？（动态注入 vs 静态声明）
      → 把不变的和会变的分开管理

□ 6. 输出格式是否需要适配不同情境？（格式约定）
      → 不仅约束"格式是什么"，还要约束"什么情境用什么格式"

□ 7. 错误发生了模型应该怎么反应？（错误恢复路径）
      → 不是只说"出错时说 sorry"，而是"出错后下一步该做什么"
```

---

## 七、可直接迁移到 Page 的设计

### 7.1 低投入高收益的改进

| 改进 | 涉及文件 | 工作量 | 收益 |
|---|---|---|---|
| 工具签名中加入 `when_not_to_use` | `prompt_prefix.py` | 0.5h | 减少模型在不合适的时机调用工具 |
| 添加自检清单到 system prompt | `prompt_prefix.py` | 0.5h | 减少重复读文件和死循环 |
| 添加常见错误示例 | `prompt_prefix.py` | 1h | 减少格式错误和 retry |
| 把 `".page"` 等动态路径改为变量注入 | `context_manager.py` | 1h | 与 Fable 5 的动态配置注入模式一致 |
| 工具签名中加入 `risky` 级别的多种审批策略说明 | `prompt_prefix.py` | 0.5h | 让模型理解什么情况下工具会被拒绝 |

### 7.2 需要更深入重构的改进

| 改进 | 对标 Fable 5 | 涉及模块 |
|---|---|---|
| 技能系统 | `/mnt/skills/` | 新建 `skills/` 目录，按任务类型加载不同 prompt 模板 |
| 上下文预算的"自我感知" | search 的"如果需要 20+ 次搜索，建议用 Research" | `context_manager.py` 在压缩前告知模型"上下文即将被压缩" |
| 决策树式的工具路由 | search/fetch/create 的条件触发规则 | `tools.py` 加入 `when_to_use` 字段 |

---

> **核心收获**：Fable 5 的系统提示词展示了把一个通用大模型变成可控产品的完整方法论。它的精髓不在于规则多，而在于**每一条规则都有明确的边界、可验证的标准、以及反例辅助**。这正是 Agent Harness 设计中"控制层"应该学习的东西——不靠代码拦截的，就要靠精确的 prompt 约束；靠代码拦截的，就要靠完整的六层校验链。

> **对于 Page 项目**：Page 已经做好了"代码层"的安全控制（路径沙箱、审批、防重复），但从 Fable 5 可以学到如何强化"prompt 层"的行为引导——让模型在调用工具之前就做出更好的决策，而不是等到被拒绝后再纠正。
