import re
from cn2an import cn2an

if __name__ == '__main__':
    text = "罚款四十万元"
    a = re.search(r'([零一二三四五六七八九十百千万亿]+)\s*万元', text)
    b = a.group(1)

    print() # ✅ 正确写法：先用 smart 模式转字符串，再转 float)