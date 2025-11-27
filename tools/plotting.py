import os
import subprocess
import matplotlib.pyplot as plt
import numpy as np
from typing import List
from langchain_core.tools import tool

# ==========================================
# 配置常量
# ==========================================
LOGS_DIR = "logs"  # 定义图片保存目录

# ==========================================
# 辅助函数
# ==========================================

def try_open_in_cursor(filepath: str):
    """
    尝试调用 Cursor/VS Code 的命令行工具在编辑器中打开文件。
    """
    try:
        # 获取绝对路径，确保无论在哪运行命令都能找到文件
        abs_path = os.path.abspath(filepath)
        
        commands = [
            ["code", "-r", abs_path],
            ["cursor", "-r", abs_path]
        ]
        
        for cmd in commands:
            try:
                result = subprocess.run(
                    cmd, 
                    stdout=subprocess.DEVNULL, 
                    stderr=subprocess.DEVNULL,
                    check=False 
                )
                if result.returncode == 0:
                    break
            except FileNotFoundError:
                continue
    except Exception:
        pass

# ==========================================
# 核心工具定义
# ==========================================

@tool
def visualize_math_function(expressions: List[str], x_min: float = -10, x_max: float = 10):
    """
    绘制一个或多个数学函数图像到同一张图上的工具。
    
    Args:
        expressions: 一个包含 Python 格式数学表达式字符串的列表 (List[str])。
        x_min: x轴范围最小值，默认为 -10。
        x_max: x轴范围最大值，默认为 10。
        
    Returns:
        str: 包含生成图片路径的文本。
    """
    # 这种普通注释模型就不会读取，上面的一起传给模型
    try:
        # 1. 确保日志目录存在
        if not os.path.exists(LOGS_DIR):
            os.makedirs(LOGS_DIR)

        plt.switch_backend('Agg')
        x = np.linspace(x_min, x_max, 400)
        safe_scope = {"x": x, "np": np}

        plt.figure(figsize=(10, 6))

        colors = ['b', 'r', 'g', 'c', 'm', 'y', 'k']
        filename_hash_part = ""

        for i, expr in enumerate(expressions):
            y = eval(expr, {"__builtins__": {}}, safe_scope)
            color = colors[i % len(colors)]
            plt.plot(x, y, label=f'y = {expr}', linewidth=2, color=color)
            filename_hash_part += expr

        title_str = ", ".join(expressions)
        if len(title_str) > 50: 
            title_str = title_str[:47] + "..."
            
        plt.title(f"Edu-Vis Visualization: {title_str}")
        plt.axhline(0, color='black', linewidth=0.8)
        plt.axvline(0, color='black', linewidth=0.8)
        plt.grid(color='gray', linestyle='--', linewidth=0.3)
        plt.legend() 

        # 2. 修改保存路径：拼接 logs 目录
        filename = f"eduvis_{abs(hash(filename_hash_part)) % 100000}.png"
        filepath = os.path.join(LOGS_DIR, filename)  # 例如: logs/eduvis_12345.png
        
        plt.savefig(filepath, dpi=100)
        plt.close()

        # 3. 打开图片 (传入包含目录的路径)
        try_open_in_cursor(filepath)

        # 4. 返回包含目录的路径
        return f"图像生成成功（包含 {len(expressions)} 个函数），已保存为: {filepath}"

    except Exception as e:
        plt.close()
        return f"绘图工具执行出错: {str(e)}。"