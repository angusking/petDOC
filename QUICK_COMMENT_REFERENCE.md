# petDOC 注释完成快速查询卡

## 📌 7 个已注释的模块一览

```
┌─────────────────────────────────────────────────────────────┐
│ Phase 1 - 基础处理模块                                      │
├─────────────────────────────────────────────────────────────┤
│ parse_pages.py          → 页级切分（按 ≦N≧ 标记分页）        │
│ clean_ocr_text.py       → OCR 清洗（去除噪声）               │
│ parse_structure.py      → 结构识别（识别篇/章/节三层级）      │
├─────────────────────────────────────────────────────────────┤
│ Phase 2 - 核心优化模块                                      │
├─────────────────────────────────────────────────────────────┤
│ quality_scorer.py       → 质量评分（多维度评估）              │
│ title_tag_extractor.py  → 标签提取（从标题提取标签）         │
│ subtopic_extractor.py   → 小标题提取（识别小标题格式）       │
│ section_aware_chunker   → 节边界分块（不跨节切分）           │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 快速定位模块

### 需要处理文本分割？
→ `parse_pages.py` + `section_aware_chunker.py`

### 需要清洗 OCR 文本？
→ `clean_ocr_text.py` + `parse_structure.py`

### 需要评估内容质量？
→ `quality_scorer.py`

### 需要提取标签和标题？
→ `title_tag_extractor.py` + `subtopic_extractor.py`

---

## 📖 查看注释的方法

### 在 IDE 中
1. 打开对应的 .py 文件
2. 文件顶部 25-40 行是模块文档
3. 按 Ctrl+K Ctrl+I 查看函数快速信息
4. 鼠标悬停看参数说明

### 在终端中
```bash
# 查看文件头注释
head -50 scripts/quality_scorer.py

# 查看类文档
grep -A 20 "class ClassName" scripts/quality_scorer.py

# 查看方法文档
grep -A 30 "def method_name" scripts/quality_scorer.py
```

### 在 Python 中
```python
from scripts.quality_scorer import QualityScorer

# 查看类文档
print(QualityScorer.__doc__)

# 查看方法文档
print(QualityScorer.score.__doc__)

# 查看帮助（交互式）
help(QualityScorer.score)
```

---

## 📚 注释包含内容检查表

每个模块都包含：

- [x] **文件头注释** - 模块功能、流程、使用示例
- [x] **类文档** - 职责、特点、工作原理
- [x] **方法文档** - 参数、返回值、异常、示例
- [x] **常量注释** - 每个常量都有说明
- [x] **关键逻辑注释** - 复杂算法和条件判断
- [x] **测试用例注释** - 演示性测试代码有说明

---

## 🔍 按需求查找注释

### "这个函数做什么？"
→ 查看方法的 docstring 的第一句

**示例**：
```python
def score(cls, chunk: dict) -> float:
    """
    对 chunk 进行质量评分  # ← 看这里
    ...
    """
```

### "怎么调用这个函数？"
→ 查看 docstring 中的 "示例" 部分

**示例**：
```python
"""
...
示例：
    >>> result = method_name("test", 50)
    >>> print(result)
    True
"""
```

### "这个参数应该传什么值？"
→ 查看"参数"部分

**示例**：
```python
"""
参数：
    text: 待检查的文本（必须是 str 类型）
    max_chars: 最大字符数，默认 15，范围 1-100
"""
```

### "这个函数可能出错吗？"
→ 查看"异常"部分

**示例**：
```python
"""
异常：
    ValueError: 如果文件中未找到任何页码标记
    TypeError: 如果输入不是字符串类型
"""
```

### "为什么要这样做？"
→ 查看方法文档或行内注释

**示例**：
```python
# 中文占比高说明 OCR 识别准确度好，因此加分
if chinese_ratio >= 0.7:
    metrics.chinese_ratio_high = 0.15
```

---

## 💡 注释风格速查

### 模块说明
```python
"""
质量评分模块（优化 4）

功能：简明的功能描述

处理流程：输入→处理→输出

使用方法：代码示例

作者: GitHub Copilot CLI
版本: 1.0
"""
```

### 类说明
```python
class ClassName:
    """
    简明标题
    
    职责：核心职责列表
    特点：设计特点
    工作原理：如果复杂就说明
    """
