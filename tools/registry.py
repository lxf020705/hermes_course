"""
工具注册中心
负责存储所有可用的工具定义（Schema）和执行函数（Handler）
"""
from json import tool
from typing import Dict, Any,Callable,Optional

class ToolRegistry:
    """
    工具注册中心（单例模式）

    存储结构：
        _tools: {
            "read_file" : {
            "schema": {...},        #LLM看到的JSON Schema
            "handlers": func        #实际执行的Python函数
        }
    }
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}
        return cls._instance

    def register(self, name: str, schema: Dict[str,Any], handler: Callable):
        """
        注册工具

        参数：
            name:工具名称
            schema： JSON Schema定义
            handler: 执行函数
        """
        self._tools[name] = {
            "schema": schema,
            "handler": handler
        }
        print(f"✅ 工具已注册 ：{name}")

    def get_schema(self) -> list:
        """获取所有工具的Schema列表"""
        return [tool["schema"] for tool in self._tools.values()]

    def get_handler(self,name: str) -> Optional[Callable]:
        """根据工具名称获取执行函数"""
        tool = self._tools.get(name)
        return tool["handler"] if tool else None

    def has_tool(self,name: str) -> bool:
        """检查工具是否存在"""
        return name in self._tools

    def list_tools(self) -> list:
        """列出所有已注册的工具名称"""
        return list(self._tools.keys())

#创建全局单例
tool_registry = ToolRegistry()
