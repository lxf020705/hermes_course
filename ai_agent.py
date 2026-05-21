from pyexpat.errors import messages

import requests
import json
import os
from typing import List,Dict,Any,Optional


api_key = os.getenv("DEEPSEEK_API_KEY")
class AIAgent:
    """
    AI Agent核心类
    负责管理对话历史、构建提示词、调用模型、处理命令
    """

    def __init__(
            self,
            system_prompt:Optional[str] = None,
            model: str = "deepseek-v4-flash",
            max_history_tokens: int = 4000  #上下文窗口限制（简化版）

                 ):
        """
        初始化AIAgent

        :param system_prompt: 系统提示词（定义Agent的角色和行为）
        :param model:
        :param max_history_tokens: 最大历史消息token数限制

        """
        #设置系统提示词（默认使用Hermes风格）
        self.system_prompt = system_prompt or self._default_system_prompt()
        self.model = model
        self.max_history_tokens = max_history_tokens

        #消息历史列表：存储对话记录
        #初始化时，第一组消息时system message
        self.conversation_history : List[Dict[str,str]] = [
            {"role": "system", "content": self.system_prompt}
        ]
    def _default_system_prompt(self) -> str:
        """默认的Hermes风格系统提示词"""
        return """你是一个智能AI助手，名叫Hermes。你的回答要简洁、有帮助。
        
**你的角色**
- 你是一个专业的个人助理、帮助用户解决问题
- 你擅长编程、信息检索、文件操作等任务
        
**行为准则**
- 回答要简洁，不要啰嗦
- 如果用户的问题不明确，请主动询问澄清
- 如果你不知道答案，诚实地告诉用户，不要编造
        
**回复格式**
- 普通对话直接回复
- 代码块用'''标记
- 重要信息可以加粗
"""
    def _estimate_tokens(self,messages: List[Dict[str,str]]) -> int:

        total_chars = 0
        for msg in messages:
            total_chars += len(msg.get("content", ""))
        return total_chars // 4

    def _truncate_history(self):

        if self._estimate_tokens(self.conversation_history) <= self.max_history_tokens:
            return
        #至少保留system消息+最近10条消息
        # conversation_history[0]是system消息
        keep_count = min(10,len(self.conversation_history)-1)

        if keep_count >0:
            self.conversation_history = [
                self.conversation_history[0]
            ] + self.conversation_history[-keep_count:]

    def add_user_message(self,message:str):
        self.conversation_history.append({"role": "user", "content": message})
    def add_assistant_message(self,message:str):
        self.conversation_history.append({"role": "assistant", "content": message})

    def clear_history(self):
        """清空对话历史（保留system prompt"""
        self.conversation_history = [
            {"role": "system", "content": self.system_prompt}
        ]
        print("🗑️对话历史已清空")

    def get_history_length(self) -> int:
        """获取历史消息数量"""
        return len(self.conversation_history)

    def call_llm_stream(self,message: List[Dict[str,str]]) -> str:
            """
            流式调用大模型api
            参数：
                message： 完整的消息列表（包含system和所有历史）

            返回：
                模型生成的完整回复
            :param message:
            :return:
            """

            payload = {
                "model": self.model,
                "messages": message,
                "stream": True
            }
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            response = requests.post(
                "https://api.deepseek.com/chat/completions",
                headers=headers,
                json = payload,
                stream = True
            )

            if response.status_code != 200:
                error_msg = f"API错误：{response.status_code} - {response.text}"
                print(f"\n {error_msg}")
                return error_msg

            full_response = ""
            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[Done]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                print(content, end="", flush=True)
                                full_response += content
                        except json.JSONDecodeError:
                            pass
            print()
            return full_response

    def chat(self,user_input:str) -> str:
        """
        单轮对话入口
        :param user_input: 用户输入的文本
        :return: Agent的回复
        """
        #1.添加用户消息到历史
        self.add_user_message(user_input)

        #2.截断历史（如果超过限制）
        self._truncate_history()

        #3.调用模型（使用完整的历史消息）
        #注意：conversation_history 已经包含system消息
        print("🤖 Hermes：", end="", flush=True)
        response = self.call_llm_stream(self.conversation_history)

        #4.添加助手回复到历史
        self.add_assistant_message(response)

        return response

    def run(self):
        """
        主对话循环
        处理用户输入、斜杠命令、退出逻辑

        :return:
        """
        print("=" * 50)
        print("🤖Hermes Agent 已启动（02讲版本）")
        print(f"模型：{self.model}")
        print(f"历史消息数量：{self.get_history_length()}")
        print("⌨️ 可用命令：")
        print("   /clear    -清空对话历史")
        print("   /history  -查看对话历史")
        print("   /quit     -退出程序")
        print("=" * 50)

        while True:
            try:
                #获取用户输入
                user_input = input("\n🙎 你：").strip()

                if not user_input:
                    continue

                if user_input.startswith("/"):
                    self._handle_command(user_input)
                    continue

                #正常对话
                self.chat(user_input)

            except KeyboardInterrupt:
                print("\n\n👋 使用 /quit 退出，或再次按 Ctrl+C 强制退出")
            except Exception as e:
                print(f"\n❌ 发生错误：{e}")

    def _handle_command(self,command: str):
        """处理斜杠命令"""
        cmd = command.lower().strip()

        if cmd in ["/quit","/exit"]:
            print("👋 再见！")
            exit(0)
        elif cmd == "/clear":
            self.clear_history()
            print(f"当前历史消息数量：{self.get_history_length()}")
        elif cmd == "/history":
            self._show_history()
        else:
            print(f"❌ 未知命令：{command}")
            print("    可用命令： /clear, /history, /quit")

    def _show_history(self):
        """显示对话历史"""
        print("\n" + "=" * 40)
        print(("📄 对话历史"))
        print("=" *40)

        for i,msg in enumerate(self.conversation_history):
            role = msg["role"]
            content = msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]

            if role == "system":
                print(f"[{i}] 🔧 SYSTEM：{content}")
            elif role == "user":
                print(f"[{i}] 👮 USER: {content}")
            elif role == "assistant":
                print(f"[{i}] 🤖 ASSISTANT: {content}")

        print("=" * 40)
        print(f"总计{len(self.conversation_history)}条消息")
        print(f"Token估算：{self._estimate_tokens(self.conversation_history)}")

    #主函数
def main():
    if not api_key:
        print("❌ 错误：请设置环境变量 DEEPSEEK_API_KEY")
        return

    #创建Agent实例
    agent = AIAgent()

    #运行对话循环
    agent.run()

if __name__ == "__main__":
    main()