import requests , json
import pandas as pd
cookies = {
    '_gscu_1690858230': '63985894duwlfi19',
    '_gscbrs_1690858230': '1',
    '_gscs_1690858230': 't7253158115roks19|pv:11',
}

headers = {
    'Accept': '*/*',
    'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Pragma': 'no-cache',
    'Referer': 'https://www.nfra.gov.cn/cn/view/pages/ItemList.html?itemPId=923&itemId=4293&itemUrl=ItemListRightList.html&itemName=%E6%B4%BE%E5%87%BA%E6%9C%BA%E6%9E%84&itemsubPId=931&itemsubPName=%E8%A1%8C%E6%94%BF%E5%A4%84%E7%BD%9A',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36',
    'X-Requested-With': 'XMLHttpRequest',
    'sec-ch-ua': '"Not:A-Brand";v="99", "Google Chrome";v="145", "Chromium";v="145"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    # 'Cookie': '_gscu_1690858230=63985894duwlfi19; _gscbrs_1690858230=1; _gscs_1690858230=t7253158115roks19|pv:11',
}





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