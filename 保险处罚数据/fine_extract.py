# 本文件是复刻原本由jupyter代劳的工作，提供拆出处罚的金额的功能
# version 20260430
# 我好像明白了 这是由于某些文件

import pandas as pd
import numpy as np
import os , json, requests, re
from cn2an import cn2an
import warnings

warnings.filterwarnings("ignore")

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


if __name__ == "__main__":
    #     df = pd.read_csv("E:\VScode\VScode_programme\保险处罚数据\终版金监局地方机构处罚数据.csv")
    df = pd.read_csv("E:\VScode\VScode_programme\保险处罚数据\地方机构处罚数据_region+type.csv")

    #     df_general =  pd.read_csv("E:\VScode\VScode_programme\保险处罚数据\终版金监局中央机构处罚数据.csv")

    #     df = pd.concat([df,df_general], axis=1)

    df['罚款金额_元'] = df['公司受行政处罚内容'].apply(extract_fine_amount)

    #      结果加总
    cols = [col for col in df.columns if "公司受行政处罚内容" in col]

    df["公司总罚款金额_元"] = df[cols].applymap(extract_fine_amount).sum(axis=1)

    cols = [col for col in df.columns if "个人受行政处罚内容" in col]

    df["个人总罚款金额_元"] = df[cols].applymap(extract_fine_amount).sum(axis=1)
    #     df.to_csv("test.csv")
    df["docSource"] = df["docSource"].replace("北京监管局", "北京")
    df.to_csv("处罚数据_region_type_fine.csv", index=False)


    require_cols = ["罚款金额_元", "公司总罚款金额_元", "个人总罚款金额_元"]
    df_region = df.groupby(["docSource", "year"]).sum(require_cols)[require_cols].reset_index()
    df_region["docSource"] = df_region["docSource"].replace("北京监管局", "北京")


    df_region.to_excel(
        r"D:\研究生课程\26春\保险法律与监管\论文\强监管与险企行为\Data_Analysis\Raw_Data\dta文件\原始数据\处罚数据地区加总.xlsx")
    print(1)
