# petDOC RAG 管道 - 架构设计文档

## 📐 整体架构

### 设计理念
- **零重型依赖**: 纯 Python 标准库 + YAML，无需 NLP 模型
- **模块化设计**: 每个功能独立模块，易于测试和扩展
- **配置驱动**: 所有参数可通过 YAML 配置，无需改代码
- **质量优先**: 多层质量控制，确保输出数据可用性

---

## 🔄 数据处理流程

```
┌─────────────────────────────────────────────────────────────┐
│                      输入层 (Input Layer)                    │
├─────────────────────────────────────────────────────────────┤
│  OCR 文本文件 (1390页)                                       │
│  - 格式: 纯文本 UTF-8                                        │
│  - 页标记: ≦ N ≧                                            │
│  - 特征: 含噪声、页眉页脚、装饰符                            │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                  Phase 1: 基础预处理                         │
├─────────────────────────────────────────────────────────────┤
│  [Task 1] parse_pages.py                                    │
│    └─> 页级切分 (识别 ≦ N ≧ 标记)                           │
│    └─> 输出: pages.json (1390 pages)                        │
│                                                              │
│  [Task 2] clean_ocr_text.py                                 │
│    └─> OCR 噪声清理 (去除页码装饰、乱码)                    │
│    └─> 输出: cleaned_pages.json                             │
│                                                              │
│  [Task 3] parse_structure.py                                │
│    └─> 结构识别 (篇/章/节)                                  │
│    └─> 目录过滤 (排除 TOC 页)                               │
│    └─> 跨页文本合并                                          │
│    └─> 输出: structured_sections.json (191 sections)        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              Phase 2: 智能切片与增强 (核心)                  │
├─────────────────────────────────────────────────────────────┤
│  [优化 1] content_enhancer.py                               │
│    └─> 深度清洗: 页眉页脚、连续符号、乱码行                 │
│                                                              │
│  [优化 2] smart_chunker.py                                  │
│    └─> 严格长度控制 (500-800 目标, 900 上限)                │
│    └─> 段落/句子级智能切分                                   │
│                                                              │
│  [优化 3] section_aware_chunker.py                          │
│    └─> 节边界检测 (识别子节标题)                            │
│    └─> 确保不跨节切分                                        │
│                                                              │
│  [优化 4] quality_scorer.py                                 │
│    └─> 质量评分 (加分项 + 扣分项)                           │
│    └─> 噪声识别 (0.05 vs 1.0)                               │
│                                                              │
│  [优化 5] title_tag_extractor.py                            │
│    └─> 标签提取 (仅从标题，避免误判)                        │
│                                                              │
│  [优化 6] subtopic_extractor.py                             │
│    └─> 小标题提取 (细粒度检索点)                            │
│                                                              │
│  输出: enhanced_chunks.json (2,175 chunks)                  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                Phase 3: 输出与报告                           │
├─────────────────────────────────────────────────────────────┤
│  [输出] EnhancedJSONLWriter                                 │
│    └─> 质量过滤 (< 0.5 分的丢弃)                            │
│    └─> JSONL 标准格式输出                                    │
│    └─> 生成质量统计报告                                      │
│                                                              │
│  输出文件:                                                   │
│    - rag_chunks.jsonl (2,111 条)                            │
│    - report.txt (质量报告)                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 核心数据结构

### 1. Page (页对象)
```python
{
    "page_no": int,           # 页码
    "raw_text": str,          # 原始文本
    "char_count": int         # 字符数
}
```

### 2. Section (节对象)
```python
{
    "part_title": str,        # 篇标题
    "chapter_title": str,     # 章标题
    "section_title": str,     # 节标题
    "page_start": int,        # 起始页码
    "page_end": int,          # 结束页码
    "content": str,           # 节正文
    "char_count": int,        # 字符数
    "is_toc": bool           # 是否为目录页
}
```

### 3. Chunk (最终输出)
```python
{
    "doc_id": str,            # 文档ID
    "source": str,            # 文档来源
    "chunk_id": str,          # chunk唯一标识
    "chunk_type": str,        # chunk类型
    
    // 核心内容
    "content": str,           # 正文
    "char_count": int,        # 字符数
    
    // 位置信息
    "page_start": int,        # 起始页
    "page_end": int,          # 结束页
    
    // 层级上下文
    "part_title": str,        # 篇标题
    "chapter_title": str,     # 章标题
    "section_title": str,     # 节标题
    "subtopic_title": str,    # 小标题 (新增)
    
    // 元数据
    "tags": List[str],        # 标签列表
    "quality_score": float    # 质量分 [0.0, 1.0]
}
```

---

## 🎯 关键算法

### 1. 智能切片算法 (SmartChunker)

**目标**: 生成 500-800 字的理想 chunk

**策略**:
```python
if 500 <= length <= 800:
    return [text]  # 理想长度，直接返回
    
elif length < 180:
    mark_for_merge()  # 标记待合并
    
elif 800 < length <= 850:
    return [text]  # 可接受，不切分
    
elif 850 < length <= 900:
    try_split_into_2()  # 尝试优雅二分
    
else:  # length > 900
    force_split_by_paragraph()  # 强制按段落切
    then_split_by_sentence()    # 段落仍超长则按句子切