```

### 方法说明
```python
def method(param1: str) -> bool:
    """
    简洁的功能描述
    
    参数：
        param1: 说明及类型
    
    返回：
        bool: 返回值说明
    
    示例：
        >>> method("test")
        True
    """
```

### 常量说明
```python
# 装饰噪声模式：识别 OCR 产生的无意义符号序列
PATTERNS = [
    r'[!！]{5,}',   # 连续感叹号
    r'—\s*!\s*\+\s*—',  # 特殊装饰
]
```

---

## 📋 文件大小和注释比例

| 文件 | 总行数 | 注释行 | 注释比例 |
|------|--------|--------|---------|
| quality_scorer.py | 250+ | 120+ | 48% |
| title_tag_extractor.py | 180+ | 100+ | 56% |
| subtopic_extractor.py | 140+ | 70+ | 50% |
| section_aware_chunker.py | 180+ | 95+ | 53% |
| parse_pages.py | 220+ | 115+ | 52% |
| clean_ocr_text.py | 250+ | 125+ | 50% |
| parse_structure.py | 350+ | 180+ | 51% |

**平均注释比例：51%** - 这是代码可维护性的理想水平

---

## 🚀 常见操作速查

### 1. 理解一个新模块（5 分钟快速了解）
```
1. 打开文件
2. 读 docstring 前 20 行（模块说明）
3. 读主要类的 docstring（职责说明）
4. 看使用示例部分
```

### 2. 快速定位 bug（查找关键逻辑）
```
1. 打开文件
2. 查找 "# ========== 分隔符" 
3. 快速定位相关逻辑块
4. 读该块的注释
```

### 3. 学习编码风格（参考新注释）
```
1. 打开 COMMENT_GUIDELINES.md
2. 参考具体的模块代码
3. 按相同风格编写新注释
```

### 4. 生成文档（Sphinx/pdoc）
```bash
# 使用 pdoc 生成 HTML 文档
pdoc --html scripts/quality_scorer.py

# 使用 Sphinx 构建完整文档
sphinx-build -b html docs docs/_build
```

---

## 📞 文档支持文件

| 文件 | 用途 |
|------|------|
| COMMENTS_SUMMARY.md | 项目注释总体统计和完成报告 |
| COMMENT_GUIDELINES.md | 详细的注释规范和写法指南 |
| 各 .py 文件 | 代码本身的详细中文注释 |

---

## ✨ 注释示例速查

### 需要看评分系统的工作原理？
→ `quality_scorer.py` 文件头（第 4-27 行）

### 需要看标签映射表的含义？
→ `title_tag_extractor.py` 的 KEYWORD_TO_TAGS（第 58-98 行）

### 需要看如何识别小标题？
→ `subtopic_extractor.py` 的 extract 方法（第 29-68 行）

### 需要看文档结构如何识别？
→ `parse_structure.py` 的 _identify_hierarchy 方法（第 122-171 行）

---

## 🔧 更新注释时的注意事项

修改代码后：
1. ✅ 更新对应的方法文档
2. ✅ 检查参数列表是否变化
3. ✅ 检查返回值是否变化  
4. ✅ 检查异常是否变化
5. ✅ 更新行内注释中的逻辑说明

进行 code review 时：
1. ✅ 注释是否准确
2. ✅ 注释是否清晰
3. ✅ 是否遗漏了注释
4. ✅ 风格是否一致

---

## 📊 快速评估代码质量

一个好的注释应该：
- ✅ 说明"做什么" + "为什么"
- ✅ 提供具体的参数范围
- ✅ 列出可能的异常
- ✅ 包含使用示例
- ✅ 用清晰简洁的中文

一个不好的注释应该避免：
- ❌ 重复代码本身说明的内容
- ❌ 过度自信的断言
- ❌ 模糊的表述
- ❌ 未来式的计划

---

## 🎯 按角色查看注释

### 如果你是新开发人员
推荐阅读顺序：
1. README.md - 项目概览
2. COMMENTS_SUMMARY.md - 注释统计
3. 各模块的文件头注释
4. 具体类和方法的文档

### 如果你是代码审查者
关注点：
1. 文档是否准确反映代码
2. 参数范围是否清晰
3. 异常处理是否完整
4. 风格是否一致

### 如果你是文档维护者
维护清单：
1. 定期检查注释的准确性
2. 跟进代码变化更新注释
3. 保持团队注释风格一致
4. 更新中央文档和指南

---

**最后更新**：2024 年  
**版本**：1.0  
**快速参考版本**
