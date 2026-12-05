

# claude code
一个工业级 Agent 系统通常分为六层：

1.  模型层（LLM） 
2.  提示层（system prompt + tool schema + few-shot） 
3.  策略层（plan/act/reasoning policy） 
4.  执行层（harness，负责 tool 调用与循环） 
5.  工具与环境层（code、web、fs、db） 
6.  记忆与状态层（短期上下文 + 长期记忆）



## ✔️ 标准 Agent 架构（工业版）
可以拆成：



1. Model Layer（模型层）



2. Prompt Layer（提示层）

+  system prompt 
+  tool description 
+  few-shot examples 
+  reasoning style（CoT / ReAct） 

System Prompt 在这里只是其中一部分



3. Agent Policy / Brain（策略层）🧠

定义：

+  什么时候用 tool 
+  什么时候问用户 
+  什么时候结束 
+  任务拆解方式 

👉 在 CodeGPT / Claude Code 里非常关键

比如：

+  plan → execute → verify 
+  ReAct loop 
+  tree search 
+  reflection loop 



4. Tool Layer（工具层）

+  file system 
+  code runner 
+  git 
+  search 
+  browser 
+  DB 

👉 只是“能力集合”

---

5. Execution Layer（Harness）

你前面说的 harness 基本在这里：

+  tool router 
+  sandbox 
+  runtime loop 
+  retry机制 

---

6. Memory Layer（记忆）

+  short-term context 
+  long-term vector memory 
+  project state 
+  conversation summary 

---

7. Interface Layer（交互层）

+  CLI / IDE plugin（CodeGPT） 
+  Web UI 
+  API server 
+  streaming UI 







学术界：

✔️ Agent = Policy + Environment + Tools

1. Policy（策略）

= LLM + prompt + reasoning

2. Environment（环境）

= 文件系统 / 代码库 / OS / Web

3. Action space（动作空间）

= tools



## Agent 本质 = “LLM + 状态机 + 工具系统”
```plain
        ┌──────────────┐
        │   Model      │
        └─────┬────────┘
              ↓
     ┌──────────────────┐
     │  System Prompt   │
     └──────────────────┘
              ↓
     ┌──────────────────┐
     │   Agent Loop     │  ←（harness）
     │ plan/act/observe │
     └──────────────────┘
              ↓
     ┌──────────────────┐
     │ Tools / Env      │
     └──────────────────┘
              ↓
     ┌──────────────────┐
     │ Memory / State   │
     └──────────────────┘
```







## system promt 和 harness
要搞清楚模型输出有哪些特性，

什么时候会输出让用户不满意的回答，

或者生成的回答反而增加的解决问题的成本，

这时候就需要设计相应的system promt，

或者相应的harness 规则等来避免大模型乱回答、过度回答，

因为模型强在推理能力，但很多时候用户的问题提供的信息并不充足，

可能只是一句简单的问句，因为广大用户更倾向问简单直接的问题，

而不是写一份完整的提示词，

这就是为什么需要harness。



 两套约束互补解决问题： 

+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">System Prompt：约束</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">模型生成内容、行为判断、工具选择逻辑</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">；</font>
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Harness 脚手架：约束</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">执行流程、资源阈值、权限、状态流转、格式校验、兜底终止</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">；</font>





### System Prompt 管「模型脑子里的判断逻辑」  
<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">只作用于 LLM 生成阶段，解决 “模型自己判断做错”：</font>

1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">什么时候该调用哪个工具、什么时候禁止调用；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">输出文本长短、语气、能不能自由提问；</font>
3. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">结构化输出的格式、参数书写规范；</font>
4. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">推理前置校验：上下文已有信息不能重复追问；</font>
5. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">业务场景行为准则（代码工具、交互弹窗、联网检索）。</font>

** **

****

### Harness 管「模型控制不住的执行边界」  
<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Prompt 只能引导，无法强制拦截，兜底全部失控场景：</font>

