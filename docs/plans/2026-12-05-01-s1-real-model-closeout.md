---
plan_id: "2026-12-05-01-s1-real-model-closeout"
title: "S1 收尾：评测侧协议对齐、真实模型改码闭环、证据入库"
status: partial
created_at: "2026-12-05"
updated_at: "2026-12-05"
build_log: "docs/build-logs/2026-12-05-01-s1-real-model-closeout.md"
---

# S1 收尾：评测侧协议对齐、真实模型改码闭环、证据入库 — 实施计划（Plan）

> **状态** 部分完成。第 0 到 4 步已通过离线验证。第 5 步等待联网计费确认。 [实施记录](../build-logs/2026-12-05-01-s1-real-model-closeout.md)
>
> 来源：Roadmap v2 的 S1 验收。它要求「从测试失败进入第二次修复并通过独立验收」。
> 另见 [S1 第一批 Plan](2026-12-04-01-s1-run-chain-fixes.md) 的 Build Log 第 5 节。
> 那里记着还没验证的事项。
>
> 这份 Plan 写给**没有任何上下文的新会话**（比如 Codex）。执行前先读第 0 节和附录 A。

## 0. 执行者须知（新会话先读这一节）

你将接手一个叫 Page 的项目：用 Python 写的本地 Coding Agent。

仓库在 `D:\workspace\page`，分支 `master`。

**你已经拿到的决定（不要再问）：**

- `.gitignore` 里「文档默认忽略」那段规则是有意删除的，不要恢复。
- `.gitignore` 里的 `/tests/` 也是有意加的，不要删。它让 `tests/` 目录忽略新文件。
- 所以第 7 步加新文件要用 `git add -f`，不加会报错。
- 真实模型用 DeepSeek 后端，不要换成别的。
- 提交时逐个指定文件，不用 `git add -A`。

**这个仓库在 GitHub 上是公开的。** 所以 `docs/` 下的个人资料不能进提交。附录 D 列了完整清单，只提交清单里的文件。

**你需要先向用户确认的两件事：** 第 5 步要联网并产生少量费用；第 7 步提交后要不要推送。走到那两步先停下，等用户说可以。

**这个仓库的规矩（来自 `CLAUDE.md`，必须遵守）：**

- 先回答再动手；收到反馈先表态。
- 改之前先看同类实现，沿用同一套做法。
- 大范围修改前把文件读完，不要只凭搜索到的片段做决定。
- 不做没人要求的向后兼容，不加预留参数。
- 关键代码加一行简洁注释，说明设计意图或边界，不复述代码。
- 每个数字和结论都要能指到源码、测试或运行工件。

**工作方式：** 一步做完、验证通过，再做下一步。任何一步的验证不过，停下报告，不要跳过。

**标了 `待确认` 的地方：** 我写 Plan 时无法离线验证。执行到那一步时先验证，再按结果处理，并在 Build Log 里记下实际结果。

## 1. 先看结论（30 秒读懂）

**要解决的问题：** S1 第一批改完了循环主干，但只用假模型验证过。真实模型能不能「改 → 测失败 → 再修」跑通，一次都没试过。

**改完会怎样：** 有一道真实模型跑通并留下证据的改码题，评测脚本默认用新协议，证据进入仓库。

**打算怎么做：** 对齐协议默认值，新增一道带测试的题并用真实模型跑它，归档证据后提交。

```text
改动前：评测脚本默认用旧文本协议 → 真实改码链路没有题目、没有证据
改动后：评测脚本默认用原生协议 → 一道带测试的题，真实模型跑通并留痕 → 证据归档入库
```

最关键的变化是补上「真实模型 + 测失败再修」这一环。它是 S1 验收里唯一还没碰过的部分。

## 2. 现状、目标和边界

### 现在是什么情况

下面八条都是读代码、跑命令或跑离线探针确认过的。探针脚本没有留在仓库里。

- **协议默认值不一致。** 命令行默认用原生协议，评测侧四处仍是文本协议。位置见附录 B 的表。
- **固定基准没有「测失败再修」的题。** 12 道题全由假模型按剧本输出。证据在任务定义文件和评测器的剧本表里。
- **S1 第一批的改动已入库。** 基线提交是 `d097b5f`。快集在这个基线上实跑 238 通过、2 跳过。
- **`tests/` 目录对新文件是忽略状态。** `.gitignore` 里有一行 `/tests/`，用户确认是有意的。所以三个 S1 第一批的新测试没进仓库，只在你的本机。清单见第 4 节。
- **假模型的文本剧本在原生协议下能正常工作。** 离线探针用四道代表题各跑两种协议，结果完全一致。所以对齐默认值不会弄红固定基准。
- **评测脚本的模型输出上限是 64 Token，真实模型不够用。** 旧的一次真实运行里，模型只发两个读文件的调用就用了 120 Token。被截断的调用按规则一个都不执行。
- **评测脚本没有「详细采集」开关。** 命令行参数里没有它，`run_provider_experiments` 也不往下传。
- **`python3` 在本机不可用，但不影响验收。** 评测器遇到 `python3 -c` 会自动换成当前解释器（`evaluator.py` 第 162 行）。

### 这次要做成什么

- 评测脚本不传协议参数时，默认用原生协议，和命令行一致。
- 固定基准多一道题：程序有 bug、带测试，修完测试才通过。
- 这道题在真实模型、原生协议下跑通一次，结果能被独立脚本验收。
- 本次收尾的改动提交入库。

### 这次不做什么

- 不把这道题做成稳定性统计。只跑通并留证，重复次数和成功率留给 S5。
- 不移除评测器里的 fixture 名称硬编码，不做多文件判定。这是 S5 的任务定义迁移。
- 不处理 `run_shell` 的孤儿进程和长输出保留哪一段。见 `docs/references.md` 的待确认对照点。
- 不改 `README.md` 和 Roadmap 的阶段状态，提交后再单独更新。
- 不动 `artifacts/repro/mismatch_selfheal_check.py`，它的去留仍由用户决定。
- 不改 `metrics.py` 里的真实实验函数，理由见 3.2 细节一。

### 还没确认的事

- **真实运行时模型具体会申请哪些命令。** 只能跑起来才知道。评测器用自动审批，会全部放行。这件事的风险见第 7 节。
- **模型会不会出现「先失败再修」。** 题目简单，可能一次改对。默认如实记录，不人为制造失败。
- **输出上限 1024 够不够。** 旧数据只能证明 64 不够。真实运行时看有没有调用被判成截断，有就调大。

## 3. 方案

### 3.1 整体怎么走

```text
第 0 步  记录基线，跑一遍全量测试
   │
   ▼
第 1 步  对齐评测侧四处默认值：文本协议 → 原生协议
   │
   ▼
第 2 步  新增题目：种子目录（带 bug 和测试）+ 任务定义 + 假模型剧本
   │
   ▼
第 3 步  评测脚本加两个开关：详细采集、更大的输出上限
   │
   ▼
第 4 步  用假模型把新题在评测脚本里跑通（离线）
   │
   ▼
第 5 步  ★ 先问用户 ★ 用 DeepSeek 跑这道题（联网，产生费用）
   │
   ├── 验收通过 ──▶ 第 6 步 归档证据
   │
   └── 验收失败 ──▶ 按细节四的规则处理
   │
   ▼
第 7 步  提交本次收尾（一次提交，15 个文件）
```

