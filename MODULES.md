# petDOC RAG 管道 - 模块详细说明

## 📦 模块总览

| 模块 | 类型 | 功能 | 依赖 |
|------|------|------|------|
| `parse_pages.py` | 基础 | 页级切分 | - |
| `clean_ocr_text.py` | 基础 | OCR 清理 | config.yaml |
| `parse_structure.py` | 基础 | 结构识别 | config.yaml |
| `content_enhancer.py` | 优化 | Content 深度清洗 | - |
| `smart_chunker.py` | 优化 | 智能长度控制 | - |
| `section_aware_chunker.py` | 优化 | 节边界感知 | smart_chunker |
| `quality_scorer.py` | 优化 | 质量评分 | - |
| `title_tag_extractor.py` | 优化 | 标签提取 | - |
| `subtopic_extractor.py` | 优化 | 小标题提取 | - |
| `run_pipeline.py` | 主程序 | 完整管道编排 | 所有模块 |

---

## 🔷 基础模块

### parse_pages.py

**功能**: 按页标记切分 OCR 文本

**核心类**: `PageParser`

#### API

```python
class PageParser:
    def __init__(self, page_marker: str = '≦ (\\d+) ≧')
        """
        初始化页解析器
        
        Args:
            page_marker: 页标记正则模式
        """
    
    def parse(self, file_path: str) -> List[Page]
        """
        解析 OCR 文件
        
        Args:
            file_path: 输入文件路径
            
        Returns:
            List[Page]: 页对象列表
        """
    
    def save(self, output_file: str)
        """保存结果到 JSON"""
```

#### 数据结构

```python
@dataclass
class Page:
    page_no: int          # 页码
    raw_text: str         # 原始文本
    char_count: int       # 字符数
```

#### 使用示例

```python
from parse_pages import PageParser

parser = PageParser()
pages = parser.parse('input/ocr_file.txt')
parser.save('output/intermediate/pages.json')

print(f"解析了 {len(pages)} 页")
```

---

### clean_ocr_text.py

**功能**: 清理 OCR 噪声（页码装饰、乱码行）

**核心类**: `OCRCleaner`

#### API

```python
class OCRCleaner:
    def __init__(self, config_file: str = 'config/config.yaml')
        """
        初始化清理器
        
        Args:
            config_file: 配置文件路径
        """
    
    def clean(self, pages_data: List[dict]) -> List[CleanedPage]
        """
        清理页面噪声
        
        Args:
            pages_data: 页面数据列表
            
        Returns:
            List[CleanedPage]: 清理后的页面
        """
    
    def _remove_page_decorators(self, text: str) -> str
        """去除页码装饰符"""
    
    def _remove_noise_lines(self, text: str) -> str
        """去除噪声行"""
    
    def _is_header_footer(self, line: str) -> bool
        """判断是否为页眉页脚"""
```

#### 配置项 (config.yaml)

```yaml
ocr_cleaning:
  page_decorators:
    - '^—\s*\d+\s*—.*$'      # — 12 — 篇标题
    - '^.*—\s*\d+\s*—$'      # 篇标题 — 12 —
  
  noise_patterns:
    - '^[A-Z\s]{20,}$'       # 纯大写行
    - '^[!！]{5,}$'          # 连续感叹号
  
  min_line_length: 3
```

#### 使用示例

```python
from clean_ocr_text import OCRCleaner

cleaner = OCRCleaner()
cleaned = cleaner.clean(pages)
cleaner.save('output/intermediate/cleaned_pages.json')

print(f"移除了 {sum(p.removed_lines for p in cleaned)} 行噪声")
```

---

### parse_structure.py

**功能**: 识别文档结构（篇/章/节），过滤目录页

**核心类**: `StructureParser`

#### API

```python
class StructureParser:
    def __init__(self, config_file: str = 'config/config.yaml')
        """初始化结构解析器"""
    
    def parse(self, pages_data: List[dict]) -> List[Section]
        """
        解析文档结构
        
        Returns:
            List[Section]: 节对象列表（已过滤目录页）
        """
    
    def _identify_hierarchy(self, page: dict) -> Optional[Hierarchy]
        """识别层级标题"""
    
    def _is_toc_page(self, page: dict) -> bool
        """判断是否为目录页"""
    
    def _build_document_tree(self) -> List[Section]
        """构建文档树"""
```

#### 层级识别

