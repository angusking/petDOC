#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR 噪声清理模块（Phase 1 - 步骤 2）

功能：
    对 PageParser 的输出进行深度清洗，去除 OCR 识别产生的噪声

清理目标：
    ✅ 页码装饰符：— 12 —、篇标题 — 等
    ✅ 噪声行：乱码行、过短行、无意义行
    ✅ 页眉页脚：包含页码的特殊格式行
    ✅ 特殊符号：连续特殊字符序列

处理流程：
    输入：pages.json（由 PageParser 生成）
           包含原始 OCR 文本和页码信息
    
    清理步骤：
        1. 移除页码装饰符（基于配置的正则）
        2. 移除噪声行（空行、超短行、模式匹配）
        3. 过滤页眉页脚
        4. 文本标准化
    
    输出：cleaned_pages.json
           每页包含清理后的文本和统计信息

配置文件：config/config.yaml
    包含清洁规则的正则模式、最小行长度等参数

使用方法：
    cleaner = OCRCleaner(config_file='config/config.yaml')
    cleaned = cleaner.clean(pages_data)
    cleaner.save('output/cleaned_pages.json')
    stats = cleaner.get_statistics()

作者: GitHub Copilot CLI
版本: 1.0
"""

import re
import json
from dataclasses import dataclass
from typing import List
from pathlib import Path


@dataclass
class CleanedPage:
    """
    清理后的页面对象
    
    属性：
        page_no: 页码
        cleaned_text: 清理后的页面文本
        char_count: 清理后的字符数
        removed_lines: 移除的行数
    """
    page_no: int          # 页码
    cleaned_text: str     # 清理后的文本
    char_count: int       # 清理后的字符数
    removed_lines: int    # 移除的行数


class OCRCleaner:
    """
    OCR 噪声清理器
    
    职责：
        从 PageParser 的输出中移除各种类型的 OCR 噪声
    
    特点：
        - 配置驱动：所有清洁规则来自 YAML 配置文件
        - 多层过滤：装饰符、噪声行、页眉页脚等
        - 统计完整：记录移除的行数，用于质量评估
    
    清洁规则：
        1. 页码装饰符：正则模式列表
        2. 噪声行：模式匹配 + 长度检查
        3. 页眉页脚：特殊格式识别
        4. 标准化：保留换行结构，移除多余空白
    """
    
    def __init__(self, config_file: str = 'config/config.yaml'):
        """
        初始化清理器
        
        参数：
            config_file: YAML 配置文件路径，包含清洁规则
        """
        self.config = self._load_config(config_file)
        self.cleaned_pages: List[CleanedPage] = []
    
    def _load_config(self, config_file: str) -> dict:
        """
        加载配置文件
        
        参数：
            config_file: YAML 配置文件路径
        
        返回：
            dict: 配置字典
        
        配置结构：
            ocr_cleaning:
              page_decorators: [...正则列表...]
              noise_patterns: [...正则列表...]
              min_line_length: 最小行长度
              ...
        """
        import yaml
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def clean(self, pages_data: List[dict]) -> List[CleanedPage]:
        """
        清理多个页面
        
        参数：
            pages_data: 页面数据列表（来自 PageParser 的 JSON 输出）
                       每个元素包含 page_no 和 raw_text
        
        返回：
            List[CleanedPage]: 清理后的页面列表
        
        说明：
            - 自动调用 _clean_single_page 逐个处理每一页
            - 结果存储在 self.cleaned_pages 中
        """
        print(f"🧹 开始清理 {len(pages_data)} 页...")
        
        for page in pages_data:
            cleaned_page = self._clean_single_page(page)
            self.cleaned_pages.append(cleaned_page)
        
        print(f"✅ 清理完成")
        return self.cleaned_pages
    
    def _clean_single_page(self, page: dict) -> CleanedPage:
        """
        清理单个页面
        
        流程：
            1. 提取原始文本和统计初始行数
            2. 依次应用各个清洁步骤
            3. 统计被移除的行数
            4. 返回 CleanedPage 对象
        
        参数：
            page: 页面数据字典（包含 page_no 和 raw_text）
        
        返回：
            CleanedPage: 清理后的页面对象
        """
        text = page['raw_text']
        original_lines = text.split('\n')
        removed_count = 0
        
        # 依次应用各个清洁步骤
        text = self._remove_page_decorators(text)
        text = self._remove_noise_lines(text)
        text = self._normalize_text(text)
        
        # 计算移除的行数
        cleaned_lines = text.split('\n')
        removed_count = len(original_lines) - len(cleaned_lines)
        
        return CleanedPage(
            page_no=page['page_no'],
            cleaned_text=text,
            char_count=len(text),
            removed_lines=removed_count
        )
    
    def _remove_page_decorators(self, text: str) -> str:
        """
        移除页码装饰符
        
        使用配置中定义的正则模式列表，逐个替换页码装饰
        
        参数：
            text: 输入文本
        
        返回：
            str: 移除装饰符后的文本
        
        说明：
            装饰符通常来自原始 PDF 的页眉页脚，格式包括：
            - — 12 —（页码在中间）
            - 篇标题 — 12 —（标题 + 页码）
            - 等等
        """
        decorators = self.config['ocr_cleaning']['page_decorators']
        
        for pattern in decorators:
            text = re.sub(pattern, '', text, flags=re.MULTILINE)
        
        return text
    
    def _remove_noise_lines(self, text: str) -> str:
        """
        移除噪声行
        
        应用多层过滤：
            1. 空行：完全跳过
            2. 过短行：低于配置的最小长度
            3. 模式匹配：符合噪声模式的行
            4. 页眉页脚：特殊识别逻辑
        
        参数：
            text: 输入文本
        
        返回：
            str: 移除噪声行后的文本
        """
        lines = text.split('\n')
        cleaned_lines = []
        
        # 从配置加载规则
        noise_patterns = self.config['ocr_cleaning']['noise_patterns']
        min_length = self.config['ocr_cleaning']['min_line_length']
        
        for line in lines:
            line = line.strip()
            
            # 跳过空行
            if not line:
                continue
            
            # 跳过符合噪声模式的行
            is_noise = False
            for pattern in noise_patterns:
                if re.match(pattern, line):
                    is_noise = True
                    break
            
            if is_noise:
                continue
            
            # 跳过过短的行
            if len(line) < min_length:
                continue
            
            # 检查是否为页眉页脚（包含特殊格式）
            if self._is_header_footer(line):
                continue
            
            # 保留该行
            cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def _is_header_footer(self, line: str) -> bool:
        """
        判断是否为页眉页脚
        
        识别特征：
            1. 包含 — 数字 — 格式的页码
            2. 包含"目 录"且行很短
        
        参数：
            line: 待检查的行
        
        返回：
            bool: True 表示是页眉页脚，应该移除
        """
        # 特征 1: — N — 格式（含特殊字符）
        if re.search(r'—\s*[#\$%&!@\d]+\s*—', line):
            return True
        
        # 特征 2: "目 录"且行很短（通常是目录页标记）
        if re.search(r'目\s*录', line) and len(line) < 10:
            return True
        
        return False
    
    def _normalize_text(self, text: str) -> str:
        """
        文本标准化
        
        目标：
            - 移除多余的空白
            - 保留原始的换行结构（对于保持段落结构很重要）
            - 统一行的缩进
        
        参数：
            text: 输入文本
        
        返回：
            str: 标准化后的文本
        
        说明：
            不要过度清理，以保留文本的原始结构和段落关系
        """
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # 去除每行的首尾空白
            line = line.strip()
            # 只保留非空的行
            if line:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def save(self, output_file: str) -> None:
        """
        保存清理后的页面为 JSON
        
        格式：
            [
              {
                "page_no": 1,
                "cleaned_text": "...",
                "char_count": 1200,
                "removed_lines": 5
              },
              ...
            ]
        
        参数：
            output_file: 输出 JSON 文件路径
        
        说明：
            - 自动创建输出目录
            - 使用 UTF-8 编码处理中文
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 转换为字典列表
        pages_data = [
            {
                'page_no': p.page_no,
                'cleaned_text': p.cleaned_text,
                'char_count': p.char_count,
                'removed_lines': p.removed_lines
            }
            for p in self.cleaned_pages
        ]
        
        # 写入 JSON 文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(pages_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 已保存到: {output_path}")
    
    def get_statistics(self) -> dict:
        """
        获取清理统计信息
        
        返回：
            dict: 包含以下指标的字典：
                - total_pages: 清理的总页数
                - total_removed_lines: 移除的总行数
                - avg_removed_per_page: 平均每页移除的行数
                - total_chars_after_clean: 清理后的总字符数
        
        说明：
            - 如果未进行清理，返回空字典
        """
        if not self.cleaned_pages:
            return {}
        
        total_removed = sum(p.removed_lines for p in self.cleaned_pages)
        total_chars = sum(p.char_count for p in self.cleaned_pages)
        
        return {
            'total_pages': len(self.cleaned_pages),
            'total_removed_lines': total_removed,
            'avg_removed_per_page': total_removed / len(self.cleaned_pages),
            'total_chars_after_clean': total_chars
        }