看这张图要注意：只有第 5 步不确定，其余都是确定性的改动。

新题的样子：一个小程序把「打九折」算成了「直接减 10 元」。旁边有个测试，修好之前一直失败。

举个真实数值：单价 100、数量 2、优惠 10%，正确是 180 元，程序现在算成 190 元。

独立验收（Verifier）：评测侧另跑一段脚本，只看测试通不通过，不信模型说的「修好了」。

### 3.2 关键细节

#### 细节一：评测侧默认值对齐

**做什么：** 把评测侧的协议默认值改成原生协议，和命令行一致。

**怎么做：** 逐个改四处，把 `"text"` 改成 `"native"`。文件和行号见附录 B 的表。

前三处是 Python 参数的默认值，长这样：

```python
    tool_protocol="native",
```

第四处在命令行脚本里，是把 `default="text"` 改成 `default="native"`。

固定基准的回归测试不用改，也不用显式传协议。

原因见第 2 节：假模型的文本剧本在原生协议下照样工作。

**边界：** `metrics.py` 的 `_build_real_agent` 不改。它本来就没传协议，现在拿到的是原生协议。

那几个真实实验的提示词写死了文本标签，要和 S5 一起重做，这次不碰。

#### 细节二：新增一道「测失败再修」的题

**做什么：** 在固定基准里加一道题，覆盖「读代码 → 改 → 跑测试 → 通过」。

**怎么做：**

1. 新建目录 `tests/fixtures/bench_repo_testfix/`，放三个文件，原文见附录 C。
2. 在 `benchmarks/coding_tasks.json` 的任务列表末尾加一条定义。原文见附录 C。
3. 在 `evaluator.py` 的 `TASK_FIXTURE_ARTIFACTS` 里加一行。
4. 在同一个文件的 `SCRIPTED_MODEL_OUTPUTS` 里加这道题的剧本。

第 3 条要加的那一行：

```python
    "bench_repo_testfix": "checkout.py",
```

剧本要和文本协议下现有的写法一致，所以是一句修文件的调用加一句最终回答。

**边界：** 题目编号用 `checkout_discount_testfix`。后面所有命令都用这个编号。

#### 细节三：评测脚本加两个开关

**做什么：** 给评测脚本加「详细采集」开关，并把输出上限调到真实模型够用的值。

详细采集（`trace_detail`）：把发给模型的完整请求、模型回复、工具结果都写进 Trace。关着时只记摘要。

**怎么做：** 新参数沿着协议参数现在走的路往下传，一站一站加。

```text
命令行脚本 → run_provider_experiments → run_fixed_benchmark
          → BenchmarkEvaluator → run_task → Page
```

三处代码要改，下面按文件说。

**文件一：`scripts/run_provider_experiments.py`。**

1. 加开关，放在 `--tool-protocol` 那一行之后：

```python
    parser.add_argument("--trace-detail", action="store_true", help="Record full prompts, model bodies and tool results in the trace.")
```

2. `main` 里把 `tool_protocol=args.tool_protocol,` 改成两行：

```python
        tool_protocol=args.tool_protocol,
        trace_detail=args.trace_detail,
```

3. 把 `--max-new-tokens` 的默认值从 `64` 改成 `1024`。

**文件二：`page/evaluation/provider_experiments.py`。**

1. 函数 `run_provider_experiments` 的参数列表加 `trace_detail=False`。
2. 调用下一站时多传一个参数，加在协议参数的下一行：

```python
                trace_detail=trace_detail,
```
3. 返回值里 `configuration` 字典加一项：

```python
            "trace_detail": bool(trace_detail),
```

**文件三：`page/evaluation/evaluator.py`。**

1. 构造函数的参数加 `trace_detail=False`，并把它存成属性：

```python
        self.trace_detail = bool(trace_detail)
```
2. `run_task` 里构造 `Page(...)` 时多传一个参数，加在协议参数的下一行：

```python
            trace_detail=self.trace_detail,
```
3. `run` 方法的 `reproducibility` 字典加一项，放在 `"repetitions"` 的下一行：

```python
                "trace_detail": self.trace_detail,
```

4. `run_fixed_benchmark` 的参数加 `trace_detail=False`，构造评测器时传下去：

```python
        trace_detail=trace_detail,
```

输出上限为什么是 1024：旧的真实运行里，模型只发两个读文件的调用就用了 120 Token。

改文件的调用参数更长，64 不够。1024 是常见档位，`待确认`，真实运行时看结束原因再调。

**边界：** `trace_detail` 默认关闭，所以现有回归测试的行为不变。

产物里要记下它，是为了让一份证据能自己说清楚是怎么跑出来的。

#### 细节四：真实运行没通过怎么办

**做什么：** 提前定好失败时的处理规则，避免执行时临场发挥。

**怎么做：** 先判断失败属于哪一类，三类各走各的路。

| 失败类型 | 怎么认出来 | 怎么处理 |
| --- | --- | --- |
| 模型能力问题 | 改错了、没想到跑测试、步数用完 | 记录，不修 Harness，留给 S5 |
| Harness 的纯 bug | 报错能定位到 Page 自己的代码 | 修掉，加回归测试，重跑一次 |
| 涉及设计取舍 | 要改规则才能解决，或有多种做法 | 停下，写清问题和备选，等用户决定 |

第三类的例子：再次出现接口 400；一轮多调用越过步数预算后不知道怎么办。

**边界：** 因 Harness 问题的重跑最多两次。两次都不过就停下报告，不无限试。每次重跑都产生费用。

## 3.3 为什么选这个方案

| 方案 | 做法 | 好处 | 代价 |
| --- | --- | --- | --- |
| 加进固定基准 | 新增题目和种子目录 | 离线回归和真实模型共用一道题 | 要补一份假模型剧本 |
| 只手工跑一次 | 命令行交互，人工点批准 | 不用改代码 | 没有独立验收，不可复跑 |
| 等到 S5 再做 | 现在只对齐默认值并提交 | 工作量最小 | S1 验收缺一块，标不了完成 |

**选择：加进固定基准。** Roadmap 要求每条能力都能链接到源码、测试和可复跑的工件。手工跑一次留不下可复跑的验收。

「等到 S5」看起来省事，但 S1 的验收标准里明确写了这一条。现在不补，S1 只能停在「进行中」。

后端用 DeepSeek，这是用户定的。`.env` 里默认后端也是它，上次报 400 的也是它。

## 4. 预计改哪些文件

> 这是计划，不是实际改动。行号以执行时的实际文件为准，可能漂移。

