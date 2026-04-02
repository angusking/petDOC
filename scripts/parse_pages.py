#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
页级解析模块（Phase 1 - 步骤 1）

功能：
    将原始 OCR 文本按照页码标记（≦ N ≧）切分成单个页面对象

处理流程：
    输入：OCR 识别的原始文本文件
           包含特殊的页码标记：≦ 1 ≧、≦ 2 ≧、≦ 3 ≧ ...
    
    处理：1. 逐行扫描文本
          2. 查找页码标记（≦ N ≧）
          3. 从一个标记到下一个标记为一页的内容
          4. 创建 PageObject 对象
    
    输出：页对象列表，每个包含：
           - page_no: 页码
           - raw_text: 页面的原始文本
           - char_count: 字符数统计
           - line_count: 行数统计

页码标记格式：
    ≦ 1 ≧   （页码 1）
    ≦ 2 ≧   （页码 2）
    ≦ 100 ≧ （页码 100）
    
    注意：使用的是特殊字符 ≦ (U+226E) 和 ≧ (U+2270)，
    而不是普通的 < 和 >

使用方法：
    parser = PageParser(input_file='input/ocr_text.txt')
    pages = parser.parse()
    parser.save(output_file='output/pages.json')
    stats = parser.get_statistics()
    print(f"总页数: {stats['total_pages']}")

