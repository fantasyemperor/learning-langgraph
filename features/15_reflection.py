# =============================================================
# features/15_reflection.py
# 讲解特性：反思 / 自我修正循环（Reflection Loop）
#   - 经典模式：生成(generate) -> 批评(critique) -> 若不满意则重写(rewrite)
#   - 借助「条件边 + 循环」实现反复打磨，直到通过审核
#   - 这是 LLM 自我提升、自动评测、Agent 自纠偏的常见范式
# 运行：python features/15_reflection.py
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
from typing import TypedDict, Annotated

# 消息归约器（来自 langgraph.graph）+ 提示模板（来自 langchain_core.messages）
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import add_messages

# 图构建
from langgraph.graph import StateGraph, START, END

# 本项目 DeepSeek 模型
from models.llm import get_deepseek_llm


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：消息历史 + 当前草稿 + 迭代轮次 + 是否通过。"""
    messages: Annotated[list, add_messages]
    draft: str      # 当前草稿文本
    rounds: int     # 迭代轮次
    passed: bool    # 是否通过批评


# ---- 2. 三个节点 ----
def generate(state: State) -> dict:
    """节点：根据原始需求生成/重写草稿。"""
    # 系统提示：要求写一段简洁文本
    sys = SystemMessage(content="你是一名写作助手，请输出简洁、准确的一段文字。")
    # 用户提示：如果是首次，直接写；否则基于批评重写
    user = HumanMessage(content="请写一段关于「时间管理」的 30 字以内的总结。")
    # 调用模型
    reply = get_deepseek_llm().invoke([sys, user])
    print(f"[generate] 生成草稿：{reply.content}")
    # 返回草稿与轮次+1
    return {"draft": reply.content, "rounds": state["rounds"] + 1,
            "messages": [reply]}


def critique(state: State) -> dict:
    """节点：充当批评者，判断草稿是否过关。"""
    # 系统提示：作为严格评审
    sys = SystemMessage(content="你是严格的评审，只回答 PASS 或 NEED_FIX，并给一句理由。")
    # 用户提示：把当前草稿交给评审
    user = HumanMessage(content=f"请评审以下草稿：{state['draft']}")
    reply = get_deepseek_llm().invoke([sys, user])
    print(f"[critique] 评审意见：{reply.content}")
    # 简单规则：内容含 PASS 且字数<=40 视为通过
    passed = ("PASS" in reply.content) and (len(state["draft"]) <= 40)
    return {"passed": passed, "messages": [reply]}


def route(state: State) -> str:
    """路由：通过则结束；不通过且未超轮次则回到 generate 重写。"""
    if state["passed"]:
        return "end"                       # 通过 -> 结束
    if state["rounds"] >= 3:
        return "end"                       # 超过 3 轮强制结束，避免死循环
    return "rewrite"                       # 否则回到 generate 重写


# ---- 3. 构建图 ----
builder = StateGraph(State)
builder.add_node("generate", generate)
builder.add_node("critique", critique)
builder.add_edge(START, "generate")        # 入口 -> 生成
builder.add_edge("generate", "critique")   # 生成 -> 批评
# 批评后用条件边：根据 route 决定结束或重写（形成反思循环）
builder.add_conditional_edges(
    "critique",
    route,
    {"end": END, "rewrite": "generate"},   # rewrite 回到 generate 形成环
)
graph = builder.compile()


# ---- 4. 运行 ----
if __name__ == "__main__":
    result = graph.invoke({"messages": [], "draft": "", "rounds": 0, "passed": False})
    print("\n=== 最终结果 ===")
    print("迭代轮次：", result["rounds"])
    print("通过与否：", result["passed"])
    print("最终草稿：", result["draft"])