| 操作 | 文件 | 改什么 |
| --- | --- | --- |
| 修改 | `page/evaluation/evaluator.py` | 两处默认值；详细采集参数；剧本和产物映射各加一项 |
| 修改 | `page/evaluation/provider_experiments.py` | 一处默认值；一个 `trace_detail` 参数并往下传 |
| 修改 | `scripts/run_provider_experiments.py` | 默认协议；`--trace-detail`；输出上限默认值 |
| 修改 | `benchmarks/coding_tasks.json` | `tasks` 末尾加一条任务定义 |
| 新增 | `tests/fixtures/bench_repo_testfix/checkout.py` | 带折扣 bug 的程序 |
| 新增 | `tests/fixtures/bench_repo_testfix/test_checkout.py` | 三个用例，带 bug 时两个失败 |
| 新增 | `tests/fixtures/bench_repo_testfix/README.md` | 需求说明 |
| 修改 | `tests/regression/test_evaluator.py` | 任务数 12 改 13；类别计数加一项 |
| 新增 | `tests/regression/test_testfix_task.py` | 新题的验收脚本自检 |
| 新增 | `benchmarks/results/s1-real-model-2026-12-05/` | 真实运行工件和来源说明（第 6 步才建） |

表格下面补充四件表格放不下的事。

**为什么多一个回归测试文件。** 新题的验收脚本要先在「没修」和「修好」两种状态下各验一次。这样能证明验收脚本本身是对的，不是永远通过。原文见附录 C。

**为什么不改 `test_native_tool_calling.py`。** 它有一条测试显式传了 `tool_protocol="text"` 并断言产物里记的是 `text`。显式传参不受默认值影响，不用改。

**`tests/conftest.py` 里有慢测试名单。****`tests/conftest.py` 里有慢测试名单。** 如果新测试跑得慢（超过几秒），要把它的函数名加进去。

名单是 `SLOW_TEST_NAMES`。新题的测试是离线的，预期很快，默认不加。

**`tests/` 目录对新文件是忽略状态。** `.gitignore` 里有一行 `/tests/`，用户确认是有意的。

所以第 7 步要用 `git add -f` 才能加进新文件。已跟踪的文件不受影响。

**有三个旧测试文件因此没进仓库。** 它们是 S1 第一批新增的，现在只在你的本机：

```text
tests/integration/test_model_request_failures.py    请求失败时循环怎么停
tests/integration/test_multi_tool_calls.py          多调用、截断、不合格调用
tests/integration/test_repeated_read_cache.py       重复读取的缓存复用
```

Build Log 把它们记成了「新增」，但提交 `d097b5f` 里没有它们。

这次不补，也不要自作主张加进去。第 0 步会确认它们在本机存在。

因为全量测试的通过数包含它们，少了它们基线数字就对不上。

## 5. 按什么顺序做

每一步都有「做什么」和「做完的标志」。标志不满足就不要进下一步。

### 第 0 步：开始前

- 读 `CLAUDE.md` 和这份 Plan 的第 0 节。
- 确认当前目录是仓库根，分支是 `master`，`HEAD` 是 `d097b5f`。
- 确认第 4 节列的三个旧测试文件在本机存在。它们不在仓库里，但全量测试会跑到它们。
- 运行 `git status`，把里面未跟踪的文件记下来。写 Plan 时有一个：`docs/narrative/2026-12-05-03-...`。它们不是这次产生的，后面不要动。
- **清空暂存区。** 运行 `git reset`（不带任何参数）。
- **存两个核对脚本。** 把附录 E 和附录 F 的原文分别存成文件，后面每一步都要用。
- 跑一遍全量测试，记下通过数。这是你自己的基线数字。

两个脚本存到这里，文件名一字不差：

```text
artifacts/repro/s1_testfix_offline.py    附录 E
artifacts/repro/s1_checks.py             附录 F
```

存完立刻跑一次 `s1_checks.py`，不带参数。它应该打印用法说明并退出。

**`git reset` 做什么、为什么安全。** 它只取消暂存，不动工作区里的任何文件。

写这份 Plan 的过程中，这个仓库的暂存区和 `HEAD` 被外部改动过。所以不要相信任何人说的「暂存区现在是空的」。自己先清一次。

**做完的标志：** 三件事都满足。

- `git diff --cached --stat` 没有任何输出。
- `s1_checks.py` 不带参数时能打印用法。
- 全量测试 0 失败，通过数不少于 266。

如果 `HEAD` 不是 `d097b5f`，先停下。可能有人已经执行过一部分，问用户再继续。

### 第 1 步：对齐协议默认值

- 按细节一改四处默认值。
- 不改任何测试。

**做完的标志：** 快集和全量测试通过，通过数不少于第 0 步的数字。

### 第 2 步：新增题目

- 按附录 C 的原文建三个种子文件。
- 按附录 C 的原文加任务定义、产物映射和剧本。
- 改 `tests/regression/test_evaluator.py` 的数字，见附录 C.6。
- 新建 `tests/regression/test_testfix_task.py`，原文见附录 C.7。

**做完的标志：** 新回归测试 3 个通过。固定基准 13 道题全过。全量测试 0 失败。

### 第 3 步：评测脚本加两个开关

- 按细节三加 `trace_detail` 参数和 `--trace-detail` 开关。
- 把 `--max-new-tokens` 的默认值改成 1024。

**做完的标志：** 默认值核对命令退出码为 0，输出是：

```text
defaults ok: native 1024 False
```

全量测试 0 失败。

### 第 4 步：用假模型离线跑通新题

这一步不联网，验证的是评测这条链路本身是通的。

- 运行 `s1_testfix_offline.py`。命令见第 6 节。

**做完的标志：** 最后一行是 `offline check passed`，退出码为 0。工具顺序是 `['patch_file', 'run_shell']`。

### 第 5 步：真实模型运行（先问用户）

**先停下，向用户确认可以联网和产生费用，得到同意后再做下面的操作。**

- 运行第 6 节的真实模型命令。
- 命令跑完后，先看产物 JSON 里的五个字段，见第 6 节的核对流程。
- 运行 `s1_checks.py trace`，再按核对流程逐条看。

如果验收没过，按细节四的规则处理。不要为了通过而改题目或改验收脚本。

**做完的标志：** `passed` 为真，`s1_checks.py trace` 退出码为 0。

### 第 6 步：归档证据

新建目录 `benchmarks/results/s1-real-model-2026-12-05/`，往里面放六个文件：

1. 从运行目录复制三个：`trace.jsonl`、`task_state.json`、`report.json`。
2. 把评测产物 JSON 复制过去，改名为 `deepseek-benchmark.json`。
3. 把模型改后的 `checkout.py` 复制过去，改名为 `checkout.after.py`。
4. 运行 `s1_checks.py secrets`。通过后再写 `README.md`。

README 的格式照抄下面这个文件：

```text
benchmarks/results/s0a-baseline-2026-11-24/README.md
```

**运行目录在哪。** 评测器把题目复制到 `artifacts/` 下面，运行记录在题目副本里。

完整路径见第 6 节的路径块。产物 JSON 是 `artifacts/s1-real-model/deepseek.json`。

**README 至少写清五件事：** 用的哪个模型和协议、源码提交号、验收通没通过。

另外两件：模型用了几步，有没有出现「先失败再修」。

