import json
import time
from functools import wraps
from openai import OpenAI

# ===== API配置 =====
client = OpenAI(
    api_key="sk-666889e03cfe4f02929a56fb6618df8d",
    base_url="https://api.deepseek.com"
)

# ===== 必须字段 =====
REQUIRED_FIELDS = [
    "当事公司名称1",
    "当事人名称1",
    "所属公司",
    "公司等级",
    "公司位置",
    "职位",
    "行政处罚决定书文号",
    "主要违法违规行为",
    "个人受行政处罚内容",
    "公司受行政处罚内容",
    "作出决定机关"
]

def clean_resp(raw_data):
    # 1. 去除首尾的空白字符
    cleaned = raw_data.strip()

    # 2. 去除开头的 ```json 和结尾的 ```
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]  # 去掉前7个字符
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]  # 去掉后3个字符

    # 再次去除可能残留的换行符
    cleaned = cleaned.strip()

    return cleaned



# ===== 校验装饰器 =====
def ensure_json_valid(max_retry=5):
    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            for i in range(max_retry):

                result = func(*args, **kwargs)

                try:
                    data = json.loads(clean_resp(result))

                    # 检查字段
                    for field in REQUIRED_FIELDS:
                        for event , content in data.items():
                            if field not in content:
                                print(field)
                                raise ValueError("missing field")

                    return data

                except Exception:
                    print(f"返回格式错误，重试 {i+1}/{max_retry}")
                    time.sleep(1)

            raise Exception("API返回格式始终不符合要求")

        return wrapper

    return decorator


detail_words = """
    当事公司名称1
    当事人名称1
    所属公司
    公司等级
    公司位置
    职位
    行政处罚决定书文号
    主要违法违规行为
    个人受行政处罚内容
    公司受行政处罚内容
    作出决定机关
    是否多主体
    涉及机构类型
"""

# ===== DeepSeek请求 =====
@ensure_json_valid()
def extract_punish_info(text):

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
        涉及机构类型指的是被处罚的公司是属于属于银行、保险、券商、基金等金融机构类型,特别的如果是保险行业请区分保险中介、保险公司和保险公估等细分机构类型
        
        文本：
        {text}
    """

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "你是一个信息抽取助手,需要严谨的从给定的行政处罚信息中抽取要素，不要添加额外信息，保持严谨"},
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    return response.choices[0].message.content


# ===== 调用 =====
if __name__ == "__main__":

    text = """
    序号 当事人名称 主要违法违规行为 行政处罚内容 作出决定机关 1 和谐健康保险股份有限公司金华中心支公司及相关责任人 编制或者提供虚假报告、报表、文件、资料 对和谐健康保险股份有限公司金华中心支公司罚款 10 万元 ； 对张长锋警告 并罚款 1 万元。 国家金融监督管理总局 金华 监管分局 2 太平财产保险有限公司金华中心支公司及相关责任人 未严格执行经报备的条款费率等 对太平财产保险有限公司金华中心支公司 警告并 罚款 33 万元 ； 对吕俊警告 并罚款 5.5 万元， 对 赵彬 警告 并罚款 4 万元， 对 王鑫 警告 并罚款 3.5 万元。 国家金融监督管理总局 金华 监管分局
    """

    result = extract_punish_info(text)

    print(result)