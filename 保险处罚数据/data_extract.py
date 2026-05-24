import pandas as pd
import numpy as np
import os , json, requests, re
from cn2an import cn2an
import warnings

warnings.filterwarnings("ignore")
os.environ["PYTHONUTF8"] = "1"


def extract_fine_amount(text):
    """
    从文本中提取罚款金额（单位统一为：元）
    支持：阿拉伯数字、中文数字、万元/元单位
    """
    if not isinstance(text, str):
        return np.nan

    text = text.strip()

    # --- 第一步：尝试匹配 "X万元" (阿拉伯数字) ---
    match_wan_digit = re.search(r'(\d+(?:\.\d+)?)\s*万元', text)
    if match_wan_digit:
        return float(match_wan_digit.group(1)) * 10000

    # --- 第二步：尝试匹配 "中文数字 + 万元" ---
    # 匹配常见的中文数字范围（零到亿）
    match_wan_cn = re.search(r'([零一二三四五六七八九十百千万亿两壹贰叁肆伍陆柒捌玖拾佰仟萬]+)\s*万元', text)
    if match_wan_cn:
        try:
            num_str = match_wan_cn.group(1)
            num_val = float(cn2an(num_str, "smart"))

            return num_val * 10000
        except Exception:
            pass  # 转换失败则继续向下匹配

    # --- 第三步：尝试匹配 "X元" (阿拉伯数字) ---
    match_yuan_digit = re.search(r'(\d+(?:\.\d+)?)\s*元', text)
    if match_yuan_digit:
        return float(match_yuan_digit.group(1))

    # --- 第四步：尝试匹配 "中文数字 + 元" ---
    match_yuan_cn = re.search(r'([零一二三四五六七八九十百千万亿两壹贰叁肆伍陆柒捌玖拾佰仟萬]+)\s*元', text)
    if match_yuan_cn:
        try:
            num_str = match_yuan_cn.group(1)
            num_val = float(cn2an(num_str, "smart"))
            return num_val
        except Exception:
            pass

    # --- 第六步：尝试匹配 "中文数字 + 千元" ---
    match_yuan_digit = re.search(r'(\d+(?:\.\d+)?)\s*千', text)
    if match_yuan_digit:
        return float(match_yuan_digit.group(1))

    #     # --- 第五步：尝试匹配 "X万" (阿拉伯数字) ---
    match_yuan_digit = re.search(r'(\d+(?:\.\d+)?)\s*万', text)
    if match_yuan_digit:
        return float(match_yuan_digit.group(1))

    # --- 第五步：兼容“人民币”前缀或“整”后缀的情况 ---
    # 例如：“人民币伍万元整” -> 上面正则已能覆盖，但以防万一可再做一次宽松匹配
    # 提取所有可能包含数字的部分再试一次（可选优化）

    return np.nan  # 未找到任何金额


def data_classify(df ):

    """首先只保留保险  """
    df = df[df["当事公司名称1"].str.contains("保险")]

    # ===== 应用到 df =====
    df_penalty = df.apply(count_penalties, axis=1)

    # 拼回原 df
    df = pd.concat([df, df_penalty], axis=1)

    return df


# ===== 处罚类型 & 关键词（做了鲁棒扩展）=====
PENALTY_PATTERNS = {
    "警告次数": [r"警告"],

    "罚款次数": [r"罚款", r"处以.*?罚"],

    "没收违法所得次数": [r"没收违法所得", r"没收.*?所得"],

    "限制业务范围次数": [r"限制业务范围", r"业务范围限制"],

    "责令停止接受新业务次数": [
        r"责令停止接受新业务",
        r"停止接受新业务"
    ],

    "责令停业整顿次数": [
        r"责令停业整顿",
        r"停业整顿"
    ],

    "吊销业务许可证次数": [
        r"吊销.*?许可证",
        r"吊销业务许可证"
    ],

    "撤销代表机构次数": [
        r"撤销.*?代表机构",
        r"撤销外国保险机构驻华代表机构"
    ],

    "撤销任职资格次数": [
        r"撤销任职资格",
        r"取消任职资格"
    ],

    "责令撤换首席代表次数": [
        r"责令撤换.*?首席代表",
        r"撤换.*?首席代表"
    ],

    "禁止进入保险业次数": [
        r"禁止进入保险业",
        r"禁入保险业"
    ]
}


# ===== 核心函数 =====
def count_penalties(row):
    text1 = row.get('个人受行政处罚内容1', '')
    text2 = row.get('公司受行政处罚内容1', '')

    # 处理 NaN
    text1 = text1 if isinstance(text1, str) else ''
    text2 = text2 if isinstance(text2, str) else ''

    text = text1 + " " + text2

    result = {}

    for col, patterns in PENALTY_PATTERNS.items():
        count = 0
        for p in patterns:
            matches = re.findall(p, text)
            count += len(matches)
        result[col] = count

    return pd.Series(result)



if __name__ == "__main__":
    df_local_gov = pd.read_csv(r"E:\VScode\VScode_programme\保险处罚数据\终版金监局地方机构处罚数据.csv",)
    df_central_gov = pd.read_csv(r"E:\VScode\VScode_programme\保险处罚数据\终版金监局中央机构处罚数据.csv", )
    #     df_general =  pd.read_csv("E:\VScode\VScode_programme\保险处罚数据\终版金监局中央机构处罚数据.csv")
    df_local_gov = data_classify(df_local_gov)

    #     df = pd.concat([df,df_general], axis=1)
    print("you'd better")
    # df['罚款金额_元'] = df['公司受行政处罚内容'].apply(extract_fine_amount)

    #     df.to_csv("test.csv")

    print(1)