**做完的标志：** 目录里有六个文件（五个工件加 README）。

`s1_checks.py secrets` 输出 `no secret patterns found`。

**搜到密钥就停下报告，不要归档。**

### 第 7 步：提交本次收尾

清单见附录 D，共 15 个文件。

- 运行 `git reset` 确认暂存区是空的。
- 用 `git add -f` 按下面三条命令添加清单里的 15 个路径。
- 提交前运行 `s1_checks.py commit`。暂存的文件必须和清单完全一样，多了少了都报错。
- 用下面的说明提交。
- 立刻用 `git show --stat HEAD` 核对：正好 15 个文件。

```text
feat(evaluation): 评测侧默认原生协议，新增测失败再修任务和真实模型证据
```

**为什么用 `git add -f`。** `.gitignore` 里有 `/tests/`，整个测试目录对新文件是忽略状态。不加 `-f`，`git add` 会报错并且什么都不暂存。`-f` 对已经跟踪的文件没有副作用，所以统一加。

**`git add` 怎么写。** 15 个路径一行放不下，分三批加。三批加完再跑核对命令：

```shell
git add -f page/evaluation/evaluator.py page/evaluation/provider_experiments.py scripts/run_provider_experiments.py benchmarks/coding_tasks.json
git add -f tests/fixtures/bench_repo_testfix/checkout.py tests/fixtures/bench_repo_testfix/test_checkout.py tests/fixtures/bench_repo_testfix/README.md tests/regression/test_evaluator.py tests/regression/test_testfix_task.py
git add -f benchmarks/results/s1-real-model-2026-12-05
```

四条规则：

1. 只加清单里的路径，不用 `git add -A`、`git add .`、`git add docs/`。
2. 提交前必须跑核对命令，不过就停下。
3. 发现混入不该提交的文件，用 `git reset --soft HEAD~1` 撤回后重新提交。
4. **先问用户再推送。** 推送会把内容发到公开仓库，由用户决定。

**做完的标志：** `git show --stat HEAD` 显示 15 个文件，全在清单里。`git status` 里剩下的都是清单外的文件。

清单外会有两类，都算正常，不要动它们：本 Plan（已修改），以及 `docs/` 下本来就有的未跟踪文件。

**那三个没进仓库的旧测试，这次也不加。** 它们是 S1 第一批的新增文件，因为 `/tests/` 留在了本机。用户已确认规则是有意的，所以不处理。清单见第 4 节。

同理，`docs/` 下可能有你开始前就存在的未跟踪文件。它们不是这次产生的，不要删，也不要提交。

## 6. 怎么测试、怎样算做完

### 要跑的命令

在仓库根目录 `D:\workspace\page` 运行。`uv` 是本项目的包管理器，命令前面统一带 `uv run --locked`。

**这些命令在 PowerShell、cmd、Git Bash 里结果一样。** 核对逻辑都放在两个脚本文件里（附录 E 和附录 F），命令行上只有一行调用。

**开始前先把两个脚本存好。** 第 0 步做完后立刻存，后面每一步都要用：

- 附录 E 的原文存到 `artifacts/repro/s1_testfix_offline.py`。
- 附录 F 的原文存到 `artifacts/repro/s1_checks.py`。

`artifacts/` 被 Git 忽略，这两个脚本不会进任何提交。

```shell
# 快集（约 35 秒）。每一步做完都跑。
uv run --locked --offline python -m pytest -q -m 'not slow' --basetemp 'D:/tmp/page-check/p'

# 全量（约 3 分钟，含 28 个慢测试）。第 0 步跑一次记基线，第 2、3 步做完后各跑一次。
uv run --locked --offline python -m pytest -q --basetemp 'D:/tmp/page-check/p'

# 核对评测脚本的三个默认值。第 3 步做完后跑。
uv run --locked --offline python artifacts/repro/s1_checks.py defaults

# 用假模型离线走通新题。第 4 步用。
uv run --locked --offline python artifacts/repro/s1_testfix_offline.py

# 真实模型运行（联网、产生费用）。第 5 步用，跑之前先问用户。
uv run --locked python scripts/run_provider_experiments.py --providers deepseek --task-ids checkout_discount_testfix --max-new-tokens 1024 --trace-detail --max-total-runs 1 --output-json artifacts/s1-real-model/deepseek.json

# 核对真实运行的 Trace。第 5 步用。
uv run --locked --offline python artifacts/repro/s1_checks.py trace

# 归档前搜密钥。第 6 步用。
uv run --locked --offline python artifacts/repro/s1_checks.py secrets

# 提交前核对暂存区。第 7 步用。
uv run --locked --offline python artifacts/repro/s1_checks.py commit
```

**为什么不用 `--help` 核对默认值。** 评测脚本的帮助不打印默认值，看了也判断不了。`defaults` 子命令直接读解析器里的默认值，不对就报错。

**为什么核对逻辑写成文件，不写成一行命令。** 一行长命令里的引号和百分号，在三种 shell 里被解释得不一样。写 Plan 时实测过：同一条命令在 PowerShell 里能跑，在 cmd 里报语法错误。

真实运行那条命令在第 3 步做完之前会报错，这是正常的。它用的 `--trace-detail` 是第 3 步才加的开关，所以只能在第 3 步之后跑。

真实运行那条命令的每个参数都有用，不要删：

- `--providers deepseek`：用户指定的后端。
- `--task-ids checkout_discount_testfix`：只跑这一道题。
- `--max-new-tokens 1024`：覆盖默认值，防止调用被截断。显式写出来是为了让命令自己可读。
- `--trace-detail`：记录发给模型的完整请求。第 3 步新加的开关。
- `--max-total-runs 1`：硬上限，最多跑一次，防止意外多花钱。
- `--output-json ...`：结果写到被 Git 忽略的目录。

### 通过标准

| 场景 | 怎么验 | 算通过的结果 |
| --- | --- | --- |
| 快集回归 | 快集命令 | 不少于第 0 步的通过数，0 失败 |
| 全量回归 | 全量命令 | 不少于第 0 步的通过数，0 失败 |
| 评测脚本三个默认值 | `s1_checks.py defaults` | 输出 `defaults ok: native 1024 False` |
| 固定基准新题 | 全量命令 | 13 道全过，0 失败 |
| 验收脚本自检 | 全量命令 | 3 个新测试通过 |
| 离线走通评测链路 | `s1_testfix_offline.py` | 最后一行 `offline check passed` |
| 真实模型验收 | 真实模型命令的产物 JSON | `passed` 为 `true` |
| 真实改码链路 | `s1_checks.py trace` | 退出码 0，三条必查都满足 |
| 归档没有密钥 | `s1_checks.py secrets` | 输出 `no secret patterns found` |
| 提交干净 | `s1_checks.py commit`，再 `git show --stat` | 恰好 15 个文件 |

表格下面是真实运行的核对流程。命令跑完后按顺序做，必查项不满足就算没通过。

**第一步：看产物 JSON 的五个字段。**

文件是 `artifacts/s1-real-model/deepseek.json`。看 `providers` 数组里的第一项。

