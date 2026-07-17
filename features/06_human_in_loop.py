# =============================================================
# features/06_human_in_loop.py
# 讲解特性：人在回路（Human-in-the-loop）
#   - 用 langgraph.types.interrupt() 在节点内部「暂停」，把控制权交回给人
#   - 人审阅/修改后，用 Command(resume=...) 恢复执行，并把人工输入传回
#   - 也可用编译参数 interrupt_before=["节点名"] 在指定节点前暂停（见文末注释）
# 运行：python features/06_human_in_loop.py
# =============================================================

# 类型提示
from typing import TypedDict

# 图构建
from langgraph.graph import StateGraph, START, END

# interrupt：节点内主动暂停；Command：恢复时向图下发数据/指令
from langgraph.types import interrupt, Command

# 内存检查点（演示用，足够支撑中断/恢复）
from langgraph.checkpoint.memory import MemorySaver


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：待发送的文本，以及人工确认后的最终文本。"""
    draft: str      # 系统生成的草稿
    approved: str   # 人工确认后的文本（初始为空）


# ---- 2. 定义节点 ----
def generate(state: State) -> dict:
    """节点：生成一段待审批的草稿。"""
    draft = "这是系统自动生成的待发送内容，请人工确认。"
    print(f"[generate] 生成草稿：{draft}")
    return {"draft": draft}


def review(state: State) -> dict:
    """节点：人工复核节点。调用 interrupt 暂停并等待人工返回。"""
    # interrupt 会在此「挂起」整个图，并把 draft 透传给外部人工；
    # 当外部用 Command(resume=人工输入) 恢复时，返回值就是人工输入的内容
    human_input = interrupt({"draft": state["draft"]})
    print(f"[review] 收到人工确认：{human_input}")
    # 把人工输入写回状态
    return {"approved": human_input}


# ---- 3. 构建图 ----
builder = StateGraph(State)
builder.add_node("generate", generate)
builder.add_node("review", review)
builder.add_edge(START, "generate")
builder.add_edge("generate", "review")
builder.add_edge("review", END)
# 编译时接入 MemorySaver，使中断点的状态可以被保留并在恢复时读取
graph = builder.compile(checkpointer=MemorySaver())


# ---- 4. 运行演示 ----
if __name__ == "__main__":
    # 线程配置（中断/恢复必须依赖 thread_id 区分不同会话）
    config = {"configurable": {"thread_id": "approval-1"}}

    # 第一步：正常跑到 review 节点的 interrupt 处被暂停
    print("=== 第一步：运行到人工暂停点 ===")
    result = graph.invoke({"draft": "", "approved": ""}, config)
    print("暂停时的状态：", result)

    # 模拟人工审阅：决定最终发送内容
    human_decision = "人工已确认：内容无误，可以发送。"

    # 第二步：用 Command(resume=...) 恢复，把人工决定传回 review 节点
    print("\n=== 第二步：人工确认后恢复执行 ===")
    result2 = graph.invoke(Command(resume=human_decision), config)
    print("最终状态：", result2)

    # 补充：若想在「某个节点之前」整体暂停（而非节点内 interrupt），
    # 可改为：graph = builder.compile(checkpointer=MemorySaver(),
    #                                 interrupt_before=["review"])
    # 此时恢复时 Command(resume=...) 的值会作为 review 节点的输入传入。
