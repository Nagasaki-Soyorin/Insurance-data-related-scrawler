import json
import asyncio
import time
from functools import wraps
from openai import AsyncOpenAI  # 关键：使用异步客户端
from load_txt import read_txt_files_to_dict,is_completed,get_done_txtname
# ===== API配置 =====
# 注意：实际使用时请将 Key 放入环境变量，不要硬编码在代码中
API_KEY = "sk-666889e03cfe4f02929a56fb6618df8d"
BASE_URL = "https://api.deepseek.com"

# 初始化异步客户端
client = AsyncOpenAI(
    api_key=API_KEY,
    base_url=BASE_URL
)

# ===== 必须字段 =====
REQUIRED_FIELDS = [
    "当事公司名称1", "当事人名称1", "所属公司", "公司等级", "公司位置",
    "当事人职位1", "当事人所属公司部门1","行政处罚决定书文号", "主要违法违规行为",
    "个人受行政处罚内容", "公司受行政处罚内容", "作出决定机关"
]


def clean_resp(raw_data):
    cleaned = raw_data.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return cleaned.strip()


# ===== 异步校验装饰器 =====
def ensure_json_valid_async(max_retry=5):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 从 kwargs 或 args 中获取 index 用于日志 (可选)
            idx = kwargs.get('index', 'unknown')

            for i in range(max_retry):
                try:
                    result = await func(*args, **kwargs)

                    # 解析 JSON
                    data = json.loads(clean_resp(result))

                    # 校验字段结构
                    # 假设 data 是 {"事件一": {...}, "事件二": {...}} 的结构
                    if not isinstance(data, dict):
                        raise ValueError("返回不是字典格式")

                    valid_structure = False
                    for event_name, content in data.items():
                        if isinstance(content, dict):
                            missing = [f for f in REQUIRED_FIELDS if f not in content]
                            if not missing:
                                valid_structure = True
                                break

                    if not valid_structure:
                        raise ValueError("missing field")

                    return data

                except Exception as e:
                    print(f"[索引 {idx}] 格式校验失败/异常 ({i + 1}/{max_retry}): {str(e)}")
                    if i < max_retry - 1:
                        # 指数退避等待: 1s, 2s, 4s...
                        wait_time = (2 ** i)
                        await asyncio.sleep(wait_time)

            raise Exception(f"[索引 {idx}] API返回格式始终不符合要求，已放弃")

        return wrapper

    return decorator


detail_words = """
    当事公司名称1
    当事人名称1
    当事人所属公司部门1
    当事人职位1
    所属公司
    公司等级
    公司位置
    行政处罚决定书文号
    主要违法违规行为
    个人受行政处罚内容
    公司受行政处罚内容
    作出决定机关
    是否多主体
"""


# ===== 核心异步请求函数 =====
@ensure_json_valid_async(max_retry=3)
async def extract_punish_info_async(text, index=None):
    prompt = f"""
        请从以下行政处罚文本中提取信息。
        
        要求：
        1. 返回JSON格式
        2. 必须包含以下嵌套字段
        3. 如果无法识别填 null
        
        字段：
        事件一:
        {detail_words}
        
        请注意一条信息可能以文本化表格 或单纯的文本形式传入，并且可能包含多个处罚对象，多家受处罚公司,
        请以违规事件为准 将公司和个人整合在事件中，
        如果一个事件涉及多个当事人/公司 一般违规事件只会出现一次，不会重复出现，请注意甄别；
        如果有多个事件，在json中以事件一、事件二依次列示，如果单个事件中存在多个处罚对象，以当事人名称1、当事人名称2，当事人名称3的形式列示，并在是否多主体 这个字段中标记为是，反之标示为否
        也可能只是针对某一家公司而非个人处罚，无法提取的部分记为null即可；
        如果单一事件涉及多份文书，请在 行政处罚决定书文号 字段中以;分割
        
        如果你注意到这不是行政处罚决定而是统计或者汇总性质的文件 直接将所有字段输出为null
        
        文本：
        {text}
        """

    # 异步调用 API
    response = await client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system",
             "content": "你是一个信息抽取助手,需要严谨的从给定的行政处罚信息中抽取要素，不要添加额外信息，保持严谨"},
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )


    return response.choices[0].message.content