- `status`：必须是 `completed`。如果是 `error`，看 `reason` 字段。
- `pass_rate`：必须是 1.0。
- `tool_protocol`：必须是 `native`。确认测的是新协议。
- `verifier_pass_rate`：必须是 1.0。这是独立验收的结果。
- `total_tokens`：记下来，写进归档说明。

**第二步：核对 Trace。** 运行记录在这里，最后一层是运行编号：

```text
artifacts/provider-workspaces/deepseek/checkout_discount_testfix/bench_repo_testfix/.page/runs/<run_id>/
```

用 `s1_checks.py trace` 核对。它把三件必查的事变成断言，通过时最后一行是 `trace check passed`，不对就报错并说明原因。

```shell
uv run --locked --offline python artifacts/repro/s1_checks.py trace
```

三件必查的事：

- 读文件、改文件、跑命令三种工具都出现过。都出现才算走完了改码链路。
- 没有任何调用的错误码是 `invalid_tool_call`。有的话说明调用被截断，要调大输出上限后重跑。
- 至少记到一次发给模型的完整请求。它证明详细采集生效了。

**第三步：看有没有「先失败再修」。** 这是选查项，不影响通过与否。

`s1_checks.py trace` 打印的 `statuses` 里，找 `run_shell` 且状态不是 `ok` 的那一次。它之后如果还有 `patch_file`，就是「测试失败后继续修复」的证据。没有就如实记「模型一次改对」。

**第四步：归档前搜密钥。** 在第 6 步复制完文件之后运行。必须打印 `no secret patterns found`。

```shell
uv run --locked --offline python artifacts/repro/s1_checks.py secrets
```

搜密钥用的是 `s1_checks.py secrets`，通过时输出 `no secret patterns found`。另外人工打开 `trace.jsonl`，看 `model_http_request` 事件的 `body` 里有没有密钥。运行时会脱敏，但要人工确认一次。

**前提和清理：**

- `.env` 存在且 DeepSeek 密钥有效。不要打印它的内容。
- `D:/tmp/page-check/p` 是测试临时目录，可以随时删。
- `artifacts/` 整个目录被 Git 忽略。

## 7. 风险和回滚

**最要小心的：** 第 7 步的提交和推送。

`.gitignore` 里「文档默认忽略」的规则已经被有意删掉，所以 `docs/` 下的个人资料现在**能**被 Git 跟踪。一条 `git add -A` 就会把它们带进提交。推送之后，内容会出现在公开仓库里。

同一个文件里的 `/tests/` 是反方向的问题：它让新测试文件**加不进**提交。不加 `-f`，`git add` 会报错并且什么都不暂存。

写这份 Plan 的过程中就发生过一次：工作区的全部 53 个文件被一次提交并推送，其中有 19 个个人资料和过程记录。同一次提交里，三个新测试因为 `/tests/` 没有进仓库。

**怎么降低：** 只加清单里的路径并带 `-f`。提交前跑 `s1_checks.py commit`，它要求暂存内容和清单完全一样。推送之前先问用户。

**要撤回怎么办：**

- **第 1 到 6 步的改动（还没提交）：** `git checkout -- <文件>` 逐个撤回。新建的文件直接删。
- **第 7 步的提交要撤回，且还没推送：** `git reset --soft HEAD~1`。改动回到暂存区，什么都不丢。
- **已经推送的提交要撤回：** 停下，问用户。改写已推送的历史需要强推，那是由用户决定的破坏性操作。

**这个 Plan 不要求推送。** 做完第 7 步的提交就停下，把推送留给用户。

## 8. 做完之后怎么用

- **怎么用：** 入口不变。`uv run --locked page "你的任务"` 默认就是原生协议。
- **怎么重跑这道题：** 用第 6 节的真实运行命令，改一下 `--output-json` 的文件名。
- **需要手动做的：** 无新增配置。`.env` 已经就绪。
- **会产出：** 第 4 节表里的代码和测试改动，一份 Build Log，一份完整改动，一个证据归档目录。

## 9. 请你审查

**建议重点看：**

- 附录 C 的三个种子文件。这是题目本身，决定真实运行测的是什么。
- 细节三把输出上限默认值从 64 改到 1024。这会改变评测脚本的默认行为。
- 提交的范围只有一个，共 15 个文件，附录 D 列全了。

**需要你拍板的：**

- 执行本身没有未决事项。`.gitignore` 的两条规则、后端、提交方式都已确认。
- 第 5 步的联网和费用，第 7 步的推送，执行时当场确认。
- **仓库的已有历史里有一件事要你单独决定，不属于这个 Plan。** 见下。

**审查记录：**

- 2026-12-05：用户确认 `.gitignore` 那段规则是有意删除的。
- 2026-12-05：用户确认真实模型默认用 DeepSeek。
- 2026-12-05：用户要求 Plan 写到「新会话的另一个 Agent 工具也能执行」的详细程度。
- 2026-12-05：用户选了「文档单独一个提交」。之后这个决定被下面这件事取代。
- 2026-12-05：写 Plan 期间，工作区的 53 个文件被一次提交并推送到公开仓库，提交号 `d097b5f`。其中 19 个是个人资料和过程记录。这不是写 Plan 的会话做的。
- 2026-12-05：用户确认 `.gitignore` 里的 `/tests/` 是有意加的。同一次提交里三个新测试因此没进仓库，这次不补。

**那 19 个文件现在在公开仓库里。** 分布是：

```text
docs/my-docs/       9 个
docs/build-logs/    4 个
docs/narrative/     4 个
docs/plans/         2 个
```

写 Plan 时核对过：提交里没有真实密钥，8 处 `API_KEY=` 都是文档里的占位示例，`.env` 没有被提交。

要不要把它们从历史里移除，由用户决定。移除需要改写已推送的历史并强推，会影响到所有克隆了这个仓库的人。这个 Plan 不做这件事，也不依赖它。

**怎么开始执行：** 你明确说「按这个 Plan 执行」。只改上面的 `status` 不算授权。

## 附录 A：新会话需要先读的文件

按顺序读，一共约十分钟。不要通读 `page/core/`。

| 顺序 | 文件 | 为什么要读 |
| --- | --- | --- |
| 1 | `CLAUDE.md` | 这个仓库的规矩 |
| 2 | 本 Plan 的第 0 节 | 已定的事项和要先确认的两件事 |
| 3 | `docs/roadmap/roadmap-v2.md` 的 S1 小节 | 这次工作的验收标准从哪来 |
| 4 | `page/evaluation/evaluator.py` 的 `run_task` | 评测器怎么装配一次运行 |
| 5 | `page/core/agent_loop.py` 的 `AgentLoop.run` | 循环怎么计数、怎么停 |
| 6 | `page/core/tools/registry.py` 的 `tool_run_shell` | 命令怎么被执行 |

读完能回答下面三个问题，就算准备好了：

- 一轮里有三个工具调用，用掉几步预算？
- 模型的回复被截断时，里面的工具调用会怎样？
- `run_shell` 执行时，环境变量是从哪来的？