```

**核心特性**:
- 优先按段落切分（保持语义完整）
- 段落超长则按句子切分（最小语义单元）
- 合并过短 chunk（避免碎片化）
- 严格控制上限（0 个 > 900 字）

### 2. 节边界感知 (SectionAwareChunker)

**目标**: 确保 chunk 不跨节

**检测模式**:
```regex
^第[一二三四五六七八九十百千]+节\s*.+$     # 第X节
^[一二三四五六七八九十]、.+$              # 一、二、三
^\d+[、.]\s*.+$                          # 1. 2. 3.
```

**处理流程**:
1. 扫描 section 内容，检测子节标题
2. 如发现子节，按子节边界拆分
3. 每个子节单独调用 SmartChunker 切片
4. 无子节则直接切片

### 3. 质量评分算法 (QualityScorer)

**公式**:
```python
score = base_score (0.6)
      + has_section_title (0.3)
      + length_in_ideal_range (0.2)
      + chinese_ratio_high (0.15)
      - has_decoration_noise (0.3)
      - too_short (0.4)
      - special_char_high (0.3)
      - garbled_symbols (0.4)

final_score = clamp(score, 0.0, 1.0)
```

**扣分触发条件**:
- 装饰噪声: 含 `!!!!`, `— ! + —` 等
- 太短: < 120 字 (扣 0.4), < 180 字 (扣 0.2)
- 特殊字符: > 15% (扣 0.3), > 10% (扣 0.15)
- 乱码符号: 连续大写字母、数字、控制字符

---

## 🔧 配置系统

### config.yaml 结构

```yaml
# OCR 清理规则
ocr_cleaning:
  page_decorators: [正则模式列表]
  noise_patterns: [噪声行模式]
  min_line_length: 3

# 结构识别
structure_patterns:
  part: '^第[一二三四五六七八九十百千]+篇'
  chapter: '^第[一二三四五六七八九十百千]+章'
  section: '^第[一二三四五六七八九十百千]+节'

# Chunk 切片参数
chunking:
  target_length: 600      # 目标长度
  min_length: 150         # 最小长度
  max_length: 1200        # 最大长度
  overlap: 0              # 重叠字符数

# 标签生成
tagging:
  predefined_tags:
    - 犬
    - 猫
    - 鸟
    # ...

# 质量评分权重
quality_scoring:
  has_section_title: 0.3
  length_in_range: 0.2
  high_chinese_ratio: 0.15
  min_threshold: 0.5      # 输出过滤阈值
```

---

## 🧪 测试策略

### 单元测试
每个优化模块都有独立测试用例：
```bash
python scripts/content_enhancer.py      # 测试清洗
python scripts/smart_chunker.py         # 测试切片
python scripts/quality_scorer.py        # 测试评分
```

### 集成测试
```bash
# Phase 1 测试
python scripts/test_phase1.py

# 完整管道测试
python scripts/run_pipeline.py
```

### 质量检查
```bash
# 检查 section 质量
python scripts/check_sections.py

# 随机抽样预览
python scripts/quick_preview.py
```

---

## 📈 性能优化

### 内存管理
- 流式处理: 逐行读取 JSONL，避免一次加载全部
- 分批处理: sections 分批处理，避免内存峰值
- 中间文件: 各阶段输出中间文件，支持断点续跑

### 速度优化
- 正则预编译: 所有正则模式预编译缓存
- 避免重复计算: 字符数、中文占比等缓存
- 并行潜力: sections 可并行处理（待实现）

### 指标
- 处理速度: ~15 页/秒
- 内存占用: < 500 MB
- 启动时间: < 1 秒

---

## 🔄 扩展点

### 1. 新增清洗规则
编辑 `content_enhancer.py`:
```python
HEADER_FOOTER_PATTERNS.append(r'^新模式$')
```

### 2. 调整长度参数
编辑 `config.yaml`:
```yaml
chunking:
  target_length: 700  # 改为 700 字目标
```

### 3. 新增标签类别
编辑 `title_tag_extractor.py`:
```python
KEYWORD_TO_TAGS['新关键词'] = ['新标签']
```

### 4. 自定义质量评分
编辑 `quality_scorer.py`:
```python
# 修改权重
metrics.has_section_title = 0.4  # 提高权重
```

---

## 🐛 常见问题

### Q: Chunk 长度不符合预期？
A: 调整 `config.yaml` 中的 `chunking.target_length`

### Q: 质量分普遍偏低？
A: 检查扣分项权重，可能需要降低扣分力度

### Q: 标签覆盖不足？
A: 扩展 `title_tag_extractor.py` 的 `KEYWORD_TO_TAGS`

### Q: 节边界仍有混淆？
A: 增强 `section_aware_chunker.py` 的 `SECTION_PATTERNS`

---

## 📚 参考资料

- [RAG 最佳实践](https://arxiv.org/abs/2005.11401)
- [Text Chunking Strategies](https://www.pinecone.io/learn/chunking-strategies/)
- [Quality Metrics for RAG](https://research.google/pubs/pub51366/)

---

**文档版本**: 1.0  
**最后更新**: 2026-04-01  
**维护者**: petDOC Team