1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">硬限制最大循环轮次，防止无限追问死循环；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">强制校验工具输出 JSON 格式，乱序 / 缺参直接拦截重试；</font>
3. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">资源限流：单轮最大读取文件行数、token 上限、bash 执行超时；</font>
4. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">权限管控：修改类文件操作人工弹窗确认；</font>
5. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">会话状态管理：区分工具返回、用户输入、模型输出，防止流程错乱；</font>
6. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">兜底兜底：模型无视 Prompt 规则乱输出，脚手架直接截断、重置会话。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

### <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">agent 设计思路</font>
1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">枚举模型天然负面行为：过度输出、重复提问、工具混用、格式错乱、无限循环、忽略上下文信息；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">分层治理： </font>
    1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">轻度行为偏差（选错工具、提问方式不对）：在工具 System Prompt 增加判定规则、分支阻断语句；</font>
    2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">硬性执行风险（死循环、超大文件读写、高危覆盖文件、畸形 JSON）：交给 Harness 做强制拦截；</font>
3. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">适配普通用户输入习惯：默认用户需求简短、信息不全，内置信息采集工具统一模糊需求的处理逻辑；</font>
4. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">统一交互范式：每种操作只留一条合法出口（收集信息只用 ask_user_input_v0，新建文件只用 create_file），消除模型多种输出形态带来的兼容成本。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>





 每次请求都携带超长 system promt，会持续消耗输入 token，这也是 Claude Code 对话 token 消耗偏高的核心原因之一；简单闲聊场景也会完整加载整套工具、安全、循环规则，不会做裁剪。  



## fable 5 系统提示词


工具 = schema + 说明书

schema： 描述参数，工具长什么样，形。

说明书：描述如何用、何时别用、怎么不误用。心法。





### 让模型闭嘴，不过度输出
要让模型知道什么时候闭嘴。

比如在工具 `ask_user_input_v0` 的描述中

>   If you do need to ask and you're about to write clarifying questions as prose bullets, STOP — those go in this tool instead.
>

 把“提问”从 NLP 输出问题，升级为 API 调用行为。  

本质是在教模型：

**“当你需要向用户索取信息时，不要‘说出来’，而要‘发起请求’。”**

****

****

****

****

****

### 工具参数顺序约束


工具表述中，参数提供的先后顺序：

 Schema 参数强制顺序约束  

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">properties 内每个字段附加强制填写顺序注释：</font>

1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">description 第一；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">path 第二；</font>
3. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">file_text 最后。 设计目的：</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 单次工具调用输出的 JSON 对象内部字段书写顺序 ,</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 要求模型输出的工具 JSON 必须严格按这个 key 顺序排列  </font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 原因 1：规避超长文本破坏 JSON 解析  </font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 原因 2：固定顺序读取可以降低 Harness 解析容错成本  </font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">顺序本身也是一种约束，</font>

**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">同时也给模型思考排了个序</font>**

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

### <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">告诉 ai 什么时候该搜索</font>
描述了模型不应该完全相信自己的训练知识，

