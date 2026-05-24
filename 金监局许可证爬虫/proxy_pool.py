import requests
import random
import threading
import time

class KuaiProxyPool:

    def __init__(self,
                 api_url,
                 min_pool=20):
        self.api_url = api_url
        self.min_pool = min_pool
        self.lock = threading.Lock()
        self.pool = []

        self.refresh()

    def refresh(self):
        try:
            r = requests.get(
                self.api_url,
                timeout=10
            )

            ips = [
                x.strip()
                for x in r.text.split("\n")
                if x.strip()
            ]

            proxies = []

            for ip in ips:
                proxies.append({
                    "http":f"http://{ip}",
                    "https":f"http://{ip}"
                })

            with self.lock:
                self.pool = proxies

            print(f"加载代理 {len(self.pool)} 个")

        except Exception as e:
            print("代理池刷新失败",e)


    def get_proxy(self):

        with self.lock:

            if len(self.pool) < self.min_pool:
                self.refresh()

            return random.choice(self.pool)


    def remove_proxy(self,p):

        with self.lock:
            if p in self.pool:
                self.pool.remove(p)