```python
@dataclass
class Hierarchy:
    level: str            # 'part' | 'chapter' | 'section'
    title: str            # 标题文本
    page_no: int          # 页码
```

#### 目录页检测规则

1. 省略号密度 > 5 个 `⋯` 每 100 字
2. 括号页码密度 > 3 个 `（N）` 每页
3. 标题密度 > 5 个 `第X章/节` 每页
4. 综合判断: 满足 2 个及以上条件

#### 使用示例

```python
from parse_structure import StructureParser

parser = StructureParser()
sections = parser.parse(cleaned_pages)
parser.save('output/intermediate/structured_sections.json')

print(f"识别了 {len(sections)} 个有效 section")
```

---

## 🔶 优化模块

### content_enhancer.py

**功能**: 深度清洗 chunk 内容（去除页眉页脚、装饰行）

**核心类**: `ContentEnhancer`

#### API

```python
class ContentEnhancer:
    """静态工具类，无需实例化"""
    
    @classmethod
    def clean(cls, content: str) -> str
        """
        清洗 chunk 内容
        
        Args:
            content: 原始内容
            
        Returns:
            str: 清洗后的内容
        """
```

#### 清洗规则

```python
# 页眉页脚模式
HEADER_FOOTER_PATTERNS = [
    r'^—\s*\d+\s*—.*$',          # — 12 — 篇标题
    r'^.*—\s*[)\]\}]\s*—$',      # xxx — ) —
    r'^\s*—\s*\d+\s*—\s*$',      # 单独装饰行
]

# 装饰行模式
DECORATION_PATTERNS = [
    r'^[!！]{5,}.*$',            # !!!!!!!!
    r'^[⋯]{3,}$',                # ⋯⋯⋯
    r'^[-—–]{5,}$',              # -----
]

# 乱码行模式
GARBLED_PATTERNS = [
    r'^[A-Z\s]{20,}$',           # 连续大写
    r'[\x00-\x1F\x7F-\x9F]{3,}', # 控制字符
]
```

#### 使用示例

```python
from content_enhancer import ContentEnhancer

raw_content = """
第一篇 宠物习性 — ) —
!!!!!!!!!!!!!!!!!!!
狗的消化特征
— 12 —
正文内容...
"""

cleaned = ContentEnhancer.clean(raw_content)
# 输出: "第一篇 宠物习性\n狗的消化特征\n正文内容..."
```

---

### smart_chunker.py

**功能**: 严格长度控制的智能切片

**核心类**: `SmartChunker`

#### API

```python
class SmartChunker:
    """静态工具类"""
    
    # 长度参数
    TARGET_MIN = 500
    TARGET_MAX = 800
    HARD_MAX = 900
    HARD_MIN = 180
    SPLIT_THRESHOLD = 850
    
    @classmethod
    def chunk_section(cls, text: str, section_title: str = '') -> List[str]
        """
        切分 section 文本
        
        Args:
            text: section 正文
            section_title: section 标题（用于判断）
            
        Returns:
            List[str]: chunk 列表
        """
```

#### 切分策略

```python
# 5 种情况处理
if 500 <= len(text) <= 800:
    return [text]  # Case 1: 理想长度
elif len(text) < 180:
    return [text]  # Case 2: 待合并
elif 800 < len(text) <= 850:
    return [text]  # Case 3: 可接受
elif 850 < len(text) <= 900:
    try_split_2()  # Case 4: 优雅切分
else:
    force_split()  # Case 5: 强制切分
```

#### 使用示例

```python
from smart_chunker import SmartChunker

long_text = "..." * 1000  # 3000 字

chunks = SmartChunker.chunk_section(long_text, "狗的习性")

for i, chunk in enumerate(chunks, 1):
    print(f"Chunk {i}: {len(chunk)} 字")
```

---

### section_aware_chunker.py

**功能**: 节边界感知，确保不跨节切分

**核心类**: `SectionAwareChunker`

#### API

```python
class SectionAwareChunker:
    """静态工具类"""
    
    # 子节模式
    SECTION_PATTERNS = [
        r'^第[一二三四五六七八九十百千]+节\s*.+$',
        r'^[一二三四五六七八九十]、.+$',
        r'^\d+[、.]\s*.+$',
    ]
    
    @classmethod
    def chunk_section(cls, text: str, section_title: str = '') -> List[str]
        """
        节边界感知切分
        
        流程:
        1. 检测子节
        2. 按子节拆分
        3. 每个子节单独切片
        """
    
    @classmethod
    def _detect_subsections(cls, text: str) -> List[Tuple[str, str]]
        """
        检测子节
        
        Returns:
            List[(title, content)]: 子节列表
        """
```

