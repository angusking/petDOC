#!/usr/bin/env python3
"""
Task 9: JSONL 输出模块
生成最终的 JSONL 格式数据
"""

import json
from typing import List
from pathlib import Path


class JSONLWriter:
    """JSONL 写入器"""
    
    def __init__(self, config_file: str = 'config/config.yaml'):
        self.config = self._load_config(config_file)
        self.min_quality = self.config['quality_scoring']['min_threshold']
    
    def _load_config(self, config_file: str) -> dict:
        """加载配置"""
        import yaml
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def write(self, chunks_data: List[dict], output_file: str,
              filter_low_quality: bool = True) -> None:
        """
        写入 JSONL 文件
        
        Args:
            chunks_data: chunk 数据列表
            output_file: 输出文件路径
            filter_low_quality: 是否过滤低质量 chunk
        """
        print(f"📝 开始生成 JSONL...")
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 过滤低质量
        if filter_low_quality:
            original_count = len(chunks_data)
            chunks_data = [c for c in chunks_data 
                          if c['quality_score'] >= self.min_quality]
            filtered_count = original_count - len(chunks_data)
            print(f"   过滤低质量 chunk: {filtered_count} 个 (质量分 < {self.min_quality})")
        
        # 写入 JSONL
        with open(output_path, 'w', encoding='utf-8') as f:
            for chunk in chunks_data:
                # 格式化为标准格式
                formatted_chunk = self._format_chunk(chunk)
                f.write(json.dumps(formatted_chunk, ensure_ascii=False) + '\n')
        
        print(f"✅ JSONL 生成完成: {len(chunks_data)} 条记录")
        print(f"💾 已保存到: {output_path}")
        
        # 生成报告
        self._generate_report(chunks_data, output_path.parent / 'report.txt')
    
    def _format_chunk(self, chunk: dict) -> dict:
        """格式化 chunk 为标准输出格式"""
        return {
            'doc_id': chunk['doc_id'],
            'source': chunk['source'],
            'chunk_id': chunk['chunk_id'],
            'chunk_type': chunk['chunk_type'],
            'content': chunk['content'],
            'char_count': chunk['char_count'],
            'page_start': chunk['page_start'],
            'page_end': chunk['page_end'],
            'part_title': chunk['part_title'],
            'chapter_title': chunk['chapter_title'],
            'section_title': chunk['section_title'],
            'tags': chunk['tags'],
            'quality_score': round(chunk['quality_score'], 2)
        }
    
    def _generate_report(self, chunks_data: List[dict], report_file: Path) -> None:
        """生成统计报告"""
        char_counts = [c['char_count'] for c in chunks_data]
        quality_scores = [c['quality_score'] for c in chunks_data]
        
        report = f"""
================================================================================
                         RAG Chunks 数据报告
================================================================================

📊 基本统计
────────────────────────────────────────────────────────────────────────────
  总 chunk 数: {len(chunks_data)}
  总字符数:    {sum(char_counts):,}
  平均长度:    {sum(char_counts)/len(chunks_data):.0f} 字/chunk
  
📏 长度分布
────────────────────────────────────────────────────────────────────────────
  最短: {min(char_counts)} 字
  最长: {max(char_counts)} 字
  
  < 400 字:      {sum(1 for c in char_counts if c < 400):4d} ({sum(1 for c in char_counts if c < 400)/len(char_counts)*100:5.1f}%)
  400-600 字:    {sum(1 for c in char_counts if 400 <= c < 600):4d} ({sum(1 for c in char_counts if 400 <= c < 600)/len(char_counts)*100:5.1f}%) ⭐ 理想
  600-800 字:    {sum(1 for c in char_counts if 600 <= c < 800):4d} ({sum(1 for c in char_counts if 600 <= c < 800)/len(char_counts)*100:5.1f}%) ⭐ 理想
  800-1200 字:   {sum(1 for c in char_counts if 800 <= c <= 1200):4d} ({sum(1 for c in char_counts if 800 <= c <= 1200)/len(char_counts)*100:5.1f}%) ✅ 可接受
  > 1200 字:     {sum(1 for c in char_counts if c > 1200):4d} ({sum(1 for c in char_counts if c > 1200)/len(char_counts)*100:5.1f}%)

⭐ 质量评分
────────────────────────────────────────────────────────────────────────────
  平均质量分: {sum(quality_scores)/len(quality_scores):.2f}
  
  0.9-1.0 (优秀):  {sum(1 for q in quality_scores if q >= 0.9):4d} ({sum(1 for q in quality_scores if q >= 0.9)/len(quality_scores)*100:5.1f}%)
  0.7-0.9 (良好):  {sum(1 for q in quality_scores if 0.7 <= q < 0.9):4d} ({sum(1 for q in quality_scores if 0.7 <= q < 0.9)/len(quality_scores)*100:5.1f}%)
  0.5-0.7 (及格):  {sum(1 for q in quality_scores if 0.5 <= q < 0.7):4d} ({sum(1 for q in quality_scores if 0.5 <= q < 0.7)/len(quality_scores)*100:5.1f}%)
  < 0.5 (不合格): {sum(1 for q in quality_scores if q < 0.5):4d} ({sum(1 for q in quality_scores if q < 0.5)/len(quality_scores)*100:5.1f}%)

🏷️  标签统计
────────────────────────────────────────────────────────────────────────────
  有标签 chunk: {sum(1 for c in chunks_data if c['tags'])}/{len(chunks_data)}
  平均标签数:   {sum(len(c['tags']) for c in chunks_data)/len(chunks_data):.1f}

📌 热门标签 TOP 10:
"""
        # 统计标签频率
        tag_freq = {}
        for chunk in chunks_data:
            for tag in chunk['tags']:
                tag_freq[tag] = tag_freq.get(tag, 0) + 1
        
        top_tags = sorted(tag_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        for i, (tag, count) in enumerate(top_tags, 1):
            report += f"  {i:2d}. {tag:8s} - {count:4d} 次 ({count/len(chunks_data)*100:5.1f}%)\n"
        
        report += f"""
📁 数据结构
────────────────────────────────────────────────────────────────────────────
  篇数: {len(set(c['part_title'] for c in chunks_data if c['part_title']))}
  章数: {len(set(c['chapter_title'] for c in chunks_data if c['chapter_title']))}
  节数: {len(set(c['section_title'] for c in chunks_data if c['section_title']))}

✅ 验收标准
────────────────────────────────────────────────────────────────────────────
  ✅ 总 chunk 数 ≥ 800:                    {'✅ PASS' if len(chunks_data) >= 800 else '❌ FAIL'}
  ✅ 理想长度占比 ≥ 40%:                    {'✅ PASS' if sum(1 for c in char_counts if 400 <= c <= 800)/len(char_counts) >= 0.4 else '❌ FAIL'}
  ✅ 高质量 chunk (≥0.7) 占比 ≥ 80%:       {'✅ PASS' if sum(1 for q in quality_scores if q >= 0.7)/len(quality_scores) >= 0.8 else '❌ FAIL'}
  ✅ 有标签 chunk 占比 ≥ 70%:               {'✅ PASS' if sum(1 for c in chunks_data if c['tags'])/len(chunks_data) >= 0.7 else '❌ FAIL'}

================================================================================
生成时间: {Path(report_file).stat().st_mtime if report_file.exists() else 'N/A'}
================================================================================
"""
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"📊 报告已生成: {report_file}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='JSONL 输出')
    parser.add_argument('--input', default='output/intermediate/enriched_chunks.json',
                        help='输入带元数据的 chunks JSON')
    parser.add_argument('--output', default='output/chunks/rag_chunks.jsonl',
                        help='输出 JSONL 文件')
    parser.add_argument('--config', default='config/config.yaml',
                        help='配置文件')
    parser.add_argument('--no-filter', action='store_true',
                        help='不过滤低质量 chunk')
    
    args = parser.parse_args()
    
    # 加载 chunks
    with open(args.input, 'r', encoding='utf-8') as f:
        chunks_data = json.load(f)
    
    # 写入 JSONL
    writer = JSONLWriter(args.config)
    writer.write(chunks_data, args.output, filter_low_quality=not args.no_filter)


if __name__ == '__main__':
    main()
