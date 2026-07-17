# =============================================================
# features/05_persistence.py
# 讲解特性：持久化（Persistence / Checkpointer）
#   - 使用 SqliteSaver 作为检查点存储器，把每次运行状态存到 SQLite 文件
#   - 结合 interrupt_before，可在「暂停点」把状态落盘；恢复后从检查点继续
#   - 这实现了「断点续跑」：哪怕进程重启，也能沿着上次进度继续
# 运行：python features/05_persistence.py
# =============================================================

# 类型提示
from typing import TypedDict

# LangGraph 图构建
from langgraph.graph import StateGraph, START, END

# 检查点存储器：SqliteSaver 把状态持久化到本地 SQLite 文件
from langgraph.checkpoint.sqlite import SqliteSaver


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：累计步数。"""
    step: int   # 已执行的步数


# ---- 2. 定义节点 ----
def work(state: State) -> dict:
    """节点：每执行一次 step +1 并打印。"""
    nxt = state["step"] + 1
    print(f"[work] 执行第 {nxt} 步")
    return {"step": nxt}


def route(state: State) -> str:
    """路由：step 达到 3 就结束，否则继续循环回 work。"""
    return "end" if state["step"] >= 3 else "loop"


# ---- 3. 构建图并接入检查点 ----
builder = StateGraph(State)
builder.add_node("work", work)
builder.add_edge(START, "work")
# work 完成后按 route 决定：loop 回到自己继续，end 退出
builder.add_conditional_edges("work", route, {"loop": "work", "end": END})

# 用 with 打开一个 SQLite 连接（文件 langgraph_checkpoints.db）
# SqliteSaver 会在这个连接上自动建表并存检查点
with SqliteSaver.from_conn_string("langgraph_checkpoints.db") as saver:
    # 编译时：
    # - checkpointer=saver 使图具备持久化能力
    # - interrupt_before=["work"] 让每次进入 work 前先暂停（方便演示逐步续跑）
    graph = builder.compile(checkpointer=saver, interrupt_before=["work"])

    # ---- 4. 运行（带 thread_id）----
    # config 中的 thread_id 用来隔离不同对话/任务的检查点
    config = {"configurable": {"thread_id": "demo-thread-1"}}

    # 第一次运行：在第一次 work 前被中断（step 仍为 0）
    print("=== 第一次运行（中断在 step=0）===")
    graph.invoke({"step": 0}, config)

    # 第二次运行：从检查点恢复，work 执行 -> step=1，随后再次中断
    print("\n=== 恢复执行 1（续跑到 step=1）===")
    graph.invoke(None, config)

    # 第三次运行：继续 -> step=2
    print("\n=== 恢复执行 2（续跑到 step=2）===")
    graph.invoke(None, config)

    # 第四次运行：继续 -> step=3，route 判定结束
    print("\n=== 恢复执行 3（续跑到 step=3 并结束）===")
    graph.invoke(None, config)