def main():
    """
    命令行主函数
    
    支持的参数：
        --input:  输入 JSON 文件路径（默认: output/intermediate/pages.json）
        --output: 输出 JSON 文件路径（默认: output/intermediate/cleaned_pages.json）
        --config: 配置文件路径（默认: config/config.yaml）
    
    示例：
        python scripts/clean_ocr_text.py --input output/pages.json
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='OCR 噪声清理')
    parser.add_argument('--input', default='output/intermediate/pages.json',
                        help='输入页面 JSON 文件')
    parser.add_argument('--output', default='output/intermediate/cleaned_pages.json',
                        help='输出清理后的 JSON 文件')
    parser.add_argument('--config', default='config/config.yaml',
                        help='配置文件路径')
    
    args = parser.parse_args()
    
    # 加载页面数据
    with open(args.input, 'r', encoding='utf-8') as f:
        pages_data = json.load(f)
    
    # 执行清理
    cleaner = OCRCleaner(args.config)
    cleaned_pages = cleaner.clean(pages_data)
    
    # 保存结果
    cleaner.save(args.output)
    
    # 显示统计信息
    stats = cleaner.get_statistics()
    print(f"\n📊 清理统计:")
    print(f"   处理页数: {stats['total_pages']}")
    print(f"   移除行数: {stats['total_removed_lines']}")
    print(f"   平均每页移除: {stats['avg_removed_per_page']:.1f} 行")
    print(f"   清理后总字符数: {stats['total_chars_after_clean']:,}")


if __name__ == '__main__':
    main()