#### 使用示例

```python
from section_aware_chunker import SectionAwareChunker

text_with_subsections = """
第一节 狗的习性

一、狗的消化特征
内容1...

二、狗的本能
内容2...
"""

chunks = SectionAwareChunker.chunk_section(text_with_subsections)
# 自动按子节拆分，确保不混淆
```

---

### quality_scorer.py

**功能**: 质量评分（加分 + 扣分机制）

**核心类**: `QualityScorer`

#### API

```python
class QualityScorer:
    """静态工具类"""
    
    @classmethod
    def score(cls, chunk: dict) -> float
        """
        评估 chunk 质量
        
        Args:
            chunk: {
                'content': str,
                'char_count': int,
                'section_title': str
            }
            
        Returns:
            float: 质量分 [0.0, 1.0]
        """
```

#### 评分公式

```python
@dataclass
class QualityMetrics:
    base_score: float = 0.6
    
    # 加分项
    has_section_title: float = 0.0       # +0.3
    length_in_ideal_range: float = 0.0   # +0.2
    chinese_ratio_high: float = 0.0      # +0.15
    
    # 扣分项
    has_decoration_noise: float = 0.0    # -0.3
    too_short: float = 0.0               # -0.4
    special_char_high: float = 0.0       # -0.3
    garbled_symbols: float = 0.0         # -0.4
    
    @property
    def final_score(self) -> float:
        return clamp(sum_all, 0.0, 1.0)
```

#### 使用示例

```python
from quality_scorer import QualityScorer

chunk = {
    'content': '狗在消化、本能、感觉...',
    'char_count': 674,
    'section_title': '第一节 狗的习性'
}

score = QualityScorer.score(chunk)
print(f"质量分: {score:.2f}")  # 质量分: 1.00
```

---

### title_tag_extractor.py

**功能**: 从标题提取标签（避免正文误判）

**核心类**: `TitleTagExtractor`

#### API

```python
class TitleTagExtractor:
    """静态工具类"""
    
    # 关键词映射
    KEYWORD_TO_TAGS = {
        '犬': ['犬'],
        '狗': ['犬'],
        '猫': ['猫'],
        '养': ['喂养'],
        '疾病': ['疾病'],
        # ...
    }
    
    @classmethod
    def extract(cls, chapter_title: str = '', section_title: str = '') -> List[str]
        """
        提取标签
        
        Args:
            chapter_title: 章标题
            section_title: 节标题
            
        Returns:
            List[str]: 标签列表（已排序）
        """
```

#### 使用示例

```python
from title_tag_extractor import TitleTagExtractor

tags = TitleTagExtractor.extract(
    chapter_title='第一章 犬类宠物的饲养繁育',
    section_title='第一节 狗的喂养'
)

print(tags)  # ['喂养', '犬', '繁殖']
```

---

### subtopic_extractor.py

**功能**: 从正文提取小标题（细粒度检索点）

**核心类**: `SubtopicExtractor`

#### API

```python
class SubtopicExtractor:
    """静态工具类"""
    
    # 小标题模式
    SUBTOPIC_PATTERNS = [
        r'^[一二三四五六七八九十]+、\s*(.+)$',   # 一、二、三
        r'^\d+[、.]\s*(.+)$',                     # 1. 2. 3.
        r'^\(\d+\)\s*(.+)$',                      # (1) (2)
    ]
    
    # 疾病名模式
    DISEASE_PATTERNS = [
        r'^(.{2,8})[病症炎]$',                   # XXX病、XXX炎
        r'^(.{2,8})病毒感染$',                    # XXX病毒感染
    ]
    
    @classmethod
    def extract(cls, content: str, max_chars: int = 15) -> Optional[str]
        """
        提取小标题
        
        Args:
            content: chunk 内容
            max_chars: 小标题最大长度
            
        Returns:
            Optional[str]: 小标题，或 None
        """
```

#### 使用示例

```python
from subtopic_extractor import SubtopicExtractor

content1 = "齿石\n齿石是牙齿表面..."
content2 = "一、犬的消化特征\n狗的祖先..."

subtopic1 = SubtopicExtractor.extract(content1)  # "齿石"
subtopic2 = SubtopicExtractor.extract(content2)  # "犬的消化特征"
```

