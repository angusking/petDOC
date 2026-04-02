# 📚 petDOC 项目文档索引

欢迎来到 petDOC RAG 数据预处理管道！本索引帮助您快速找到所需文档。

---

## 🚀 快速入门

**新手必读**:
1. 📄 [README.md](README.md) - 项目概述和快速开始
2. 📄 [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 完整项目总结
3. 📊 [output/chunks/report.txt](output/chunks/report.txt) - 数据质量报告

**5 分钟上手**:
```bash
.venv\Scripts\Activate.ps1                          # 激活环境
python scripts/run_pipeline.py                      # 运行管道
python scripts/quick_preview.py                     # 查看样本
```

---

## 📖 完整文档列表

### 用户文档

| 文档 | 用途 | 适合人群 |
|------|------|----------|
| [README.md](README.md) | 项目介绍、快速开始 | 🔰 所有用户 |
| [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) | 完整项目总结、技术亮点 | 📊 项目管理者 |
| [ACCEPTANCE.md](ACCEPTANCE.md) | 验收报告、质量指标 | ✅ 验收人员 |

### 技术文档

| 文档 | 用途 | 适合人群 |
|------|------|----------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | 架构设计、数据流程 | 🏗️ 架构师、开发者 |
| [MODULES.md](MODULES.md) | 模块详细 API 说明 | 💻 开发者、维护者 |

### 配置文件

| 文件 | 用途 | 说明 |
|------|------|------|
| [config/config.yaml](config/config.yaml) | 管道配置参数 | 调整长度、权重、标签词库 |
| [requirements.txt](requirements.txt) | Python 依赖 | `pip install -r requirements.txt` |

---

## 🎯 按需查阅

### 我想...

#### 1. 了解项目是什么
→ 阅读 [README.md](README.md) 的"项目简介"部分

#### 2. 快速运行管道
→ 阅读 [README.md](README.md) 的"快速开始"部分

#### 3. 理解数据质量
→ 查看 [output/chunks/report.txt](output/chunks/report.txt)  
→ 阅读 [ACCEPTANCE.md](ACCEPTANCE.md) 的"核心指标"

#### 4. 调整 chunk 长度
→ 编辑 [config/config.yaml](config/config.yaml) 的 `chunking.target_length`  
→ 参考 [ARCHITECTURE.md](ARCHITECTURE.md) 的"配置系统"部分

#### 5. 理解整体架构
→ 阅读 [ARCHITECTURE.md](ARCHITECTURE.md) 的"数据处理流程"  
→ 查看流程图和数据结构说明

#### 6. 查看模块 API
→ 阅读 [MODULES.md](MODULES.md)  
→ 找到对应模块的 API 说明和使用示例

#### 7. 添加新的清洗规则
→ 编辑 `scripts/content_enhancer.py`  
→ 参考 [MODULES.md](MODULES.md) 的 `content_enhancer.py` 部分

#### 8. 扩展标签词库
→ 编辑 `scripts/title_tag_extractor.py` 的 `KEYWORD_TO_TAGS`  
→ 或编辑 [config/config.yaml](config/config.yaml) 的 `tagging.predefined_tags`

#### 9. 修改质量评分权重
→ 编辑 `scripts/quality_scorer.py`  
→ 参考 [ARCHITECTURE.md](ARCHITECTURE.md) 的"质量评分算法"

#### 10. 处理其他 OCR 文件
→ 替换 `input/` 目录中的文件  
→ 运行 `python scripts/run_pipeline.py`

---

## 📂 项目结构速查

```
petDOC/
├── 📄 README.md                    # 项目概述
├── 📄 PROJECT_SUMMARY.md           # 完整总结
├── 📄 ARCHITECTURE.md              # 架构设计
├── 📄 MODULES.md                   # 模块 API
├── 📄 ACCEPTANCE.md                # 验收报告
│
├── scripts/                        # 核心脚本
│   ├── run_pipeline.py            # 🚀 主管道
│   ├── content_enhancer.py        # 优化 1: Content 清洗
│   ├── smart_chunker.py           # 优化 2: 长度控制
│   ├── section_aware_chunker.py   # 优化 3: 节边界
│   ├── quality_scorer.py          # 优化 4: 质量评分
│   ├── title_tag_extractor.py     # 优化 5: 标签提取
│   ├── subtopic_extractor.py      # 优化 6: 小标题
│   ├── parse_pages.py             # Phase 1: 页切分
│   ├── clean_ocr_text.py          # Phase 1: OCR 清理
│   ├── parse_structure.py         # Phase 1: 结构识别
│   ├── quick_preview.py           # 工具: 数据预览
│   └── legacy/                    # 备份: v1 脚本
│
├── config/
│   └── config.yaml                # ⚙️ 配置文件
│
├── input/                         # 输入 OCR 文件
│
├── output/
│   ├── chunks/
│   │   ├── rag_chunks.jsonl      # 🎯 最终数据 (2,111条)
│   │   └── report.txt             # 📊 质量报告
│   └── intermediate/              # 中间调试文件
│
└── .venv/                         # Python 虚拟环境
```

---

## 🔍 常见问题快速跳转

| 问题 | 查看文档 |
|------|----------|
| 如何安装依赖？ | [README.md](README.md) - 环境准备 |
| 数据质量如何？ | [output/chunks/report.txt](output/chunks/report.txt) |
| v1 vs v2 有什么改进？ | [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 核心指标 |
| 如何调整参数？ | [config/config.yaml](config/config.yaml) |
| 模块之间如何协作？ | [ARCHITECTURE.md](ARCHITECTURE.md) - 数据流程 |
| 某个模块的 API 是什么？ | [MODULES.md](MODULES.md) |
| 如何扩展功能？ | [ARCHITECTURE.md](ARCHITECTURE.md) - 扩展点 |

---

## 📞 技术支持

**项目位置**: `d:\petDOC`  
**主入口**: `python scripts/run_pipeline.py`  
**最终数据**: `output/chunks/rag_chunks.jsonl` (2,111 条)  

**问题反馈**: 查看各脚本的 `--help` 参数

---

## 📈 版本信息

| 项 | 值 |
|------|------|
| **当前版本** | v2 (正式版) |
| **完成日期** | 2026-04-01 |
| **数据量** | 2,111 条 |
| **质量分** | 平均 0.96 |
| **理想长度占比** | 75.5% |

---

## 🎓 推荐阅读顺序

### 初学者路径
1. [README.md](README.md) - 了解项目
2. [output/chunks/report.txt](output/chunks/report.txt) - 查看数据质量
3. 运行 `python scripts/quick_preview.py` - 查看样本数据
4. [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 深入理解

### 开发者路径
1. [ARCHITECTURE.md](ARCHITECTURE.md) - 理解架构
2. [MODULES.md](MODULES.md) - 查阅 API
3. [config/config.yaml](config/config.yaml) - 了解配置
4. 阅读源码 - 动手修改

### 管理者路径
1. [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 项目全貌
2. [ACCEPTANCE.md](ACCEPTANCE.md) - 验收结果
3. [output/chunks/report.txt](output/chunks/report.txt) - 数据指标

---

**文档索引版本**: 1.0  
**最后更新**: 2026-04-01  
**维护者**: petDOC Team