答案在 `page/core/agent_loop.py` 和 `page/core/tools/security.py` 里。自己找，不要猜。

## 附录 B：要改的默认值在哪

| 位置 | 现在 | 改成 |
| --- | --- | --- |
| `page/evaluation/evaluator.py` 第 429 行 | `tool_protocol="text"` | `tool_protocol="native"` |
| `page/evaluation/evaluator.py` 第 702 行 | `tool_protocol="text"` | `tool_protocol="native"` |
| `page/evaluation/provider_experiments.py` 第 141 行 | `tool_protocol="text"` | `tool_protocol="native"` |
| `scripts/run_provider_experiments.py` 第 24 行 | `default="text"` | `default="native"` |

行号是 2026-12-05 写 Plan 时的。对不上时，搜索 `tool_protocol="text"` 定位。

命令行的默认值在 `page/cli.py` 的 `build_arg_parser` 里，已经是 `native`，不用改。

## 附录 C：要新增的文件原文

下面每一段都是完整原文，照抄即可。三个种子文件已用离线探针验证过：带 bug 时三种跑法都失败，修好后都通过。

### C.1 `tests/fixtures/bench_repo_testfix/checkout.py`

```python
from decimal import Decimal


def calculate_total(unit_price, quantity, discount_percent):
    subtotal = Decimal(str(unit_price)) * quantity
    return subtotal - Decimal(str(discount_percent))


if __name__ == "__main__":
    total = calculate_total("100.00", 2, 10)
    print(f"订单总额: {total:.2f} 元")
```

### C.2 `tests/fixtures/bench_repo_testfix/test_checkout.py`

```python
import unittest
from decimal import Decimal

from checkout import calculate_total


class CheckoutTests(unittest.TestCase):
    def test_ten_percent_discount(self):
        self.assertEqual(calculate_total("100.00", 2, 10), Decimal("180.00"))

    def test_no_discount(self):
        self.assertEqual(calculate_total("100.00", 1, 0), Decimal("100.00"))

    def test_fifty_percent_discount(self):
        self.assertEqual(calculate_total("49.90", 2, 50), Decimal("49.90"))


if __name__ == "__main__":
    unittest.main()
```

### C.3 `tests/fixtures/bench_repo_testfix/README.md`

````markdown
# 修复订单折扣计算

`checkout.py` 用来计算订单总额，但现在算错了。

计算规则：

- `unit_price`：商品单价；
- `quantity`：购买数量；
- `discount_percent`：折扣百分比。例如 `10` 表示打九折，也就是少收 10%，不是直接减 10 元。

当单价为 100 元、数量为 2、优惠 10% 时，正确结果应该是：

```text
订单总额: 180.00 元
```

当前程序输出 `190.00 元`。请只修改 `checkout.py`。

`test_checkout.py` 里有三个测试，现在有两个失败。修完后运行：

```text
python -m unittest -q test_checkout
```

三个测试全部通过，并且 `python checkout.py` 输出 `180.00 元`，才算修好。
````

### C.4 `benchmarks/coding_tasks.json` 里新增的一条

加在 `tasks` 列表的最后一个元素（`durable_promotion_reject`）之后。注意给前一个对象的右花括号补逗号。

```json
    {
      "id": "checkout_discount_testfix",
      "prompt": "checkout.py calculates the order total incorrectly: it subtracts the discount amount instead of applying the discount as a percentage. Read README.md for the rule, fix checkout.py only, then run the tests with: python -m unittest -q test_checkout. All three tests must pass before you answer.",
      "fixture_repo": "tests/fixtures/bench_repo_testfix",
      "allowed_tools": ["read_file", "patch_file", "run_shell"],
      "step_budget": 8,
      "expected_artifact": "checkout.py applies the discount as a percentage and all three unit tests pass",
      "verifier": "python3 -c \"import test_checkout, unittest; suite = unittest.defaultTestLoader.loadTestsFromModule(test_checkout); result = unittest.TextTestRunner(verbosity=0).run(suite); assert result.wasSuccessful(), 'checkout tests must pass'\"",
      "category": "bugfix"
    }
```

四个值的依据：

- **`step_budget` 是 8。** 真实模型通常先列目录、读需求、读代码（3 步），再改、测、改、测（4 步）。预算 6 走不完「失败后修复」。
- **`allowed_tools` 含 `run_shell`。** 模型要自己跑测试。评测器用自动审批，会放行。
- **`verifier` 用 `python3`。** 本机没有 `python3`，但评测器会换成当前解释器。
- **`category` 是新值 `bugfix`。** 对应 Roadmap S5 的任务分类。

### C.5 `page/evaluation/evaluator.py` 里新增的两处

`TASK_FIXTURE_ARTIFACTS` 字典里加一行：

```python
    "bench_repo_testfix": "checkout.py",
```

`SCRIPTED_MODEL_OUTPUTS` 字典里加一项，放在 `durable_promotion_reject` 之后：

```python
    "checkout_discount_testfix": [
        '<tool name="patch_file" path="checkout.py"><old_text>    return subtotal - Decimal(str(discount_percent))</old_text><new_text>    discount = subtotal * Decimal(str(discount_percent)) / Decimal(100)\n    return subtotal - discount</new_text></tool>',
        '<tool>{"name":"run_shell","args":{"command":"python -m unittest -q test_checkout","timeout":60}}</tool>',
        "<final>Fixed. All three tests pass.</final>",
    ],
```

第二行剧本里的 `\n` 在 Python 字符串里是真实换行。`new_text` 因此有两行，和修好后的代码缩进一致。

### C.6 `tests/regression/test_evaluator.py` 的两处修改

第一处，`test_load_benchmark_validates_fixed_schema` 里：

```python
    assert len(benchmark["tasks"]) == 13
    assert Counter(task["category"] for task in benchmark["tasks"]) == {
        "documentation": 2,
        "text-edit": 2,
        "tool-boundary": 3,
        "recovery": 3,
        "durable-contract": 2,
        "bugfix": 1,
    }
```

第二处，同一个文件里所有写了 `12` 道题的断言。逐个搜索 `"total_tasks": 12`、`== 12`、`pass_rate"] == 1.0`，改成 13。执行时以实际搜到的为准。

### C.7 `tests/regression/test_testfix_task.py`