---

## 🔷 主程序

### run_pipeline.py

**功能**: 完整管道编排

**核心类**: `EnhancedChunkBuilder`, `EnhancedJSONLWriter`

#### API

```python
class EnhancedChunkBuilder:
    def __init__(self)
        """初始化构建器"""
    
    def build(self, sections_file: str) -> List[Dict]
        """
        构建 chunks（集成所有优化）
        
        流程:
        1. 加载 sections
        2. 逐个处理（优化 1-6）
        3. 合并过短 chunks
        4. 生成元数据
        
        Returns:
            List[Dict]: chunk 列表
        """
    
    def save(self, output_file: str)
        """保存到 JSON"""


class EnhancedJSONLWriter:
    def __init__(self, quality_threshold: float = 0.5)
        """
        初始化输出器
        
        Args:
            quality_threshold: 质量分阈值
        """
    
    def write(self, chunks_file: str, output_file: str)
        """
        写入 JSONL
        
        流程:
        1. 加载 chunks
        2. 过滤低质量
        3. 写入 JSONL
        4. 生成报告
        """
```

#### 使用示例

```python
from run_pipeline import EnhancedChunkBuilder, EnhancedJSONLWriter

# 构建 chunks
builder = EnhancedChunkBuilder()
chunks = builder.build('output/intermediate/structured_sections.json')
builder.save('output/intermediate/enhanced_chunks.json')

# 输出 JSONL
writer = EnhancedJSONLWriter(quality_threshold=0.5)
writer.write(
    'output/intermediate/enhanced_chunks.json',
    'output/chunks/rag_chunks.jsonl'
)
```

---

## 🛠️ 工具函数

### 常用辅助函数

```python
# 文本处理
def normalize_text(text: str) -> str
    """标准化文本（去多余空白）"""

def count_chinese_chars(text: str) -> int
    """统计中文字符数"""

def split_sentences(text: str) -> List[str]
    """按句子切分"""

# 正则工具
def compile_patterns(patterns: List[str]) -> List[re.Pattern]
    """批量预编译正则"""

def match_any(text: str, patterns: List[re.Pattern]) -> bool
    """匹配任一模式"""

# 文件 IO
def load_json(file_path: str) -> Any
    """加载 JSON 文件"""

def save_json(data: Any, file_path: str)
    """保存 JSON 文件"""

def load_jsonl(file_path: str) -> Generator
    """流式加载 JSONL"""
```

---

## 📝 代码风格

### 命名规范
- **类名**: PascalCase (例: `ContentEnhancer`)
- **函数名**: snake_case (例: `chunk_section`)
- **常量**: UPPER_CASE (例: `TARGET_MAX`)
- **私有方法**: `_method_name`

### 文档字符串
```python
def function_name(arg1: type, arg2: type) -> return_type:
    """
    函数简述（单行）
    
    详细说明（可选，多行）
    
    Args:
        arg1: 参数1说明
        arg2: 参数2说明
        
    Returns:
        return_type: 返回值说明
        
    Raises:
        Exception: 异常说明（可选）
    """
```

### 类型提示
所有公开 API 必须有类型提示：
```python
from typing import List, Dict, Optional, Tuple

def process(data: List[Dict]) -> Optional[str]:
    pass
```

---

## 🧪 测试示例

### 单元测试模板

```python
# test_module.py
import unittest
from module import ClassName

class TestClassName(unittest.TestCase):
    def setUp(self):
        """测试前准备"""
        self.obj = ClassName()
    
    def test_basic_case(self):
        """测试基本情况"""
        result = self.obj.method(input_data)
        self.assertEqual(result, expected)
    
    def test_edge_case(self):
        """测试边界情况"""
        result = self.obj.method(edge_input)
        self.assertIsNotNone(result)

if __name__ == '__main__':
    unittest.main()
```

---

## 📚 依赖说明

### Python 标准库
- `re`: 正则表达式
- `json`: JSON 处理
- `pathlib`: 路径操作
- `dataclasses`: 数据类
- `typing`: 类型提示

### 第三方库
- `pyyaml>=6.0`: YAML 配置文件解析

### 安装
```bash
pip install -r requirements.txt
```

---

**文档版本**: 1.0  
**最后更新**: 2026-04-01  
**维护者**: petDOC Team
