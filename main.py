# =============================================================
# main.py
# 作用：统一入口，按顺序演示「基础概念」与「高级特性」各示例。
#       每个示例都是独立可运行的文件；这里用 importlib 动态加载执行，
#       方便一次性跑通所有 demo（也可单独 python 某个文件运行）。
# 运行：python main.py
# =============================================================

# importlib 用于在运行时按模块名动态导入
import importlib

# 定义要依次运行的示例模块（顺序即学习顺序）
DEMOS = [
    # 基础概念
    "basics.01_state_graph",
    "basics.02_state_schema",
    "basics.03_conditional_edges",
    "basics.04_cycles",
    # 高级特性
    "features.05_persistence",
    "features.06_human_in_loop",
    "features.07_time_travel",
    "features.08_subgraph",
    "features.09_tools_react",
    "features.10_multi_agent",
    "features.11_streaming",
    "features.12_send_fanout",
    "features.13_command_routing",
    "features.14_long_term_memory",
    "features.15_reflection",
]


def run_all():
    """逐个导入并运行每个 demo 模块（执行它们的 __main__ 块）。"""
    for name in DEMOS:
        # 打印分隔标题
        print("\n" + "=" * 60)
        print(f"  ▶ 运行示例：{name}")
        print("=" * 60)
        try:
            # 动态导入模块（会执行模块顶层代码；__main__ 块不会自动跑，
            # 故这里用 runpy 风格手动触发其 if __name__=='__main__' 逻辑）
            mod = importlib.import_module(name)
            # 如果模块自带 demo() 函数就调用它，否则执行 main 块
            if hasattr(mod, "demo"):
                mod.demo()
            else:
                # 用 importlib 重新以 __main__ 名义执行，触发示例 main 块
                import runpy
                runpy.run_module(name, run_name="__main__")
        except Exception as e:
            # 捕获异常，打印但不中断整体流程
            print(f"  ⚠ 示例 {name} 运行出错：{e}")


# 当本文件被直接运行时，执行全部 demo
if __name__ == "__main__":
    run_all()
