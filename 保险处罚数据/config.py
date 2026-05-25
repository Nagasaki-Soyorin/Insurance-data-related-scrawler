import requests , json
import pandas as pd




if __name__ == "__main__":
    pagesize = 18
    response = requests.get(
        f'https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectDocByItemIdAndChild/data_itemId=4293,pageIndex=2,pageSize={pagesize}.json',
        cookies=cookies,
        headers=headers,
    )
    print(json.loads(response.text)["data"]["rows"])
    df = pd.DataFrame(json.loads(response.text)["data"]["rows"])
    print(1)
    print(response.text)