作者: GitHub Copilot CLI
版本: 1.0
"""

import re
from dataclasses import dataclass
from typing import List
from pathlib import Path


@dataclass
class PageObject:
    """
    页面对象数据类
    
    用于表示 OCR 处理后的单个页面的元数据和内容
    
    属性：
        page_no: 页码（从文本中的标记提取）
        raw_text: 页面的完整原始文本（未经清洗）
        char_count: 页面的总字符数
        line_count: 页面的总行数
    
    用途：
        - 作为 Phase 1 的输出格式
        - 传递给后续的 OCRCleaner 进行清洗
        - 用于统计分析（字符数、行数等）
    """
    page_no: int          # 页码
    raw_text: str         # 原始文本
    char_count: int       # 字符计数
    line_count: int       # 行数计数


class PageParser:
    """
    页级解析器
    
    职责：
        将原始 OCR 文本切分成按页组织的 PageObject 对象
    
    特点：
        - 基于页码标记的精确切分
        - 完整保留原始文本（后续清洗由 OCRCleaner 负责）
        - 支持统计分析
    
    工作流程：
        1. 读取输入文件
        2. 查找所有页码标记
        3. 按标记位置切分文本
        4. 创建 PageObject 对象
        5. 可选：保存为 JSON 或输出统计
    """
    
    # 页码标记正则表达式
    # 匹配格式：≦ N ≧（其中 N 是数字，可能有多位）
    # 使用 re.MULTILINE 确保 ^ 匹配行首
    PAGE_MARKER_PATTERN = re.compile(r'^≦\s*(\d+)\s*≧\s*$', re.MULTILINE)
    
    def __init__(self, input_file: str):
        """
        初始化解析器
        
        参数：
            input_file: 输入文本文件路径
        """
        self.input_file = Path(input_file)
        self.pages: List[PageObject] = []
    
    def parse(self) -> List[PageObject]:
        """
        解析输入文件，切分成页对象
        
        工作流程：
            1. 打开并读取输入文件（UTF-8 编码）
            2. 调用 _split_by_page_marker 进行切分
            3. 存储页对象到 self.pages
            4. 输出处理日志
        
        返回：
            List[PageObject]: 页对象列表
        
        异常：
            ValueError: 如果文件中未找到任何页码标记
        """
        print(f"📖 开始解析文件: {self.input_file.name}")
        
        # 读取文件（使用 UTF-8 编码处理中文）
        with open(self.input_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 切分页面
        self.pages = self._split_by_page_marker(content)
        
        print(f"✅ 解析完成: 共 {len(self.pages)} 页")
        return self.pages
    
    def _split_by_page_marker(self, content: str) -> List[PageObject]:
        """
        按页码标记切分文本
        
        算法：
            1. 使用正则查找所有页码标记的位置
            2. 对每个页码标记：
               a. 提取页码（匹配组 1）
               b. 确定页面内容的起止位置
               c. 提取文本并创建 PageObject
        
        参数：
            content: 完整的原始文本内容
        
        返回：
            List[PageObject]: 页对象列表
        
        异常：
            ValueError: 如果未找到任何页码标记
        
        说明：
            - 页面内容从标记的结束位置开始
            - 如果不是最后一个标记，则延伸到下一个标记的开始
            - 最后一个标记的内容延伸到文件末尾
        """
        pages = []
        
        # 查找所有页码标记的位置和内容
        matches = list(self.PAGE_MARKER_PATTERN.finditer(content))
        
        if not matches:
            raise ValueError("❌ 未找到任何页码标记 ≦ N ≧")
        
        # 按顺序处理每个页码标记
        for i, match in enumerate(matches):
            # 从正则匹配中提取页码
            page_no = int(match.group(1))
            
            # 页面内容从标记的结束位置开始
            start_pos = match.end()
            
            # 确定页面内容的结束位置
            if i < len(matches) - 1:
                # 不是最后一个标记，内容延伸到下一个标记的开始
                end_pos = matches[i + 1].start()
            else:
                # 是最后一个标记，内容延伸到文件末尾
                end_pos = len(content)
            
            # 提取该页的文本并进行基本清洁（strip 首尾空白）
            page_text = content[start_pos:end_pos].strip()
            
            # 创建 PageObject
            page_obj = PageObject(
                page_no=page_no,
                raw_text=page_text,
                char_count=len(page_text),
                line_count=len(page_text.split('\n'))
            )
            
            pages.append(page_obj)
        
        return pages
    
    def save(self, output_file: str) -> None:
        """
        保存页对象为 JSON 格式
        
        格式：
            [
              {
                "page_no": 1,
                "raw_text": "...",
                "char_count": 1234,
                "line_count": 45
              },
              ...
            ]
        
        参数：
            output_file: 输出 JSON 文件的路径
        
        说明：
            - 自动创建输出目录（如果不存在）
            - 使用 ensure_ascii=False 正确保存中文
            - 使用 indent=2 进行格式化输出
        """
        import json
        
        output_path = Path(output_file)
        # 自动创建输出目录
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 将 PageObject 转换为字典
        pages_data = [
            {
                'page_no': p.page_no,
                'raw_text': p.raw_text,
                'char_count': p.char_count,
                'line_count': p.line_count
            }
            for p in self.pages
        ]
        
        # 写入 JSON 文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(pages_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 已保存到: {output_path}")
    
    def get_statistics(self) -> dict:
        """
        获取页级统计信息
        
        返回：
            dict: 包含以下统计指标的字典：
                - total_pages: 总页数
                - total_chars: 全文总字符数
                - avg_chars_per_page: 平均每页字符数
                - min_chars: 最少字符数的页面
                - max_chars: 最多字符数的页面
                - first_page: 首页页码
                - last_page: 末页页码
        
        说明：
            - 如果未解析任何页面，返回空字典
            - 统计基于 char_count，不包括页码标记
        """
        if not self.pages:
            return {}
        
        # 收集所有页的字符数
        char_counts = [p.char_count for p in self.pages]
        
        return {
            'total_pages': len(self.pages),
            'total_chars': sum(char_counts),
            'avg_chars_per_page': sum(char_counts) / len(self.pages),
            'min_chars': min(char_counts),
            'max_chars': max(char_counts),
            'first_page': self.pages[0].page_no,
            'last_page': self.pages[-1].page_no
        }


def main():
    """
    命令行主函数
    
    支持的参数：
        --input:  输入 OCR 文本文件路径（必需）
        --output: 输出 JSON 文件路径（默认: output/intermediate/pages.json）
    
    示例：
        python scripts/parse_pages.py --input input/ocr.txt --output output/pages.json
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='OCR 文本页级切分')
    parser.add_argument('--input', required=True, help='输入 OCR 文本文件路径')
    parser.add_argument('--output', default='output/intermediate/pages.json', 
                        help='输出 JSON 文件路径')
    
    args = parser.parse_args()
    
    # 解析页面
    page_parser = PageParser(args.input)
    pages = page_parser.parse()
    
    # 保存结果
    page_parser.save(args.output)
    
    # 显示统计信息
    stats = page_parser.get_statistics()
    print(f"\n📊 统计信息:")
    print(f"   总页数: {stats['total_pages']}")
    print(f"   总字符数: {stats['total_chars']:,}")
    print(f"   平均每页字符数: {stats['avg_chars_per_page']:.0f}")
    print(f"   页码范围: {stats['first_page']} ~ {stats['last_page']}")


if __name__ == '__main__':
    main()
