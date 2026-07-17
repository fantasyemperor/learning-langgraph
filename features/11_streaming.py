# =============================================================
# features/11_streaming.py
# 讲解特性：流式输出（Streaming）
#   - graph.stream() 支持多种 stream_mode：
#       * "values"  : 每个节点后输出「完整状态快照」
#       * "updates" : 每个节点后只输出「该节点产生的状态增量」
#       * "messages": 逐 token 输出 LLM 生成的消息（类似打字机）
#       * "custom"  : 节点中用 yield 自定义流式内容
#       * "events"  : 底层事件流（最细粒度）
# 运行：python features/11_streaming.py
# =============================================================

# 把项目根目录加入模块搜索路径，保证从子目录直接运行也能导入 models 等模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 解决 Windows 控制台默认 GBK 编码无法打印 emoji/特殊符号的问题：把标准输出改为 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# 类型提示
from typing import TypedDict, Annotated, Iterator

# 消息类型与归约器（add_messages 来自 langgraph.graph）
from langchain_core.messages import HumanMessage
from langgraph.graph import add_messages

# 图构建
from langgraph.graph import StateGraph, START, END

# 本项目 DeepSeek 模型
from models.llm import get_deepseek_llm


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：消息列表。"""
    messages: Annotated[list, add_messages]


# ---- 2. 定义节点 ----
def chat(state: State) -> dict:
    """节点：让 DeepSeek 基于当前消息生成回复。"""
    # 调用模型（返回的是消息对象）
    reply = get_deepseek_llm().invoke(state["messages"])
    # 把回复追加回状态
    return {"messages": [reply]}


# ---- 3. 构建图 ----
builder = StateGraph(State)
builder.add_node("chat", chat)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
graph = builder.compile()


# ---- 4. 不同 stream_mode 演示 ----
if __name__ == "__main__":
    inputs = {"messages": [HumanMessage(content="用一句话解释什么是 LangGraph。")]}

    # (a) stream_mode="values"：每步后给出完整状态
    print("===== stream_mode='values' =====")
    for chunk in graph.stream(inputs, stream_mode="values"):
        # chunk 是整个状态的快照
        if chunk.get("messages"):
            print("状态快照消息数：", len(chunk["messages"]))

    # (b) stream_mode="updates"：每步后给出「增量」
    print("\n===== stream_mode='updates' =====")
    for chunk in graph.stream(inputs, stream_mode="updates"):
        # chunk 形如 {"chat": {"messages": [...]}} 表示 chat 节点的更新
        print("节点增量：", list(chunk.keys()))

    # (c) stream_mode="messages"：逐 token 流式输出 LLM 内容
    print("\n===== stream_mode='messages' =====")
    for msg_chunk, meta in graph.stream(inputs, stream_mode="messages"):
        # msg_chunk 是消息的流式片段，meta 包含来自哪个节点
        if hasattr(msg_chunk, "content") and msg_chunk.content:
            # 实时打印内容（end="" 不换行，形成打字机效果）
            print(msg_chunk.content, end="", flush=True)
    print()  # 收尾换行
