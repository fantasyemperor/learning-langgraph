# =============================================================
# features/14_long_term_memory.py
# 讲解特性：跨线程长期记忆（Long-term Memory / Store）
#   - Checkpointer 只存「单次对话」的运行状态（按 thread_id 隔离、对话结束即失）
#   - Store（如 InMemoryStore）用于跨多次对话的「长期记忆」
#     典型用法：按 namespace + key 存用户画像/偏好，下次（新线程）对话读取
#   - 节点函数若声明 config: RunnableConfig 与 store 关键字参数，LangGraph 会自动注入
# 运行：python features/14_long_term_memory.py
# =============================================================

# 类型提示
from typing import TypedDict, Annotated

# RunnableConfig 是 LangGraph 注入的「运行配置」类型（含 thread_id、configurable 等）
from langchain_core.runnables import RunnableConfig

# 消息类型与归约器（add_messages 来自 langgraph.graph）
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import add_messages

# 图构建
from langgraph.graph import StateGraph, START, END

# InMemoryStore：进程内的长期记忆存储（生产可用 Sqlite/Redis 等后端）
from langgraph.store.memory import InMemoryStore


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：对话消息 + 当前用户名。"""
    messages: Annotated[list, add_messages]
    user_name: str


# ---- 2. 定义节点 ----
def save_if_provided(state: State, config: RunnableConfig, *, store) -> dict:
    """节点：若本次对话提供了用户名，就写入长期记忆 store。"""
    # 从 config 的 configurable 里取 user_id，作为这条记忆的 key
    user_id = config["configurable"].get("user_id", "anonymous")
    # 本次对话确实带上了用户名，才写入长期记忆
    if state.get("user_name"):
        # namespace 用于隔离不同类型记忆；put 写入/覆盖一条记忆
        store.put(("user_profile",), user_id, {"name": state["user_name"]})
        print(f"[save] 已把用户名写入长期记忆：{state['user_name']}")
    else:
        print("[save] 本次未提供用户名，跳过写入")
    return {}


def load(state: State, config: RunnableConfig, *, store) -> dict:
    """节点：从长期记忆 store 中读取用户名（跨线程保留）。"""
    user_id = config["configurable"].get("user_id", "anonymous")
    # 从 store 按 namespace + key 读取记忆条目
    mem = store.get(("user_profile",), user_id)
    if mem:
        # 命中记忆：取出之前存的用户名
        name = mem.value.get("name", "（无）")
        print(f"[load] 从长期记忆读到用户名：{name}")
    else:
        # 未命中：使用默认称呼
        name = "（无记忆）"
        print("[load] 无历史记忆")
    # 把读到的名字写回状态，便于观察
    return {"user_name": name}


# ---- 3. 构建图 ----
builder = StateGraph(State)
builder.add_node("save", save_if_provided)
builder.add_node("load", load)
builder.add_edge(START, "save")
builder.add_edge("save", "load")
builder.add_edge("load", END)

# 编译时传入 store=InMemoryStore()，使节点能访问长期记忆
store = InMemoryStore()
graph = builder.compile(store=store)


# ---- 4. 运行（模拟两次不同线程的对话，验证记忆跨线程保留）----
if __name__ == "__main__":
    # 第一次对话：user_id=alice，提供用户名 "Alice"，写入长期记忆
    cfg1 = {"configurable": {"user_id": "alice"}}
    print("=== 第一次对话（alice，写入记忆）===")
    graph.invoke({"messages": [HumanMessage(content="你好")], "user_name": "Alice"}, cfg1)

    # 第二次对话：仍是 alice，但换一个 thread_id（模拟新开对话），且不提供用户名
    # 长期记忆应还能读到 "Alice"
    cfg2 = {"configurable": {"user_id": "alice", "thread_id": "thread-2"}}
    print("\n=== 第二次对话（alice 新线程，应读到记忆）===")
    graph.invoke({"messages": [HumanMessage(content="我们又见面了")], "user_name": ""}, cfg2)