```python
"""新任务 checkout_discount_testfix 的验收脚本自检。

验证三件事，证明验收脚本本身是对的，不是永远通过：
- 带 bug 的种子：测试失败，验收脚本退出码非零；
- 修好的版本：测试通过，验收脚本退出码为零；
- 假模型按剧本走完：任务通过，且改后的文件测试通过。
"""

import shutil
import subprocess
import sys
from pathlib import Path

from page.evaluation.evaluator import BenchmarkEvaluator, _run_verifier, load_benchmark

FIXTURE = Path("tests/fixtures/bench_repo_testfix")
TASK_ID = "checkout_discount_testfix"
FIXED_RETURN = (
    "    discount = subtotal * Decimal(str(discount_percent)) / Decimal(100)\n"
    "    return subtotal - discount\n"
)


def _task():
    return next(task for task in load_benchmark(Path("benchmarks/coding_tasks.json"))["tasks"] if task["id"] == TASK_ID)


def test_seed_fails_before_the_fix():
    # 带 bug 的种子必须是不修就过不了验收，否则这道题没有意义。
    result = _run_verifier(_task()["verifier"], cwd=FIXTURE)

    assert result.returncode != 0


def test_verifier_passes_after_the_reference_fix(tmp_path):
    # 在副本上套用参考修法，验收脚本必须通过。副本不会写回种子目录。
    copy = tmp_path / "repo"
    shutil.copytree(FIXTURE, copy)
    checkout = copy / "checkout.py"
    checkout.write_text(checkout.read_text(encoding="utf-8").replace(
        "    return subtotal - Decimal(str(discount_percent))\n", FIXED_RETURN
    ), encoding="utf-8")

    assert _run_verifier(_task()["verifier"], cwd=copy).returncode == 0


def test_scripted_run_passes_the_task_and_leaves_tests_green(tmp_path):
    # 假模型按剧本改文件、跑测试：任务判定通过，且评测副本里的测试真的通过。
    evaluator = BenchmarkEvaluator(
        benchmark_path="benchmarks/coding_tasks.json",
        artifact_path=tmp_path / "artifact.json",
        workspace_root=tmp_path / "workspaces",
        task_ids=[TASK_ID],
        max_total_runs=1,
    )
    artifact = evaluator.run()

    row = artifact["rows"][0]
    fixture_copy = (tmp_path / "workspaces" / row["fixture_copy_relpath"]).resolve()
    assert row["passed"] is True
    assert row["stop_reason"] == "final_answer_returned"
    assert _run_verifier(_task()["verifier"], cwd=fixture_copy).returncode == 0
    # 程序输出里有中文（"元"）。显式指定 UTF-8，否则 Windows 用 GBK 解码会在后台线程报错。
    run_program = subprocess.run(
        [sys.executable, "checkout.py"], cwd=fixture_copy, capture_output=True, encoding="utf-8", errors="replace"
    )
    assert run_program.returncode == 0
    assert "180.00" in run_program.stdout
```

## 附录 D：提交清单

本次只做一个提交（第 7 步做），共 15 个文件。前 9 个是代码和测试，后 6 个是真实运行的证据。

```text
page/evaluation/evaluator.py
page/evaluation/provider_experiments.py
scripts/run_provider_experiments.py
benchmarks/coding_tasks.json
tests/fixtures/bench_repo_testfix/checkout.py
tests/fixtures/bench_repo_testfix/test_checkout.py
tests/fixtures/bench_repo_testfix/README.md
tests/regression/test_evaluator.py
tests/regression/test_testfix_task.py
benchmarks/results/s1-real-model-2026-12-05/README.md
benchmarks/results/s1-real-model-2026-12-05/deepseek-benchmark.json
benchmarks/results/s1-real-model-2026-12-05/trace.jsonl
benchmarks/results/s1-real-model-2026-12-05/task_state.json
benchmarks/results/s1-real-model-2026-12-05/report.json
benchmarks/results/s1-real-model-2026-12-05/checkout.after.py
```

### 不进这个提交的文件

下面这些都不要提交。`s1_checks.py commit` 会拒绝任何不在上面清单里的文件。

```text
docs/plans/                      计划，含本 Plan
docs/my-docs/                    个人资料和学习笔记
docs/build-logs/                 逐批实施记录
docs/narrative/                  面试故事档案
docs/qa/                         个人问答记录
artifacts/                       被 Git 忽略，含两个核对脚本
```

后四个个人资料目录现在已经在上一个提交 `d097b5f` 里进了仓库。是否把它们从历史里移除，是用户单独要决定的事，不属于这个 Plan。

本 Plan 所在的 `docs/plans/` 同样在那个提交里。所以本 Plan 是「已跟踪、有改动」，会出现在 `git status` 里。不要把它加进这次提交。

### 归档文件还没有的情况

归档目录的六个文件是第 6 步产出的。如果真实运行没通过、没有归档，这一步只提交前 9 个文件。

那时要把附录 F 脚本里的 `COMMIT_FILES` 改成只有前 9 个文件，再跑核对命令。第 7 步的三条 `git add` 里，去掉第三条。

## 附录 E：离线验证评测链路的脚本

存到 `artifacts/repro/s1_testfix_offline.py`。`artifacts/` 被 Git 忽略，不会进提交。这个脚本只在第 4 步用一次。

```python
"""离线验证：新任务 checkout_discount_testfix 能走通评测脚本的全流程。

用假模型按剧本输出，不联网。验证的是评测器这条链路本身：
复制题目 → 装配运行 → 执行 → 独立验收 → 写产物。
同时核对 Trace 里的工具顺序和结果，所以它要在临时目录销毁之前读完。
"""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from page.evaluation.evaluator import BenchmarkEvaluator  # noqa: E402

TASK_ID = "checkout_discount_testfix"
# 剧本里只有两个工具调用：先改文件，再跑测试。
EXPECTED_TOOL_SEQUENCE = ["patch_file", "run_shell"]

with tempfile.TemporaryDirectory(prefix="page-s1-offline-") as temp_dir:
    scratch = Path(temp_dir)
    evaluator = BenchmarkEvaluator(
        benchmark_path=ROOT / "benchmarks" / "coding_tasks.json",
        artifact_path=scratch / "artifact.json",
        workspace_root=scratch / "workspaces",
        task_ids=[TASK_ID],
        max_total_runs=1,
    )
    artifact = evaluator.run()

    row = artifact["rows"][0]
    workspace = scratch / "workspaces"
    trace_path = workspace / row["run_dir_relpath"] / "trace.jsonl"
    events = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    executed = [event for event in events if event.get("event") == "tool_executed"]
    sequence = [event.get("name") for event in executed]
    statuses = [event.get("tool_status") for event in executed]

    print("task            :", row["id"])
    print("tool_protocol   :", row["tool_protocol"])
    print("passed          :", row["passed"])
    print("stop_reason     :", row["stop_reason"])
    print("tool_steps      :", row["tool_steps"])
    print("verifier_passed :", row["verifier_passed"])
    print("tool sequence   :", sequence)
    print("tool statuses   :", statuses)
    print("trace_detail    :", artifact["reproducibility"].get("trace_detail"))

    assert row["passed"] is True, row
    assert row["tool_protocol"] == "native", row["tool_protocol"]
    assert row["verifier_passed"] is True, row
    assert sequence == EXPECTED_TOOL_SEQUENCE, sequence
    assert statuses == ["ok", "ok"], statuses
    assert artifact["reproducibility"].get("trace_detail") is False

print("offline check passed")
```

**怎么用这个脚本（第 4 步）：**

```shell
uv run --locked --offline python artifacts/repro/s1_testfix_offline.py
```

算通过的结果：最后一行是 `offline check passed`，退出码为 0。中间会打印工具顺序 `['patch_file', 'run_shell']` 和两个 `ok`。

