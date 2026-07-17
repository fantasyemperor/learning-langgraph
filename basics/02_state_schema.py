# =============================================================
# basics/02_state_schema.py
# 讲解特性：状态模式（State Schema）
#   - Annotated 配合「归约函数（reducer）」定义状态如何被合并
#   - add_messages 是 LangChain 提供的内置 reducer，专门用于消息列表
#     （新消息会被「追加」而不是「覆盖」，这是对话 agent 的关键）
#   - 也可以自定义 reducer（如把多个返回值做求和）
# 运行：python basics/02_state_schema.py
# =============================================================

# Annotated 用于给字段附加「元数据」（这里附加归约函数）
from typing import TypedDict, Annotated

# add_messages 是 LangGraph 内置的消息归约器：把新旧消息列表拼接起来
# 新版中它从 langgraph.graph 导出（早期版本在 langchain_core.messages）
from langgraph.graph import add_messages

# 导入消息类型：人类消息、AI 消息
from langchain_core.messages import HumanMessage, AIMessage

# 自定义归约器：把两次写入的列表「拼接」起来（演示自定义 reducer）
from langgraph.graph import StateGraph, START, END


# ---- 1. 自定义 reducer 函数 ----
# reducer 的签名是 (left, right) -> 合并结果
# 这里实现「合并两个列表」的归约逻辑
def concat_lists(left: list, right: list) -> list:
    """自定义归约器：把右侧列表追加到左侧列表后面。

    Args:
        left: 状态中已有的旧值
        right: 节点返回的新值
    Returns:
        合并后的列表
    """
    # 返回 left 与 right 拼接后的新列表
    return left + right


# ---- 2. 定义带 reducer 的状态 ----
class State(TypedDict):
    """演示两种状态字段：消息列表 + 自定义累加列表。"""
    # messages 字段使用 add_messages 归约：节点返回的消息会被追加
    messages: Annotated[list, add_messages]
    # logs 字段使用自定义 concat_lists 归约：节点返回的列表会被拼接
    logs: Annotated[list, concat_lists]


# ---- 3. 定义节点 ----
def add_msg(state: State) -> dict:
    """节点：向 messages 追加一条 AI 消息。"""
    # 打印现有消息数量
    print(f"[add_msg] 当前已有 {len(state['messages'])} 条消息")
    # 返回一条 AI 消息，add_messages 会把它追加到列表
    return {"messages": [AIMessage(content="这是一条由节点生成的 AI 回复")]}


def add_log(state: State) -> dict:
    """节点：向 logs 列表追加一条日志，并返回一段人类输入。"""
    # 返回日志条目 + 一条人类消息（演示两种 reducer 同时生效）
    return {
        "logs": ["节点执行了一次"],              # 会被 concat_lists 拼接
        "messages": [HumanMessage(content="用户补充提问")],  # 被 add_messages 追加
    }


# ---- 4. 构建图 ----
builder = StateGraph(State)
builder.add_node("msg", add_msg)   # 注册消息节点
builder.add_node("log", add_log)   # 注册日志节点
builder.add_edge(START, "msg")     # 入口 -> msg
builder.add_edge("msg", "log")     # msg -> log
builder.add_edge("log", END)       # log -> 出口
graph = builder.compile()


# ---- 5. 运行图 ----
if __name__ == "__main__":
    # 初始状态：messages 和 logs 都从空列表开始
    initial_state = {"messages": [HumanMessage(content="你好")], "logs": []}
    # 运行图
    result = graph.invoke(initial_state)
    # 打印最终 messages（会包含初始 + 两个节点追加的内容）
    print("\n最终 messages 数量：", len(result["messages"]))
    for m in result["messages"]:
        # 打印每条消息的角色与内容
        print(f"  - {type(m).__name__}: {m.content}")
    # 打印最终 logs（被拼接成多条）
    print("最终 logs：", result["logs"])
