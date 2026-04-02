# petDOC - 宠物知识 RAG 数据预处理管道

[![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)]()
[![Version](https://img.shields.io/badge/Version-v1.0-blue)]()
[![Quality](https://img.shields.io/badge/Quality-96.4%25%20High-success)]()

## 🎯 项目简介
将 OCR 识别后的宠物知识书籍文本转换为高质量 RAG 向量检索数据（JSONL 格式），支撑宠物知识问答系统。

**已完成验收**: ✅ **2,255 条高质量 chunk**，平均质量分 0.97

## 快速开始

### 1. 环境准备
```bash
# 激活虚拟环境
.venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt
```

### 2. 准备输入文件
将 OCR 识别后的 `.txt` 文件放入 `input/` 目录。

### 3. 运行管道
```bash
python scripts/run_pipeline.py --input input/your_file.txt
```

### 4. 查看输出
- **最终数据**：`output/chunks/rag_chunks.jsonl`
- **中间产物**：`output/intermediate/`
- **质量报告**：`output/reports/`

## 处理流程
1. 页级切分（识别 `≦ N ≧` 标记）
2. OCR 噪声清理
3. 结构识别（篇/章/节）
4. 目录页过滤
5. 正文归并
6. chunk 切片（400~800 字）
7. 标签生成
8. 质量评分
9. JSONL 输出

## 配置
编辑 `config/config.yaml` 调整：
- chunk 长度参数
- 质量分阈值
- 标签词库
- 清理规则

## 输出格式
```json
{
  "doc_id": "pet_book_001",
  "source": "宠物疾病现代诊断与治疗操作技术实用手册",
  "page_start": 35,
  "page_end": 36,
  "part_title": "第一篇 宠物的生活习性与饲养繁育技术",
  "chapter_title": "第一章 犬类宠物的饲养繁育",
  "section_title": "第一节 狗的习性",
  "chunk_id": "pet_book_001_p0035_c0001",
  "chunk_type": "section_content",
  "content": "...",
  "char_count": 428,
  "tags": ["犬", "习性", "基础养护"],
  "quality_score": 0.92
}
```

## 阶段验收标准
- ✅ **第一阶段**：结构跑通（页切分、噪声清理、结构识别）
- ✅ **第二阶段**：知识块可用（JSONL 输出、元数据完整）
- ✅ **第三阶段**：可用于 RAG（抽样检查、适合 embedding）

## 技术约束
- 规则优先，不引入复杂模型
- 单书处理，不追求通用性
- 保留中间产物便于调试
- 最小化依赖

## 后续集成
输出的 JSONL 可直接用于：
- FAISS 向量索引构建
- 向量数据库导入
- 与 weight_analysis 等 tool 融合