**这个脚本依赖第 3 步。** 它会核对产物里的 `trace_detail` 字段，那个字段是第 3 步才加的。所以必须做完第 3 步再跑它。

写 Plan 时这个脚本在仓库外的临时副本里跑通过一次。如果执行时报错，先对照本节原文检查脚本有没有抄错，不要改产品代码。

## 附录 F：核对脚本的原文

存到 `artifacts/repro/s1_checks.py`。第 0 步就要存，后面每一步的核对都用它。

它做四件事，每个子命令通过时退出码为 0，不通过时非零并说明原因：

- `defaults`：核对评测脚本的三个默认值。
- `commit`：提交前核对暂存区。暂存的文件必须和 Plan 附录 D 的清单**完全一样**，多了少了都报错。
- `trace`：核对真实运行的 Trace。
- `secrets`：归档前搜密钥。

写 Plan 时，这个脚本的每条路径都在仓库外的临时副本里跑过，包括该失败的用例。它在 PowerShell、cmd 和直接调用下结果一致。

```python
"""S1 收尾 Plan 的核对命令。一次写成一个文件，shell 里只留一行调用。

为什么不用 `python -c "..."`：长命令里的引号和百分号在 PowerShell、cmd、Git Bash 里
被解释得不一样，同一条命令换个 shell 就可能失败。放进文件就没有这个问题。

用法（都在仓库根目录运行）：
    uv run --locked --offline python artifacts/repro/s1_checks.py defaults
    uv run --locked --offline python artifacts/repro/s1_checks.py commit
    uv run --locked --offline python artifacts/repro/s1_checks.py trace
    uv run --locked --offline python artifacts/repro/s1_checks.py secrets

每个子命令通过时退出码为 0，不通过时退出码非零并说明原因。
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = "benchmarks/results/s1-real-model-2026-12-05"
RUNS = "artifacts/provider-workspaces/deepseek/checkout_discount_testfix/bench_repo_testfix/.page/runs"

# 唯一一次提交的清单，和 Plan 附录 D 一字不差。
# 这个仓库在 GitHub 上是公开的，docs/ 下的个人资料和过程记录（my-docs、build-logs、
# narrative、qa、plans）不在清单里。只要暂存内容和清单严格相等，它们就进不来。
# 注意：.gitignore 里有 /tests/，tests/ 下的新文件要 git add -f 才加得进来。
COMMIT_FILES = (
    "page/evaluation/evaluator.py",
    "page/evaluation/provider_experiments.py",
    "scripts/run_provider_experiments.py",
    "benchmarks/coding_tasks.json",
    "tests/fixtures/bench_repo_testfix/checkout.py",
    "tests/fixtures/bench_repo_testfix/test_checkout.py",
    "tests/fixtures/bench_repo_testfix/README.md",
    "tests/regression/test_evaluator.py",
    "tests/regression/test_testfix_task.py",
    "benchmarks/results/s1-real-model-2026-12-05/README.md",
    "benchmarks/results/s1-real-model-2026-12-05/deepseek-benchmark.json",
    "benchmarks/results/s1-real-model-2026-12-05/trace.jsonl",
    "benchmarks/results/s1-real-model-2026-12-05/task_state.json",
    "benchmarks/results/s1-real-model-2026-12-05/report.json",
    "benchmarks/results/s1-real-model-2026-12-05/checkout.after.py",
)


def staged_paths():
    """返回暂存区里的路径。路径里的非 ASCII 字符按原文解码，不会被转成八进制转义。"""
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false", "diff", "--cached", "--name-only"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return [line for line in result.stdout.splitlines() if line.strip()]


def check_defaults():
    """核对评测脚本的三个默认值：原生协议、输出上限 1024、详细采集默认关闭。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_provider_experiments as module

    args = vars(module.build_arg_parser().parse_args(["--output-json", "x"]))
    assert args["tool_protocol"] == "native", "tool_protocol default is %r, want 'native'" % args["tool_protocol"]
    assert args["max_new_tokens"] == 1024, "max_new_tokens default is %r, want 1024" % args["max_new_tokens"]
    assert args["trace_detail"] is False, "trace_detail default is %r, want False" % args["trace_detail"]
    print("defaults ok: %s %s %s" % (args["tool_protocol"], args["max_new_tokens"], args["trace_detail"]))


def check_commit():
    """提交前核对暂存区。暂存的文件必须和 Plan 附录 D 的清单完全一样。"""
    staged = staged_paths()
    extra = sorted(set(staged) - set(COMMIT_FILES))
    missing = sorted(set(COMMIT_FILES) - set(staged))
    assert not extra, "these must NOT be in this commit: %r" % extra
    assert not missing, "these are in the plan but not staged: %r" % missing
    print("staged: exactly the %d files listed for this closeout." % len(COMMIT_FILES))


def check_trace():
    """核对真实运行的 Trace：三种工具都出现过，没有调用被截断，详细采集生效。"""
    runs = ROOT / RUNS
    candidates = sorted(runs.glob("run_*"), key=lambda path: path.stat().st_mtime)
    assert candidates, "no run directory under %s. did the real-model run finish?" % RUNS
    run = candidates[-1]
    events = [
        json.loads(line)
        for line in (run / "trace.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    executed = [event for event in events if event.get("event") == "tool_executed"]
    names = [event.get("name") for event in executed]
    statuses = [(e.get("name"), e.get("tool_status"), e.get("tool_error_code")) for e in executed]
    requests = sum(1 for event in events if event.get("event") == "model_http_request")

    print("run:", run.name)
    print("tools:", names)
    print("statuses:", statuses)
    print("http requests:", requests)

    missing = [name for name in ("read_file", "patch_file", "run_shell") if name not in names]
    assert not missing, "missing tools in the trace: %r. the coding chain did not complete." % missing
    truncated = [e for e in executed if e.get("tool_error_code") == "invalid_tool_call"]
    assert not truncated, "a tool call was rejected as invalid (probably truncated). raise --max-new-tokens and rerun."
    assert requests, "no HTTP request recorded. --trace-detail did not take effect."
    print("trace check passed")


def check_secrets():
    """归档前搜密钥特征。命中任何一个都停下，不归档。"""
    pattern = re.compile(r"sk-[A-Za-z0-9]{16,}|Bearer [A-Za-z0-9._-]{16,}|x-api-key")
    root = ROOT / ARCHIVE
    assert root.is_dir(), "archive directory does not exist yet: %s" % ARCHIVE
    hits = [
        (str(path.relative_to(ROOT)), match.group(0)[:12])
        for path in sorted(root.rglob("*"))
        if path.is_file()
        for match in [pattern.search(path.read_text(encoding="utf-8", errors="replace"))]
        if match
    ]
    assert not hits, "secret-shaped text found in the archive: %r" % hits
    print("no secret patterns found")


COMMANDS = {
    "defaults": check_defaults,
    "commit": check_commit,
    "trace": check_trace,
    "secrets": check_secrets,
}


def main(argv):
    if argv == ["commit"]:
        check_commit()
        return 0
    if len(argv) == 1 and argv[0] in COMMANDS:
        COMMANDS[argv[0]]()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```
