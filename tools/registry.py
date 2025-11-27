import os
import sys
import importlib
import inspect
from typing import List
from langchain_core.tools import BaseTool

class ToolRegistry:
    """
    工具注册中心。
    负责动态扫描、加载和管理 `tools/` 目录下的所有工具。
    支持热重载（Hot Reload），适配自动化工具构建场景。
    """

    def __init__(self, tools_dir: str = None):
        # 如果未指定目录，默认使用当前文件所在的目录
        if tools_dir is None:
            self.tools_dir = os.path.dirname(os.path.abspath(__file__))
        else:
            self.tools_dir = tools_dir
            
        # 对应的 Python 包名 (假设 tools 文件夹在根目录下)
        self.package_name = "tools"
        self.tools_cache: List[BaseTool] = []

    def load_tools(self, force_reload: bool = False) -> List[BaseTool]:
        """
        核心方法：扫描并加载工具。
        
        Args:
            force_reload: 是否强制重新加载模块。
                          (当 Meta-Agent 生成新工具或修改现有工具时，需设为 True)
        """
        found_tools = []
        
        # 1. 遍历 tools 目录下的所有文件
        for filename in os.listdir(self.tools_dir):
            # 过滤规则：
            # - 必须是 .py 文件
            # - 忽略 __init__.py
            # - 忽略 registry.py (防止无限递归加载自己)
            if not filename.endswith(".py") or filename.startswith("__") or filename == "registry.py":
                continue

            module_name = filename[:-3]  # 去掉 .py 后缀
            full_module_name = f"{self.package_name}.{module_name}"

            try:
                # 2. 动态导入/重载模块
                if full_module_name in sys.modules:
                    if force_reload:
                        # 热重载：如果模块已存在且要求刷新，使用 reload
                        module = importlib.reload(sys.modules[full_module_name])
                    else:
                        module = sys.modules[full_module_name]
                else:
                    # 首次导入
                    module = importlib.import_module(full_module_name)

                # 3. 提取模块中的 @tool 函数
                # inspect.getmembers 会返回模块内定义的所有对象
                for name, obj in inspect.getmembers(module):
                    # 检查对象是否是 LangChain 的 BaseTool 实例
                    # (注意：被 @tool 装饰的函数在运行时其实是 BaseTool 对象)
                    if isinstance(obj, BaseTool):
                        found_tools.append(obj)
                        # 仅在调试时打印，保持清爽
                        # print(f"🔧 [Registry] Loaded tool: {obj.name} (from {filename})")

            except Exception as e:
                print(f"⚠️ [Registry] Failed to load tool module '{filename}': {e}")

        # 更新缓存
        self.tools_cache = found_tools
        return found_tools

    def get_tools(self) -> List[BaseTool]:
        """获取当前所有可用工具"""
        if not self.tools_cache:
            return self.load_tools()
        return self.tools_cache

# 创建单例实例，方便外部直接 import registry 使用
registry = ToolRegistry()