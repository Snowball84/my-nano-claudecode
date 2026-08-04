# 项目摘要

> 生成时间：由 s02 Tool Use 项目中的 Agent 读取 README.md 与 requirements.txt 后创建。

## 一、项目是什么

**s02: Tool Use** —— learn-claude-code 教学系列第 02 课。核心主题是 **工具分发（Tool Dispatch）**：在 s01（只有 bash 一个工具）的基础上新增 4 个语义化工具（read_file / write_file / edit_file / glob），让 Agent 从"用 shell 命令翻译意图"升级为"直接调用对应工具"。

**设计哲学**：*"加一个工具，只加一行"* —— 新工具注册进 `TOOL_HANDLERS` 分发字典即可，主循环（LLM 调用 → stop_reason 判断 → 消息追加）与 s01 完全一致，一行不改。

## 二、核心机制

1. **工具定义**：`TOOLS` 数组用 JSON Schema 描述 5 个工具（bash、read_file、write_file、edit_file、glob）。
2. **工具分发**：`TOOL_HANDLERS = {工具名: 处理函数}` 查表分发。
   - s01：`output = run_bash(block.input["command"])`（硬编码）
   - s02：`output = TOOL_HANDLERS[block.name](**block.input)`（查表）
3. **加一个工具 = 两步**：`TOOLS` 数组加一条描述 + `TOOL_HANDLERS` 字典加一行映射。
4. **路径安全**：file tools 经 `safe_path` 校验，防止读写逃逸工作区；bash 不受限（留给 s03 权限层处理）。
5. **多工具调用**：模型可一次返回多个 tool_use，教学版按原始顺序逐个串行执行。

## 三、技术栈与依赖

依赖（来自仓库根目录 `requirements.txt`）：

| 包 | 最低版本 | 用途 |
|----|---------|------|
| `anthropic` | >=0.25.0 | Claude API 客户端，Agent 的 LLM 调用 |
| `python-dotenv` | >=1.0.0 | 加载 `.env` 中的 ANTHROPIC_API_KEY 等配置 |
| `pyyaml` | >=6.0 | YAML 解析（供教学系列其他课程使用） |

运行方式：`pip install -r requirements.txt`，配置 `ANTHROPIC_API_KEY`（及可选 `MODEL_ID`、`ANTHROPIC_BASE_URL`）后执行 `python code.py`。

## 四、与 s01 的差异

| 组件 | s01 | s02 |
|------|-----|-----|
| 工具数量 | 1（bash） | 5（+read/write/edit/glob） |
| 工具执行 | 硬编码 `run_bash()` | `TOOL_HANDLERS` 查表分发 |
| 路径安全 | 无 | `safe_path` 校验（file tools） |
| 主循环 | `while True` + `stop_reason` | 与 s01 完全一致 |

## 五、后续方向

s03 **Permission** —— 在工具执行前加一道权限门：判断该操作是否安全、是否需要用户批准。另外 CC 官方实现还涉及并发安全判断（只读可并发、写命令串行）、工具调用分批、5 步验证管线（Zod → validateInput → hooks → 权限 → 执行）等进阶话题（详见 README 折叠区）。