# ===== 高并发调度器 =====
async def process_batch_high_concurrency(text_list, max_concurrent=20):
    """
    text_list: 待处理的文本列表
    max_concurrent: 最大并发数 (根据 DeepSeek 套餐调整，建议 10-50)
    """
    semaphore = asyncio.Semaphore(max_concurrent)
    results = [None] * len(text_list)

    async def bounded_task(index, text):
        # 获取信号量，控制并发
        async with semaphore:
            try:
                start = time.time()
                # 调用异步函数，传入 index 方便调试
                res = await extract_punish_info_async(text, index=index)
                end = time.time()
                results[index] = res
                print(f"[完成] 索引 {index} | 耗时 {end - start:.2f}s")
            except Exception as e:
                print(f"[失败] 索引 {index} | 错误: {str(e)}")
                results[index] = {"error": str(e), "original_text": text[:50]}  # 记录错误和原文片段

    # 创建所有任务
    tasks = [bounded_task(i, text) for i, text in enumerate(text_list)]

    print(f"开始处理 {len(tasks)} 个任务，最大并发: {max_concurrent} ...")
    start_total = time.time()

    # 并发执行
    await asyncio.gather(*tasks)

    end_total = time.time()
    print(f"\n=== 全部完成 ===")
    print(f"总耗时: {end_total - start_total:.2f}s")
    print(f"平均速度: {(end_total - start_total) / len(text_list):.2f}s/条")
    print(f"成功数: {sum(1 for r in results if r and 'error' not in r)}/{len(results)}")

    return results


async def process_batch_high_concurrency(input_dict, max_concurrent=20):
    """
    input_dict: 待处理的字典，key为标识符，value为问题内容
    max_concurrent: 最大并发数 (根据 DeepSeek 套餐调整，建议 10-50)
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    # 创建结果字典，初始化为None
    results = {}

    # 转换输入字典为列表以便处理
    items = list(input_dict.items())

    async def bounded_task(key, text):
        # 获取信号量，控制并发
        async with semaphore:
            try:
                start = time.time()
                # 调用异步函数，传入 key 方便调试
                if not is_completed(key, completed_set):
                    res = await extract_punish_info_async(text, index=key)
                    with open(f'json_store_zongju/part{partnum}/{key}.json', 'w', encoding='utf-8') as f:
                        json.dump(res, f, ensure_ascii=False, indent=2)
                    # 存储结果到对应key
                    results[key] = res

                    end = time.time()


                    print(f"[完成] Key {key} | 耗时 {end - start:.2f}s")
                # else:
                    # print(f"{key}.json 已存在 跳过")

            except Exception as e:
                print(f"[失败] Key {key} | 错误: {str(e)}")
                results[key] = {
                    "error": str(e),
                    "original_text": text[:50],  # 记录错误和原文片段
                    "status": "failed"
                }

    # 创建所有任务
    tasks = [bounded_task(key, text) for key, text in items]

    print(f"开始处理 {len(tasks)} 个任务，最大并发: {max_concurrent} ...")
    start_total = time.time()

    # 并发执行
    await asyncio.gather(*tasks)

    end_total = time.time()
    print(f"\n=== 全部完成 ===")
    print(f"总耗时: {end_total - start_total:.2f}s")
    print(f"平均速度: {(end_total - start_total) / len(items):.2f}s/条")
    success_count = sum(1 for r in results.values() if r and 'error' not in r)
    print(f"成功数: {success_count}/{len(results)}")

    return results


# ===== 主入口 =====
if __name__ == "__main__":
    # 模拟大量数据
    # sample_text = """
    # 序号 当事人名称 主要违法违规行为 行政处罚内容 作出决定机关 1 和谐健康保险股份有限公司金华中心支公司及相关责任人 编制或者提供虚假报告、报表、文件、资料 对和谐健康保险股份有限公司金华中心支公司罚款 10 万元 ； 对张长锋警告 并罚款 1 万元。 国家金融监督管理总局 金华 监管分局 2 太平财产保险有限公司金华中心支公司及相关责任人 未严格执行经报备的条款费率等 对太平财产保险有限公司金华中心支公司 警告并 罚款 33 万元 ； 对吕俊警告 并罚款 5.5 万元， 对 赵彬 警告 并罚款 4 万元， 对 王鑫 警告 并罚款 3.5 万元。 国家金融监督管理总局 金华 监管分局
    # """
    #
    # # 构造测试列表 (例如 50 条数据)
    # test_dict = dict()
    # for i in range(20):
    #     test_dict[i] = sample_text


    partnum = 1

    directtor_path = f"detail_text_cache_zongju/part{partnum}"
    test_dict = read_txt_files_to_dict(directtor_path)

    completed_set = get_done_txtname(f"json_store_zongju/part{partnum}")
    # lst = [sample_text] * 20

    # 运行异步主程序
    # 注意：DeepSeek 免费/低价版 QPS 有限，建议 max_concurrent 设为 5-10 起步测试
    # 如果是企业版高配额，可以设为 30-50
    final_results = asyncio.run(process_batch_high_concurrency(test_dict, max_concurrent=30))

    # 这里可以将 final_results 保存到文件
    with open('output.json', 'w', encoding='utf-8') as f:
        json.dump(final_results, f, ensure_ascii=False, indent=2)