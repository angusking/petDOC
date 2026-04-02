#!/usr/bin/env python3
"""
Phase 1 测试运行脚本
快速测试页切分、清理和结构识别
"""

import sys
from pathlib import Path

# 添加 scripts 到路径
sys.path.insert(0, str(Path(__file__).parent))

from parse_pages import PageParser
from clean_ocr_text import OCRCleaner
from parse_structure import StructureParser


def run_phase1(input_file: str):
    """运行 Phase 1 全流程"""
    print("="*60)
    print("🚀 Phase 1: 页切分 + 清理 + 结构识别")
    print("="*60)
    
    # Task 1: 页切分
    print("\n[ Task 1: 页级切分 ]")
    page_parser = PageParser(input_file)
    pages = page_parser.parse()
    page_parser.save('output/intermediate/pages.json')
    
    stats1 = page_parser.get_statistics()
    print(f"   ✓ 页数: {stats1['total_pages']}")
    print(f"   ✓ 页码范围: {stats1['first_page']} ~ {stats1['last_page']}")
    
    # Task 2: 清理
    print("\n[ Task 2: OCR 噪声清理 ]")
    cleaner = OCRCleaner()
    
    # 转换为字典格式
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
    print(f"   ✓ 移除噪声行: {stats2['total_removed_lines']}")
    print(f"   ✓ 清理后字符数: {stats2['total_chars_after_clean']:,}")
    
    # Task 3: 结构识别
    print("\n[ Task 3: 结构识别 ]")
    
    # 转换为字典格式
    cleaned_data = [
        {
            'page_no': p.page_no,
            'cleaned_text': p.cleaned_text,
            'char_count': p.char_count
        }
        for p in cleaned_pages
    ]
    
    structure_parser = StructureParser()
    sections = structure_parser.parse(cleaned_data)
    structure_parser.save('output/intermediate/structured_sections.json')
    
    stats3 = structure_parser.get_statistics()
    print(f"   ✓ 有效节数: {stats3['total_sections']}")
    print(f"   ✓ 篇数: {stats3['unique_parts']}")
    print(f"   ✓ 章数: {stats3['unique_chapters']}")
    
    print("\n" + "="*60)
    print("✅ Phase 1 完成!")
    print("="*60)
    print(f"\n📁 中间文件已保存到 output/intermediate/:")
    print("   - pages.json")
    print("   - cleaned_pages.json")
    print("   - structured_sections.json")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Phase 1 测试')
    parser.add_argument('--input', required=True, help='输入 OCR 文件路径')
    
    args = parser.parse_args()
    
    run_phase1(args.input)
