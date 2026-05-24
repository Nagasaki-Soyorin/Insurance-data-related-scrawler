import requests, json

proxies = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890",
}

r = requests.get("https://httpbin.org/ip", proxies=proxies, timeout=15)
# print(r.text)

import requests

API_URL = "http://127.0.0.1:17650"
SECRET = "534b6624-38fd-46bd-a80e-3b8c50283a90"

headers = {
    "Authorization": f"Bearer {SECRET}"
}

r = requests.get(f"{API_URL}/proxies", headers=headers, timeout=10)
r.raise_for_status()
proxies_data = r.json()["proxies"]

for name, info in proxies_data.items():
    if isinstance(info, dict) and "all" in info:
        print(f"\n代理组: {name}")
        print("可选节点:")
        print(json.dumps(info["all"], ensure_ascii=False, indent=2))
        print("当前节点:", info.get("now"))