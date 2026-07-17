# LangGraph 学习型项目

一个**逐行中文注释**的 LangGraph 学习项目，覆盖从基础到高级的全部核心特性。
使用 **DeepSeek** 作为大模型（OpenAI 兼容协议），并接入 **LangSmith** 做链路追踪。

## 一、环境准备

```bash
# 1. 创建并激活虚拟环境（可选但推荐）
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置密钥（项目已生成 .env，内容如下，可按需修改）
#    LANGSMITH_API_KEY / DEEPSEEK_API_KEY / DEEPSEEK_MODEL / DEEPSEEK_BASE_URL
```

> `.env` 已包含你提供的 LangSmith 与 DeepSeek 密钥，开箱即用。
> 若需分享给他人，请改用 `.env.example` 模板，不要提交真实 `.env`。

## 二、运行方式

```bash
# 方式一：一键运行全部示例（带分隔标题）
python main.py

# 方式二：单独运行某个示例（推荐逐个学习）
python basics/01_state_graph.py
python features/09_tools_react.py
```

运行后可在 [LangSmith](https://smith.langchain.com) 的 `langgraph-learning` 项目下
查看每个图的执行链路、节点耗时与消息轨迹。

## 三、目录与特性对照

### 基础概念 `basics/`
| 文件 | 讲解特性 |
|------|----------|
| `01_state_graph.py` | `StateGraph` 基础图、节点、边、`START`/`END` |
| `02_state_schema.py` | `TypedDict` + `Annotated` + `add_messages` 归约器、自定义 reducer |
| `03_conditional_edges.py` | 条件边（路由函数动态分支） |
| `04_cycles.py` | 循环图（带环的迭代） |

### 高级特性 `features/`
| 文件 | 讲解特性 |
|------|----------|
| `05_persistence.py` | `SqliteSaver` 检查点持久化、断点续跑 |
| `06_human_in_loop.py` | `interrupt_before` + `Command(resume=)` 人在回路 |
| `07_time_travel.py` | `get_state_history` / `update_state` 时间旅行与分支重放 |
| `08_subgraph.py` | 子图（`add_node(子图)` 复用子流程） |
| `09_tools_react.py` | `@tool` + `ToolNode` + `create_react_agent` 预置 ReAct 智能体 |
| `10_multi_agent.py` | 多智能体 Supervisor 编排（主管路由多个 worker） |
| `11_streaming.py` | 流式输出 `values` / `updates` / `messages` 等模式 |
| `12_send_fanout.py` | `Send` API 动态扇出（并行分发子任务） |
| `13_command_routing.py` | `Command(goto=, update=)` 节点内动态路由与状态更新 |
| `14_long_term_memory.py` | `InMemoryStore` 跨线程长期记忆 |
| `15_reflection.py` | 生成→批评→重写的自我修正反思循环 |

## 四、学习建议

1. 先读 `config/settings.py` 与 `models/llm.py`，理解密钥与模型如何接入。
2. 按 `basics/` → `features/` 顺序阅读，每个文件顶部都有「讲解特性 + 运行方式」。
3. 每个文件 **每一行可执行代码都带中文注释**，对照运行输出理解执行流程。
4. 在 LangSmith 中可视化查看图结构，加深对「状态/节点/边」的理解。
