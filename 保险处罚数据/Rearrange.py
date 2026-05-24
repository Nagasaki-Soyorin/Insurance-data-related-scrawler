import pandas as  pd
import os,json,re
import numpy as np
from cn2an import cn2an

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
    match_wan_cn = re.search(r'([零一二三四五六七八九十百千万亿]+)\s*万元', text)
    if match_wan_cn:
        try:
            num_str = match_wan_cn.group(1)
            num_val = float(cn2an(num_str , "smart"))

            return num_val * 10000
        except Exception:
            pass  # 转换失败则继续向下匹配

    # --- 第三步：尝试匹配 "X元" (阿拉伯数字) ---
    match_yuan_digit = re.search(r'(\d+(?:\.\d+)?)\s*元', text)
    if match_yuan_digit:
        return float(match_yuan_digit.group(1))

    # --- 第四步：尝试匹配 "中文数字 + 元" ---
    match_yuan_cn = re.search(r'([零一二三四五六七八九十百千万亿]+)\s*元', text)
    if match_yuan_cn:
        try:
            num_str = match_yuan_cn.group(1)
            num_val = float(cn2an(num_str, "smart"))
            return num_val
        except Exception:
            pass

    # --- 第五步：兼容“人民币”前缀或“整”后缀的情况 ---
    # 例如：“人民币伍万元整” -> 上面正则已能覆盖，但以防万一可再做一次宽松匹配
    # 提取所有可能包含数字的部分再试一次（可选优化）

    return np.nan  # 未找到任何金额


if __name__ == "__main__":
    df = pd.read_csv("终版金监局地方机构处罚数据.csv")
    df['罚款金额_元'] = df['公司受行政处罚内容'].apply(extract_fine_amount)
    df.to_csv("test.csv")
    a = df[(~df["公司受行政处罚内容"].isnull()) & (df["罚款金额_元"].isnull())]
    print(1)