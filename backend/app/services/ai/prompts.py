"""Prompt 模板常量。

3 个 prompt 全部带 JSON Schema 示例与硬约束。LLM 输出形状由 schema_model
（Pydantic）二次校验，prompt 里的示例只起"格式锚"作用。
"""

VL_PROMPT = """请识别图片中所有可能需要丢弃或分类处理的物品，包括食物残渣、包装、日用品、电子产品等。

只输出以下 JSON 格式（无其他说明、无 markdown 代码块）：
{"items": [{"name": "物体名", "confidence": 0.0~1.0}]}

规则：
- 识别图片中所有可见的物品（食物、包装、容器、日用品等均可）
- 同一物体只出现一次
- 如果实在看不到任何物品，返回空 items 数组
- name 1~32 字符；confidence 0.0~1.0
"""


NORMALIZE_PROMPT = """请将用户输入的物品名称列表规范化为"标准名"。

输入示例：["吃剩的苹果核", "烂苹果"]
输出格式（必须严格遵守，canonical_names 数组按顺序与输入一一对应）：
{"canonical_names": ["苹果核", "烂苹果"]}

规则：
- 去除"吃剩的"、"用过的"、"破的"等状态描述
- 合并同义/同物不同名（"果核"+"苹果核"→"苹果核"）
- canonical_names 长度必须 = 输入长度
- 每个规范名 1~32 字符
"""


COMPLETE_PROMPT = """请为以下垃圾物品生成分类指导信息。

物品名：{name}
城市：{city_name}
分类标准（4 选 1，category_code 必须严格匹配其中一个）：
  - recyclable  可回收物
  - hazardous   有害垃圾
  - wet         湿垃圾（厨余垃圾）
  - dry         干垃圾（其他垃圾）

输出 JSON：
{{"category_code": "wet", "definition": "...", "processing_method": "...", "disposal_notes": "..."}}

字段约束：
- category_code: 仅 recyclable / hazardous / wet / dry 之一
- definition: 5~500 字符，说明这是什么
- processing_method: 5~500 字符，描述投放前处理方式
- disposal_notes: 0~500 字符，投放禁忌/步骤（可空字符串）
"""