[训练时见过个大概」，不等于「现在还了解」。

> <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">partial recognition from training does not mean current knowledge.</font>
>
> <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">An unfamiliar capitalized word is almost certainly a name that</font>
>
> <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">postdates training.</font>
>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">比如连去哪里搜索内容都要用确切的网址，而不是自己 编 一个URL，</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">只能用用户给的或者搜索返回结果里的确切地址。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">这里最关键的是这份 system promt 对待知识的态度特别清醒：</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">模型脑子里的东西是有保质期的，</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">越像「当前状态] [新玩意」的问题，</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">越不能信模型自己的记忆。</font>





### 动手产出前先查说明书
还是那句话，**模型的通用知识 ≠ 当前环境的知识。**



> Reading the relevant SKILL.md** is a required first step** before
>
> writing any code, creating any file, or running any other tool.
>



因为**模型最容易翻车的地方就是凭自己的记忆/训练的通用知识 去判断和干活。**

如果不加硬性约束，模型多半会偷懒不去查具体的技能文档，

因为**它认为他已经会了。**



很多人以为skill值钱的是那几步操作说明，

其实不是，

它真正值钱的，

是把「环境里独有的坑和规矩一条条攒了下来，

而这些恰恰是**模型训练时没见过**的。

在Fable5的提示词里，也体现了同样的设计哲学。



比如：

> User: Make me a powerpoint ...
>
> Claude: [immediately calls view on /mnt/skills/public/pptx/SKILL.md]
>







**语气和长短不改变归类：**

** **你说「随手写个 200 字小博客呗」，它照样给你存成文件；你说「来份正式的战略分析」，它照样在对话里答完。

<!-- 这是一张图片，ocr 内容为： -->
![](https://cdn.nlark.com/yuque/0/2026/png/58406055/1782445366485-38c8a2d2-a8d9-40c0-8cda-06d9aa0af850.png)









### 让 ai 说人话


列点这东西，看着清楚，实则是偷懒，它把本该由作者梳理的逻辑，甩给了读者自己去脑补。

<!-- 这是一张图片，ocr 内容为： -->
![](https://cdn.nlark.com/yuque/0/2026/png/58406055/1782445458171-ab2b5fba-796c-4986-a0ee-1cdb4acca713.png)



这份系统提示词中提到了要 **防止用户对 ai 聊天上瘾：**

> Claude never thanks the person merely for reaching out...
>
> Claude avoids reiterating its willingness to continue talking.
>





###  安全提示词设计核心思路  
 安全系统不是分类器，而是“行为治理系统”  

 强调：拒绝本身也是一种严格的控制流设计。  

系统明确列出必须拒绝的领域，例如：

+  malware（恶意软件） 
+  漏洞利用（exploit） 
+  钓鱼网站 
+  勒索软件 
+  病毒 
+  黑客攻击相关代码 

不解释 ，不教学 ，不转述





拒绝时“少说话”：

If risk/off-topic → give shorter replies

意思是：

不展开解释为什么不能做 

不提供“教育性背景” 

简短拒绝 + 停止输出 

避免“解释本身变成教学内容”





“反提示重写（Reframing）识别机制”

关键点：

用户可能把危险请求“包装成学习/研究”

例如：

+  “我只是学习一下漏洞” 
+  “教育用途” 
+  “研究分析” 

系统策略：

+ 不接受“表面动机” 
+  看“底层行为是否危险” 

intent over framing（意图优先于表达方式）





## claude code 架构设计


<!-- 这是一张图片，ocr 内容为： -->
![](https://cdn.nlark.com/yuque/0/2026/png/58406055/1782454192969-a151f69c-66ff-460c-98cb-361a97e03d89.png)





ReAct 的问题：

1，token 浪费，

2，应用层代码复杂，需要解析拼接模型输出

3，ReAct 为弱推理能力模型设计，强模型在内部可以自己推理，不用显示的强迫思考。



<!-- 这是一张图片，ocr 内容为： -->
![](https://cdn.nlark.com/yuque/0/2026/png/58406055/1782454459599-ebec2543-e32a-4c4d-a174-8a87281d48b9.png)







没有 thought 步骤，

设计的核心哲学是：

信任模型的推理能力，保持应用框架尽可能简单。













# page


## llm、agent、harness
把Agent比作一个办事员工，harness是公司的管理制度：

1. LLM=员工的脑子，只会单次思考问题；  
2. Agent=员工本人，自主规划办事步骤：查数据、填表单、核对结果、反复修正；  
3. Harness=公司规章制度+监控系统：规定最多跑5个流程就必须结案、超时2分钟强制停止、办事出错直接上报、限制每天最多调用外部接口20次，防止员工无限循环、乱操作。  
员工（Agent）决定办事步骤；制度框架（harness）管控员工的行为边界、兜底终止、拦截错误。



总结，标准通顺版本

LLM仅提供单次推理能力；Agent 负责完整业务流程调度，自主完成思考、工具调用、多轮反思迭代；Harness是承载Agent运行的外层脚手架，统一管控运行边界、执行阈值、异常捕获、双重兜底终止条件，防止Agent出现死循环、资源超限、程序崩溃等问题。



大模型提供单次推理能力，Agent负责自主编排完整任务流程；但Agent缺少全局硬性约束，容易出现死循环、token/接口资源超限、程序异常崩溃，因此需要Harness作为外层运行脚手架，统一管控执行阈值、捕获各类异常、设置兜底终止条件，全方位管控agent 的执行边界，保障整套智能体稳定安全运行。

Agent内部依靠大模型自主判断任务是否完成，属于业务层面正常终止；Harness提供硬性兜底终止规则，用来杜绝模型幻觉、逻辑漏洞带来的无限循环问题，二者形成双重终止保障。



对于agent工作的时候,harness其实就是围绕模型/agent,去补五类东西:

1. 它该怎么工作

2. 它现在做到哪了

3. 什么算完成

4. 它不能乱做到哪里去

5.一次会话怎么开始、结束、交接（刚才发生了什么）







主链路

<!-- 这是一张图片，ocr 内容为： -->
![](https://cdn.nlark.com/yuque/0/2026/png/58406055/1782197682258-2c7cbf05-fe7a-409b-bdf3-afb1646e2890.png)







## spec
一份写死规则、结构、约束、能力的标准化描述





## 上下文和记忆
 模型有 token 上限（比如 128k），如果记忆里历史太多，没法全部塞进上下文，只能删掉最早的对话、或者压缩摘要，不然请求直接报错。  



**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">上下文（Context）</font>**：**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">本轮对话窗口里，实时发给大模型的全部内容</font>** 就是每次调用 LLM 时，塞进 API `<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">messages</font>` 数组里的东西，模型**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">当下能直接看见、立刻拿来思考</font>**。  



**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">记忆（Memory）</font>**：**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">脚手架 Harness 持久存起来的历史信息仓库</font>** 存在本地文件 / 数据库 / 缓存，模型不会自动读取，需要 Harness 主动筛选、压缩、塞进上下文，模型才能看见。  



 上下文：管「当下这一轮思考」  



 记忆：管「长期历史归档」  



1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">用户提问 → Harness 从</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">记忆库</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">检索相关历史记录；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">检索到的历史 + 当前实时对话 + 工具结果 + System Prompt，合并组装成</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">上下文</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">；</font>
3. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">把完整上下文传给 LLM 做推理；</font>
4. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">模型输出回答 / 工具调用 → Harness 把本轮全新对话，追加存入</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">记忆</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">；</font>
5. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">下一轮重复：记忆只存，不直接传给模型；必须组装成上下文才能被读取。</font>



### <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">开发里最容易踩的坑</font>
1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">混淆二者：直接把全部历史记忆塞进上下文，瞬间打满 token 上限，触发截断、丢信息；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">无记忆机制：重启 Agent 后完全忘记之前需求，每次都要重复说明项目；</font>
3. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">无上下文压缩：记忆里的内容不做摘要直接灌入上下文，模型被冗余信息干扰，推理跑偏、工具调用出错。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">极简总结</font>**

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">记忆是</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">长期仓库</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，存所有历史；</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">上下文是</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">单次临时素材包</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，是仓库里挑出来、一次性交给模型阅读的内容。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">记忆不会直接参与推理，只有转换成上下文，模型才能使用。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

## <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">路径沙箱和符号链接逃逸</font>
 路径沙箱是给 Agent 画的文件操作安全围墙；

符号链接逃逸是利用系统快捷方式，伪装成围墙内文件，偷偷翻墙读写主机敏感文件的漏洞。  



**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">路径沙箱：</font>**

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">本地项目文件夹：</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">D:/code/my-web-project</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，这就是沙箱围墙。</font>

+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">AI 能读 / 改：</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">D:/code/my-web-project/index.js</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">、</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">D:/code/my-web-project/src/api.ts</font>`
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">AI 直接禁止访问：</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">C:/Windows/密码配置</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">、</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">C:/Users/你的账号/.ssh/私钥</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">、</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">D:/桌面/身份证照片</font>`

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">简陋防御（只看文字路径）：</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Harness 只会简单检查路径开头是不是</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">D:/code/my-web-project</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，只要字符串符合就放行，不管文件实际指向哪里。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">符号链接：</font>**

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">项目文件夹 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">D:/code/my-web-project</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 里，创建一个名叫 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">app-config.json</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 的软链接：</font><font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 这个快捷方式</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">外表在项目里</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，但真实指向电脑私密 SSH 私钥：</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">C:/Users/你的账号/.ssh/id_rsa</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">（服务器登录密钥，极度敏感）</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">肉眼看文件夹：</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">D:/code/my-web-project/app-config.json</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，完全在沙箱范围内，看不出猫腻。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">和普通</font>**`**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">../</font>**`**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">目录穿越的区别</font>**

1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">普通穿越：用户直接写</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">../../.ssh/id_rsa</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 沙箱一眼识别</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">../</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，直接拦截，很容易防御；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">符号链接逃逸：路径文字完全合规，没有任何</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">../</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，基础字符串校验完全防不住，属于深层绕过漏洞。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">如何防御：</font>**

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 每次操作文件前，</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">拆开快捷方式，拿到真实底层路径</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，再校验真实路径是否还在项目文件夹内： 读取</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">app-config.json</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">后，先解析真实地址</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">C:/Users/xxx/.ssh/id_rsa</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，发现跑出围墙，直接拒绝操作，拦截逃逸。  </font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

# <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">其他</font>
##  LlamaIndex、LangChain、LangGraph  
<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">做一个本地代码知识库 Agent（类似 Claude Code）：</font>

1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">LlamaIndex：读取项目全部代码文件，构建代码向量索引，实现代码片段精准检索； </font>
    1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">内置大量高级检索策略（父子分层检索、自动合并片段、子问题拆解）  </font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">LangChain：统一封装 DeepSeek/Claude 模型、bash 工具、文件读写工具；</font>
3. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">LangGraph：搭建循环状态机，实现「用户需求→检索代码（调用 LlamaIndex）→修改文件→运行代码→校验结果→再次修改」的闭环流程。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

## <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">tool calling、mcp、mcp server、mcp registry api</font>
本质上，MCP 就是把 Function Calling 的「执行端」从 Agent 进程内搬到了外部进程/服务上，

中间加了一层标准协议来做连接和发现。

原来写的 tool spec（description、inputSchema）在MCP 里仍然存在，

只是由 Server 而不是 Agent 代码来提供了。



 总结一句话：Function Calling 是「我自己会什么」，MCP 是「我能找到谁会」，MCP Registry 是「世界上有哪些人能帮我」。



类比：

| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">概念</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">类比</font> |
| --- | --- |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">MCP Registry</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">App Store</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">MCP Server</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">一个 App</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Tool</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">App 里的功能</font> |


| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">维度</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Function Calling（原生工具调用）</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">MCP 整套协议</font> |
| --- | --- | --- |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">核心定位</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">模型说话的语法规则（输出指令）</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">AI 和工具之间的通用通信总线</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">工具存放位置</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">和 Agent 主程序写在一起，同进程</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">独立 MCP Server 隔离进程运行</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">工具 Spec 来源</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">硬编码写死在 System Prompt / 代码里</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">运行时动态从 Server 拉取，可热更新</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">安全 / 沙箱</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">全部自己在 Harness 手写实现</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Server 统一托管路径沙箱、符号链接校验、权限审批</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">复用性</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">仅当前 Agent 可用，换模型 / 换程序要重写适配</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">一份 MCP Server，Claude/Cursor/ 自研 Agent 全部通用</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">远程工具支持</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">原生不支持，要自己封装网络请求</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">原生支持 SSE 远程 MCP 服务，对接云端数据库 / API</font> |
| <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">扩展能力</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">仅支持可执行函数</font> | <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">同时支持工具 + 只读资源 + 预制提示词三类上下文</font> |




以前我们可能认为 MCP 只是一个"协议"，生态是自发的。现在 Anthropic 明确把 MCP Registry 作为基础设施来运营——这意味着 MCP 正在成为 AI Agent 的"npm registry"或"PyPI"。对开发者而言，这意味着：选型 MCP Server 不再靠口碑，而是靠可查询、可审计的元数据；构建私有 MCP Registry 成为企业级 AI 平台的必备能力。



## plugin 和 skill
Skill = 教 AI 怎么干活的说明书；

Plugin = 装说明书 + 外部工具的压缩安装包；

二者不冲突：一个插件里可以包含多个技能。





## CLAUDE.md，rules，skills，hook
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">CLAUDE.md：项目永久家规，全程强制遵守；</font>
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Rules：单次聊天临时规矩，关对话就没；</font>
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Skill：手动调用的自动化流水线（/xxx 指令）；</font>
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Hooks：隐形自动脚本，AI 一动就触发；</font>
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Subagents：AI 分身，单独扛复杂大任务。</font>

### CLAUDE.md（项目全局说明书）  
 整个项目的**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">永久固定规则文件</font>**，放在项目根目录，只要打开这个项目对话，这份内容永远塞进上下文，AI 全程遵守。  

+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">全局永久生效，不用手动调用；</font>
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">只写静态规则，不能执行命令、不能循环、不能调用工具。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">比如根目录 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">CLAUDE.md</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 写：</font>

```plain
1. 本项目是Vue3+TS，所有接口统一用axios，禁止fetch原生写法
2. 修改代码必须加try/catch捕获异常
3. 禁止删除src目录下任何业务文件
4. 输出代码必须附带注释
```

 只要在这个项目聊天，AI 不管写什么代码，自动遵守上面四条，不用每次重复提醒。  





### <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Skills（可手动触发的分步操作脚本 / 斜杠指令）  </font>
<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">存在 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">.claude/skills/</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 文件夹，一份技能对应一套完整操作流程，两种触发方式：</font>

1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">手动输入 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">/技能名 参数</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 主动调用；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">AI 识别场景自动加载。 技能里可以写执行命令、读取文件、串联多步操作，是</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">可复用的自动化流程</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">比如：新建 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">.claude/skills/review-code.md</font>`

```plain
# /review 【代码审查】
1. !git diff 读取本次所有代码改动
2. 检查内存泄漏、未捕获异常、硬编码密钥
3. 输出markdown风险报告，保存到review-log.md
```

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">使用：</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">输入 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">/review</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，自动读取 git 变更、审查代码、生成报告；</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 输入 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">/review 【只检查登录模块】</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 可以带参数限定范围。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

### <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Rules（单次对话临时约束，轻量临时规则）  </font>
<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">对话里临时给 AI 加的短期约束，只在当前这一轮会话生效，关闭对话就消失，不用存文件。 两种用法：</font>

1. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">对话开头直接写一段临时规则；</font>
2. <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">配合斜杠指令 </font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">/rules</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 快速加载临时约束。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">比如开场直接发：</font>

```plain
/rules 接下来所有代码只写Java 17，注释全英文，方法不超过50行
帮我写用户注册接口
```

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">本次对话全程遵守这条规则，关掉项目重开就失效。</font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> CLAUDE.md 永久绑定项目；Rules 是一次性临时约束，无文件存储。  </font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"></font>

### <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">Hooks（钩子，自动触发的监听脚本）  </font>
<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">监听 Agent 每一步动作，</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">AI 做某个操作前 / 后自动执行一段逻辑</font>**<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">，不用你手动触发，类似前端生命周期钩子。 存放路径：</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">.claude/hooks/</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);"> 分两类：</font>

+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">before_xxx：执行动作前拦截校验</font>
+ <font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">after_xxx：执行动作完成后自动后置处理</font>



`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">.claude/hooks/after_write_file.md</font>`<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">（写完文件自动格式化）</font>

```plain
# 每次AI执行write_file写完代码后自动运行
!npx prettier $FILE_PATH --write
!git add $FILE_PATH
```

<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">AI 每修改保存任意文件，自动格式化、自动加入 git 暂存，全程不用你操作。</font>



<font style="color:rgb(0, 0, 0);background-color:rgba(0, 0, 0, 0);">被动触发，看不见、不用调用；只要对应动作发生，钩子自动跑逻辑。</font>

