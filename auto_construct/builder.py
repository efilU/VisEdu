import os
import sys
from langchain_core.messages import SystemMessage, HumanMessage

# === 引入验证器 ===
# 注意：在根目录运行 python auto_construct/builder.py 时，
# Python 会自动识别包结构
try:
    from auto_construct.verifier import ToolVerifier
    from src.llm import get_base_llm
except ImportError:
    # 兼容直接在 auto_construct 目录下运行的情况
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from auto_construct.verifier import ToolVerifier
    from src.llm import get_base_llm

# ==========================================
# 知识库注入 (Context) - 保持不变
# ==========================================

REFERENCE_CODE_STYLE = """
import os
import subprocess
import matplotlib.pyplot as plt
import numpy as np
from typing import List
from langchain_core.tools import tool

LOGS_DIR = "logs"

def try_open_in_cursor(filepath: str):
    \"\"\"尝试在 Cursor 中静默打开文件\"\"\"
    try:
        abs_path = os.path.abspath(filepath)
        commands = [["code", "-r", abs_path], ["cursor", "-r", abs_path]]
        for cmd in commands:
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
                break
            except FileNotFoundError:
                continue
    except Exception:
        pass

@tool
def sample_tool(args: List[str]):
    \"\"\"
    这是一个示例工具的文档字符串。
    描述工具的功能：绘制示例图像。
    Args:
        args: 输入参数列表。
    \"\"\"
    try:
        if not os.path.exists(LOGS_DIR): os.makedirs(LOGS_DIR)
        plt.switch_backend('Agg')
        plt.figure()
        filename = f"eduvis_sample.png"
        filepath = os.path.join(LOGS_DIR, filename)
        plt.savefig(filepath)
        plt.close()
        try_open_in_cursor(filepath)
        return f"图像已保存为: {filepath}"
    except Exception as e:
        return f"Error: {e}"
"""

# 进阶做法：Agent 自己去搜文档（本周先不做这个）。
NETWORKX_CONTEXT = """
库名称: networkx
常用功能：
1. 创建图: G = networkx.Graph()
2. 添加边: G.add_edges_from([(u, v)])
3. 绘图: networkx.draw(G, with_labels=True, node_color='lightblue')
   注意：networkx 绘图依赖 matplotlib.pyplot。
"""

class ToolBuilder:
    def __init__(self):
        self.llm = get_base_llm(temperature=0.1)

    def generate_tool_code(self, tool_name: str, task_description: str, library_docs: str) -> str:
        """生成工具代码 (Meta-Agent 核心逻辑)"""
        print(f"🤖 [Meta-Agent] 正在编写工具: {tool_name} ...")

        system_prompt = (
            "你是一个高级 Python 工具开发者，专门为 Edu-Vis Agent 开发可视化工具。\n"
            "你的任务是编写一个 LangChain `@tool` 函数。\n\n"
            "【编程规范】\n"
            "1. **依赖注入**：必须导入 `networkx`, `matplotlib.pyplot`, `os`, `subprocess` 等必要库。\n"
            "2. **视觉规范**：绘图前必须调用 `plt.switch_backend('Agg')`。图片必须保存到 `logs/` 目录。\n"
            "3. **交互规范**：必须包含 `try_open_in_cursor` 辅助函数并在绘图后调用它。\n"
            "4. **输入规范**：工具参数必须简单（如 List[tuple] 或 List[str]）。\n"
            "5. **错误处理**：必须包含 `try...except` 块。\n\n"
            "6. **文档规范**：函数定义后**必须**包含 Python Docstring (`\"\"\"...\"\"\"`)，描述工具功能和参数。\n"
            "【参考代码模板】\n"
            f"```python\n{REFERENCE_CODE_STYLE}\n```"
        )

        user_prompt = (
            f"请帮我编写一个名为 `{tool_name}` 的工具。\n"
            f"【任务描述】：{task_description}\n"
            f"【可用库文档】：\n{library_docs}\n\n"
            "请直接输出完整的 Python 代码，包含所有 import 和辅助函数。不要输出 Markdown 说明。"
        )

        response = self.llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])
        
        # 提取代码块
        code = response.content
        if "```python" in code:
            code = code.split("```python")[1].split("```")[0]
        elif "```" in code:
            code = code.split("```")[1].split("```")[0]
            
        return code.strip()

    def save_tool(self, code: str, filename: str):
        """保存代码到 tools/ 目录"""
        tools_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools")
        if not os.path.exists(tools_dir):
            os.makedirs(tools_dir)
            
        filepath = os.path.join(tools_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(code)
            
        print(f"💾 [System] 工具已保存至: {filepath}")

# ==========================================
# Orchestration (编排层)
# ==========================================
if __name__ == "__main__":
    # 1. 初始化各模块
    builder = ToolBuilder()
    verifier = ToolVerifier() # <--- 使用新分离的 Verifier

    # 2. 定义任务
    target_tool_name = "visualize_graph"
    target_filename = "graph_viz.py"
    target_description = (
        "接收一个包含 (source, target) 元组的列表作为输入，"
        "使用 networkx 绘制有向图。"
        "要求：节点使用浅蓝色，显示节点标签。"
        "Args: edges (List[List[str]]) - 例如 [['A', 'B'], ['B', 'C']]"
    )

    # 3. 生成 (Build)
    generated_code = builder.generate_tool_code(
        tool_name=target_tool_name,
        task_description=target_description,
        library_docs=NETWORKX_CONTEXT
    )

    # 4. 验证 (Verify) - 这一步现在是独立的
    if verifier.verify_syntax(generated_code):
        # 5. 保存 (Save)
        builder.save_tool(generated_code, target_filename)
        print("\n🎉 自动构建流程完成！")
        print("💡 验证通过，工具已就绪。请运行 main.py 测试。")
    else:
        print("💀 验证失败，代码存在语法错误，放弃保存。")
        # 扩展思路：在这里可以把错误信息传回给 builder，触发 self-correction (Reflexion)