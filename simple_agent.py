import requests
import json
import os

api_key = os.getenv("DEEPSEEK_API_KEY")
def call_llm(prompt,system="", model = "deepseek-v4-flash"):
    """
    调用OpenRouter API获取模型回复（非流式）

    :param prompt: 用户输入的提示词
    :param system: 系统提示词（默认空字符串）
    :param model: 模型名称
    :return:
            模型的文本回复
    """
    #构建请求消息列表
    messages = []
    #如果提供了sysytem信息，添加到消息列表的开头
    if system:
        messages.append({"role": "system", "content": system})

    #添加用户信息
    messages.append({"role": "user", "content": prompt})
    #构建请求体
    payload = {
        "model": model,
        "messages": messages,
        "stream": True
    }
    #设置请求头

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"}
    #发送post请求
    response = requests.post(
        "https://api.deepseek.com/chat/completions",
        headers = headers,
        json = payload,
        stream = True
    )

    # if response.status_code == 200:
    #     result = response.json()
    #     #提取回复内容
    #     return result["choices"][0]["message"]["content"]
    # else:
    #     return f"错误：{response.status_code} = {response.text}"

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
                    delta = chunk.get("choices", [{}])[0].get("delta",{})
                    content = delta.get("content", "")
                    if content:
                        print(content, end="",flush=True)
                        full_response += content
                except json.JSONDecodeError:
                    pass
    print()
    return full_response

def main():
    """主函数：交互式对话循环"""
    system_prompt = "你是一个幽默风趣的AI助手，名字叫Hermes。你的回答要简洁，有帮助。"

    print("=" * 50)
    print("🤖 Hermes Agent 已启动（第01讲版本）")
    print("输入 'quit' 或 'exit' 退出对话")
    print("=" * 50)

    while True:
        user_input = input("\n你：").strip()

        if user_input.lower() in ["quit", "exit"]:
            print("👋 再见！")
            break
        if not user_input:
            continue

        print("🤖 Hermes:", end = "", flush=True)
        call_llm(user_input,system = system_prompt)

if __name__ == "__main__":
    if not api_key:
        print("错误：请设置api_key")
    else:
        main()