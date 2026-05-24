import json
import os
import time
import random
import functools
import requests
import pandas as pd

from config import headers, cookies, data, params
data = {
    'start': '0',
    'limit': '10',
}
payload = data.copy()
response = requests.post(
        "https://xkz.nfra.gov.cn/bx/WkCMgQ/getLicence.do",
        params=params,
        cookies=cookies,
        headers=headers,
        data=payload,
        # proxies=PROXIES,
        timeout=20,
    )

result = json.loads(response.text)

result = result["data"]

print(result)