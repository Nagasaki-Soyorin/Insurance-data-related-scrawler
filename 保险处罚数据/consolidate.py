import os
import json
import pandas as pd
from pathlib import Path
from index_manager import load_pkl_dir,concat_index

def process_json_files(base_directory, folder_names, output_file='merged_events.csv'):
    """
    遍历指定文件夹下的所有JSON文件，提取事件数据并合并为DataFrame。

    参数:
    - base_directory: 包含四个子文件夹的根目录路径
    - folder_names: 四个子文件夹的名称列表 (例如: ['folder1', 'folder2', 'folder3', 'folder4'])
    - output_file: 输出文件的名称 (支持 .csv 或 .xlsx)
    """

    all_data = []

    # 遍历每一个指定的文件夹
    for folder_name in folder_names:
        folder_path = Path(base_directory) / folder_name

        if not folder_path.exists():
            print(f"⚠️ 警告: 文件夹 '{folder_name}' 不存在，已跳过。")
            continue

        print(f"📂 正在处理文件夹: {folder_name} ...")

        # 遍历文件夹内的所有文件
        for file_path in folder_path.glob("*.json"):
            try:
                # 获取文件名（去除后缀），这将作为新的一列
                file_id = file_path.stem

                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # data 是一个 dict，key是"事件一", "事件二"... value是具体的指标dict
                for event_key, event_value in data.items():
                    if isinstance(event_value, dict):
                        # 创建当前事件的记录
                        record = event_value.copy()
                        # 添加文件名列
                        record['source_file'] = file_id
                        all_data.append(record)
                    else:
                        # 如果value不是dict，可以根据需要选择跳过或特殊处理
                        pass

            except Exception as e:
                print(f"❌ 读取文件 {file_path.name} 时出错: {e}")

    if not all_data:
        print("💡 未找到任何有效数据。")
        return

    # 转换为 DataFrame
    df = pd.DataFrame(all_data)

    # 可选：重新排列列顺序，将 source_file 放在第一列
    cols = ['source_file'] + [col for col in df.columns if col != 'source_file']
    df = df[cols]

    # 保存结果
    if output_file.endswith('.xlsx'):
        df.to_excel(output_file, index=False)
    else:
        df.to_csv(output_file, index=False, encoding='utf-8-sig')  # utf-8-sig 防止中文乱码

    print(f"✅ 处理完成！共提取 {len(df)} 条事件记录。")
    print(f"📄 结果已保存至: {output_file}")
    print(f"📊 数据预览:\n{df.head()}")


# ================= 配置区域 (请在此处修改) =================

# 1. 您的JSON文件所在的根目录路径 (例如: r'C:\Users\Name\Data' 或 '/home/user/data')
ROOT_DIR = r'./json_store_zongju'  # <--- 请修改这里

# 2. 四个子文件夹的名称
FOLDERS = [
    'part1',
    'part2',
    'part3',
    'part4',
    'part5',
]  # <--- 请修改这里，填入真实的文件夹名称

# 3. 输出文件名 (可以是 .csv 或 .xlsx)
OUTPUT_NAME = 'all_events_merged.csv'  # <--- 可修改

# ================= 执行区域 =================

if __name__ == "__main__":
    # 检查路径是否存在，给出提示
    if not os.path.exists(ROOT_DIR):
        print(f"错误: 根目录 '{ROOT_DIR}' 不存在，请检查路径配置。")
    else:
        process_json_files(ROOT_DIR, FOLDERS, OUTPUT_NAME)
    data_dict = load_pkl_dir("./punish_cache/总局爬取结果")
    # a = pd.DataFrame(data_dict)
    output = concat_index(data_dict)

    output["docId"] = output["docId"].round().astype(int).astype(str)




    detail = pd.read_csv("all_events_merged.csv")
    detail['source_file'] = detail['source_file'].astype(str)
    detail = detail[detail['docSubtitle'].str.contains("季度")]
              # .dropna(how="all"))
    print(1)
    df_merged = pd.merge(
        left=output,
        right=detail,
        left_on='docId',  # 指定依据的列名
        right_on='source_file',
        how='inner'  # 推荐：以左表为基准，补充右表信息
    )
    df_merged.to_csv("终版金监局中央机构处罚数据.csv", index = False)
    print(1)
