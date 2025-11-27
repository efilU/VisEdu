import os
import subprocess
import matplotlib.pyplot as plt
import networkx as nx
from typing import List
from langchain_core.tools import tool

LOGS_DIR = "logs"

def try_open_in_cursor(filepath: str):
    try:
        if os.name == 'posix':
            subprocess.run(['open', filepath])
        elif os.name == 'nt':
            os.startfile(filepath)
        elif os.name == 'mac':
            subprocess.run(['open', filepath])
    except Exception as e:
        print(f"Failed to open the file: {e}")

@tool
def visualize_graph(edges: List[List[str]]):
    """
    绘制有向图工具。
    描述工具的功能：接收一个包含 (source, target) 元组的列表作为输入，使用 networkx 绘制有向图。
    Args:
        edges: 包含 (source, target) 元组的列表。
    """
    try:
        if not os.path.exists(LOGS_DIR): os.makedirs(LOGS_DIR)
        plt.switch_backend('Agg')
        
        G = nx.DiGraph()
        G.add_edges_from(edges)
        
        plt.figure()
        nx.draw(G, with_labels=True, node_color='lightblue')
        
        filename = "eduvis_graph.png"
        filepath = os.path.join(LOGS_DIR, filename)
        plt.savefig(filepath)
        plt.close()
        
        try_open_in_cursor(filepath)
        return f"图像已保存为: {filepath}"
    except Exception as e:
        return f"Error: {e}"