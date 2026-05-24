import requests
import json
import pandas as pd


cookies = {
    'isClick': 'true',
    '_gscu_1690858230': '63985894duwlfi19',
    '_gscbrs_1690858230': '1',
    'JSESSIONID': '00007FzKJqzJAskLMx-Tec2M_Uz:-1',
}

headers = {
    'Accept': '*/*',
    'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'Origin': 'https://xkz.nfra.gov.cn',
    'Pragma': 'no-cache',
    'Referer': 'https://xkz.nfra.gov.cn/bx/',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36',
    'X-Requested-With': 'XMLHttpRequest',
    'sec-ch-ua': '"Chromium";v="146", "Not-A.Brand";v="24", "Google Chrome";v="146"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    # 'Cookie': 'isClick=true; _gscu_1690858230=63985894duwlfi19; _gscbrs_1690858230=1; JSESSIONID=00007FzKJqzJAskLMx-Tec2M_Uz:-1',
}

params = {
    'useState': '3',
}

data = {
    'start': '0',
    'limit': '10',
}


# import requests

detail_cookies = {
    'isClick': 'true',
    '_gscu_1690858230': '63985894duwlfi19',
    '_gscbrs_1690858230': '1',
    'JSESSIONID': '0000dXW73as4FR8bYNstrgR1LAt:-1',
}

detail_headers = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Pragma': 'no-cache',
    'Referer': 'https://xkz.nfra.gov.cn/bx/',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36',
    'sec-ch-ua': '"Chromium";v="146", "Not-A.Brand";v="24", "Google Chrome";v="146"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    # 'Cookie': 'isClick=true; _gscu_1690858230=63985894duwlfi19; _gscbrs_1690858230=1; JSESSIONID=0000dXW73as4FR8bYNstrgR1LAt:-1',
}

detail_params = {
    'id': '6190',
}

# response = requests.get('https://xkz.nfra.gov.cn/bx/WkCgQq/showLicenceInfo.do', params=detail_params, cookies=detail_cookies, headers=detail_headers)


fine_path = "E:\VScode\VScode_programme\保险处罚数据"
target_path = r"D:\研究生课程\26春\保险法律与监管\论文\强监管与险企行为\Data_Analysis\Raw_Data\dta文件\原始数据"

if __name__ == '__main__':
    response = requests.post(
        'https://xkz.nfra.gov.cn/bx/WkCLMg/getLicence.do',
        params=params,
        cookies=cookies,
        headers=headers,
        data=data,
    )
    file = pd.DataFrame(json.loads(response.text)["datas"])
    print("done")