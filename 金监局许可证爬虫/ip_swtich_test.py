import requests
import time
import random

API_URL = "http://127.0.0.1:17650"
SECRET = "534b6624-38fd-46bd-a80e-3b8c50283a90"
GROUP_NAME = "GLOBAL"   # 改成你的真实代理组名
headers = {
    "Authorization": f"Bearer {SECRET}"
}

nodes = [
  "🇭🇰 Hong Kong 1",
  "🇭🇰 Hong Kong 2",
  "🇭🇰 Hong Kong 3",
  "🇭🇰 Hong Kong 4",
  "🇭🇰 Hong Kong 5",
  "🇯🇵 Tokyo 1",
  "🇯🇵 Tokyo 2",
  "🇯🇵 Tokyo 3",
  "🇯🇵 Tokyo 4",
  "🇸🇬 Singapore 1",
  "🇸🇬 Singapore 2",
  "🇹🇼 Taiwan 1",
  "🇹🇼 Taiwan 2",
  "🇺🇸 Fremont 1",
  "🇺🇸 Fremont 2",
  "🇺🇸 Fremont 3",
  "🇺🇸 Fremont 4",
  "🇺🇸 Los Angeles 1",
  "🇺🇸 Los Angeles 2",
  "🇺🇸 Los Angeles 3",
  "🇺🇸 Los Angeles 4",
  "🇺🇸 Los Angeles 5",
  "🇺🇸 Las Vegas",
  "🇺🇸 San Francisco 1",
  "🇺🇸 San Francisco 2",
  "🇺🇸 New York 1",
  "🇬🇧 London 1",
  "🇬🇧 London 2",
  "🇩🇪 Germany 1",
  "🇮🇪 Italy 1",
  "🇦🇺 Sydney 1",
  "🇦🇺 Sydney 2",
  "🇨🇦 Canada 1",
  "🇨🇦 Canada 2",
  "🇫🇷 Paris 1",
  "🇯🇵 Osaka 1",
  "🇯🇵 Osaka 2"
]
proxies = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890",
}

def switch_node(node):
    url = f"{API_URL}/proxies/{GROUP_NAME}"
    r = requests.put(
        url,
        headers=headers,
        json={"name": node},
        timeout=10
    )
    r.raise_for_status()


def get_ip():
    r = requests.get(
        "https://httpbin.org/ip",
        proxies=proxies,
        timeout=10
    )
    return r.json()["origin"]


# 🔥 核心测试
for i in range(5):
    node = random.choice(nodes)

    print(f"\n===== 第{i+1}次测试 =====")
    print(f"切换节点 → {node}")

    switch_node(node)

    time.sleep(1)  # ⚠️ 非常重要

    ip = get_ip()
    print(f"当前出口IP: {ip}")