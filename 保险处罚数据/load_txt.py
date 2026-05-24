import os


def read_txt_files_to_dict(directory_path):
    """
    读取指定目录下的所有.txt文件，并返回一个字典，
    键为文件名（不含扩展名），值为文件内容。

    Args:
        directory_path (str): 要读取的目录路径

    Returns:
        dict: 文件名（不含扩展名） -> 文件内容 的字典
    """
    result_dict = {}

    # 确保目录存在
    if not os.path.isdir(directory_path):
        print(f"错误：目录 '{directory_path}' 不存在")
        return result_dict

    # 遍历目录中的所有文件
    for filename in os.listdir(directory_path):
        # 检查文件是否以 .txt 结尾（不区分大小写）
        if filename.lower().endswith('.txt'):
            file_path = os.path.join(directory_path, filename)

            # 确保这是一个文件而不是子目录
            if os.path.isfile(file_path):
                try:
                    # 读取文件内容
                    with open(file_path, 'r', encoding='utf-8') as file:
                        content = file.read()

                    # 获取文件名（不含扩展名）
                    name_without_ext = os.path.splitext(filename)[0]

                    # 添加到字典中
                    result_dict[name_without_ext] = content

                    print(f"成功读取文件: {filename}")

                except UnicodeDecodeError:
                    # 如果UTF-8解码失败，尝试其他编码
                    try:
                        with open(file_path, 'r', encoding='gbk') as file:
                            content = file.read()
                        name_without_ext = os.path.splitext(filename)[0]
                        result_dict[name_without_ext] = content
                        print(f"使用GBK编码成功读取文件: {filename}")
                    except Exception as e:
                        print(f"读取文件 {filename} 时出错: {e}")

                except Exception as e:
                    print(f"读取文件 {filename} 时出错: {e}")

    return result_dict


def get_done_txtname(directory_path = "json_store/part1",file_extension = "json"):
    filenames = []
    for filename in os.listdir(directory_path):
        filepath = os.path.join(directory_path, filename)
        # 确保是文件而不是子目录
        if os.path.isfile(filepath):
            # 如果指定了扩展名，则只包含符合扩展名的文件
            if file_extension is None or filename.lower().endswith(file_extension.lower()):
                filenames.append( os.path.splitext(filename)[0])


    return set(filenames)


def is_completed(filename, completed_set):
    """检查文件是否已完成"""
    return filename in completed_set

# 示例用法
if __name__ == "__main__":
    # 设置要读取的目录路径
    directory = "./detail_text_cache/text"  # 修改为你实际的目录路径
    read_txt_files_to_dict(directory)