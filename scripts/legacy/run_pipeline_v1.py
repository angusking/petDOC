#!/usr/bin/env python3
"""
完整 RAG 数据处理管道
一键运行所有任务
"""

import sys
from pathlib import Path

# 添加 scripts 到路径
sys.path.insert(0, str(Path(__file__).parent))

from parse_pages import PageParser
from clean_ocr_text import OCRCleaner
from parse_structure import StructureParser
from build_chunks import ChunkBuilder
from generate_metadata import MetadataGenerator
from output_jsonl import JSONLWriter


class Pipeline:
    """RAG 处理管道"""
    
    def __init__(self, config_file: str = 'config/config.yaml'):
        self.config_file = config_file
    
    def run(self, input_file: str, output_jsonl: str = None):
        """
        运行完整管道
        
        Args:
            input_file: 输入 OCR 文件路径
            output_jsonl: 输出 JSONL 文件路径（可选）
        """
        if output_jsonl is None:
            output_jsonl = 'output/chunks/rag_chunks.jsonl'
        
        print("="*80)
        print("🚀 RAG 数据处理管道启动")
        print("="*80)
        
        # Task 1: 页级切分
        print("\n" + "─"*80)
        print("[ Task 1/9: 页级切分 ]")
        print("─"*80)
        page_parser = PageParser(input_file)
        pages = page_parser.parse()
        page_parser.save('output/intermediate/pages.json')
        
        stats1 = page_parser.get_statistics()
        print(f"   ✓ 解析页数: {stats1['total_pages']}")
        
        # Task 2: OCR 清理
        print("\n" + "─"*80)
        print("[ Task 2/9: OCR 噪声清理 ]")
        print("─"*80)
        cleaner = OCRCleaner(self.config_file)
        
        pages_data = [
            {
                'page_no': p.page_no,
                'raw_text': p.raw_text,
                'char_count': p.char_count,
                'line_count': p.line_count
            }
            for p in pages
        ]
        
        cleaned_pages = cleaner.clean(pages_data)
        cleaner.save('output/intermediate/cleaned_pages.json')
        
        stats2 = cleaner.get_statistics()
        print(f"   ✓ 清理后字符数: {stats2['total_chars_after_clean']:,}")
        
        # Task 3: 结构识别
        print("\n" + "─"*80)
        print("[ Task 3/9: 结构识别（篇/章/节） ]")
        print("─"*80)
        
        cleaned_data = [
            {
                'page_no': p.page_no,
                'cleaned_text': p.cleaned_text,
                'char_count': p.char_count
            }
            for p in cleaned_pages
        ]
        
        structure_parser = StructureParser(self.config_file)
        sections = structure_parser.parse(cleaned_data)
        structure_parser.save('output/intermediate/structured_sections.json')
        
        stats3 = structure_parser.get_statistics()
        print(f"   ✓ 识别 section: {stats3['total_sections']}")
        print(f"   ✓ 识别篇: {stats3['unique_parts']}")
        print(f"   ✓ 识别章: {stats3['unique_chapters']}")
        
        # Task 6: Chunk 切片
        print("\n" + "─"*80)
        print("[ Task 6/9: Chunk 智能切片 ]")
        print("─"*80)
        
        sections_data = [
            {
                'content': s.content,
                'char_count': s.char_count,
                'page_start': s.page_start,
                'page_end': s.page_end,
                'part_title': s.part_title,
                'chapter_title': s.chapter_title,
                'section_title': s.section_title
            }
            for s in sections
        ]
        
        chunk_builder = ChunkBuilder(self.config_file)
        chunks = chunk_builder.build(sections_data)
        chunk_builder.save('output/intermediate/chunks.json')
        
        stats4 = chunk_builder.get_statistics()
        print(f"   ✓ 生成 chunk: {stats4['total_chunks']}")
        print(f"   ✓ 平均长度: {stats4['avg_chars']:.0f} 字")
        
        # Task 7-8: 元数据生成
        print("\n" + "─"*80)
        print("[ Task 7-8/9: 标签生成 + 质量评分 ]")
        print("─"*80)
        
        chunks_data = [
            {
                'doc_id': c.doc_id,
                'source': c.source,
                'chunk_id': c.chunk_id,
                'chunk_type': c.chunk_type,
                'content': c.content,
                'char_count': c.char_count,
                'page_start': c.page_start,
                'page_end': c.page_end,
                'part_title': c.part_title,
                'chapter_title': c.chapter_title,
                'section_title': c.section_title
            }
            for c in chunks
        ]
        
        metadata_gen = MetadataGenerator(self.config_file)
        enriched_chunks = metadata_gen.enrich(chunks_data)
        metadata_gen.save(enriched_chunks, 'output/intermediate/enriched_chunks.json')
        
        # Task 9: JSONL 输出
        print("\n" + "─"*80)
        print("[ Task 9/9: JSONL 输出 ]")
        print("─"*80)
        
        jsonl_writer = JSONLWriter(self.config_file)
        jsonl_writer.write(enriched_chunks, output_jsonl, filter_low_quality=True)
        
        # 完成
        print("\n" + "="*80)
        print("✅ RAG 数据处理管道完成！")
        print("="*80)
        print(f"\n📁 输出文件:")
        print(f"   🎯 最终数据: {output_jsonl}")
        print(f"   📊 质量报告: output/chunks/report.txt")
        print(f"\n📂 中间文件: output/intermediate/")
        print(f"   - pages.json (原始页)")
        print(f"   - cleaned_pages.json (清理后)")
        print(f"   - structured_sections.json (结构化)")
        print(f"   - chunks.json (切片后)")
        print(f"   - enriched_chunks.json (带元数据)")
        print("\n" + "="*80)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='RAG 数据处理管道 - 完整流程',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run_pipeline.py --input input/pet_book.txt
  python run_pipeline.py --input input/pet_book.txt --output my_output.jsonl
        """
    )
    
    parser.add_argument('--input', required=True, 
                        help='输入 OCR 文本文件路径')
    parser.add_argument('--output', default='output/chunks/rag_chunks.jsonl',
                        help='输出 JSONL 文件路径')
    parser.add_argument('--config', default='config/config.yaml',
                        help='配置文件路径')
    
    args = parser.parse_args()
    
    # 运行管道
    pipeline = Pipeline(args.config)
    pipeline.run(args.input, args.output)


if __name__ == '__main__':
    main()
