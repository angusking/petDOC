#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
结构识别模块（Phase 1 - 步骤 3）

功能：
    识别文档的层级结构（篇/章/节），并将清理后的页面组织成结构化的节对象

处理流程：
    输入：cleaned_pages.json（由 OCRCleaner 生成）
           包含清理后的页面文本
    
    识别步骤：
        1. 扫描每页的开头，识别标题行
        2. 识别三个层级的标题：
           - 篇级：例如"第一篇 犬类宠物"
           - 章级：例如"第一章 狗的习性"
           - 节级：例如"第一节 消化系统"
        3. 识别并标记目录页（含"目录"、高标题密度等）
        4. 构建文档树：按标题层级组织内容
    
    输出：structured_sections.json
           包含完整的层级标题信息和对应内容

标题识别规则：
    从配置文件 config.yaml 中的 structure_patterns 加载
    包括 part_pattern、chapter_pattern、section_pattern

目录页识别规则：
    - 包含"目录"关键词
    - 同页出现多个标题（高密度）
    - 包含点线（....）
    - 含括号页码密度高

使用方法：
    parser = StructureParser(config_file='config/config.yaml')
    sections = parser.parse(cleaned_pages_data)
    parser.save('output/structured_sections.json')
    stats = parser.get_statistics()

作者: GitHub Copilot CLI
版本: 1.0
"""

import re
import json
from dataclasses import dataclass, asdict
from typing import List, Optional
from pathlib import Path


@dataclass
class Section:
    """
    节级内容对象
    
    表示文档中的一个逻辑节单位，包含完整的层级信息和内容
    
    属性：
        part_title: 篇级标题，如"第一篇 犬类宠物"
        chapter_title: 章级标题，如"第一章 狗的习性"
        section_title: 节级标题，如"第一节 消化系统"
        page_start: 起始页码
        page_end: 结束页码
        content: 该节的完整文本内容（可能跨越多页）
        char_count: 内容的总字符数
        is_toc: 是否为目录页（应该被过滤掉）
    
    用途：
        - 作为 Phase 1 的最终输出
        - 传递给 Phase 2 的各个增强模块（内容清洗、质量评分等）
        - 支持层级查询和检索
    """
    part_title: str       # 篇级标题
    chapter_title: str    # 章级标题
    section_title: str    # 节级标题
    page_start: int       # 起始页码
    page_end: int         # 结束页码
    content: str          # 完整内容
    char_count: int       # 字符总数
    is_toc: bool = False  # 是否为目录页


class StructureParser:
    """
    文档结构解析器
    
    职责：
        识别文档的篇/章/节三层级结构，构建结构化的文档树
    
    特点：
        - 配置驱动：所有标题模式来自 YAML 配置
        - 智能过滤：自动识别和标记目录页
        - 完整保存：保留原始的层级信息
    
    工作原理：
        1. 第一遍扫描：识别每页的标题，标记目录页
        2. 第二遍扫描：构建完整的文档树，组织页面
        3. 最终过滤：移除目录页，输出有效的节
    """
    
    def __init__(self, config_file: str = 'config/config.yaml'):
        """
        初始化解析器
        
        参数：
            config_file: YAML 配置文件路径，包含标题识别模式
        """
        self.config = self._load_config(config_file)
        self.sections: List[Section] = []
        
        # 预编译三层级的标题正则
        # 这样可以避免每次匹配时重复编译，提高性能
        self.part_pattern = re.compile(
            self.config['structure_patterns']['part']
        )
        self.chapter_pattern = re.compile(
            self.config['structure_patterns']['chapter']
        )
        self.section_pattern = re.compile(
            self.config['structure_patterns']['section']
        )
    
    def _load_config(self, config_file: str) -> dict:
        """
        加载 YAML 配置文件
        
        参数：
            config_file: YAML 文件路径
        
        返回：
            dict: 配置字典
        
        配置结构：
            structure_patterns:
              part: 篇级标题正则
              chapter: 章级标题正则
              section: 节级标题正则
            toc_detection:
              keywords: 目录页关键词列表
              title_threshold: 同页标题数阈值
              dotted_line_pattern: 点线模式
        """
        import yaml
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def parse(self, pages_data: List[dict]) -> List[Section]:
        """
        解析文档结构
        
        工作流程：
            1. 第一遍：对每页识别标题，建立层级信息
            2. 第二遍：按层级组织页面，构建节对象
            3. 过滤：移除目录页
        
        参数：
            pages_data: 页面数据列表（来自 OCRCleaner 的输出）
                       每个元素包含 page_no 和 cleaned_text
        
        返回：
            List[Section]: 有效的节对象列表（不含目录页）
        
        说明：
            - 返回的节按照文档顺序排列
            - 目录页会自动识别和标记，但不包含在输出中
        """
        print(f"🏗️  开始结构解析...")
        
        # 第一遍：识别每页的标题信息
        pages_with_structure = self._identify_hierarchy(pages_data)
        
        # 第二遍：构建文档树
        self.sections = self._build_document_tree(pages_with_structure)
        
        # 过滤目录页
        self.sections = [s for s in self.sections if not s.is_toc]
        
        print(f"✅ 结构解析完成: 共 {len(self.sections)} 个有效section")
        return self.sections
    
    def _identify_hierarchy(self, pages_data: List[dict]) -> List[dict]:
        """
        识别每页的层级结构
        
        算法：
            1. 维护当前的篇/章/节标题状态
            2. 对每页的每行进行标题匹配
            3. 如果找到新标题，更新对应级别的状态
            4. 将识别的标题信息附加到页面数据
            5. 同时识别该页是否为目录页
        
        参数：
            pages_data: 页面数据列表
        
        返回：
            List[dict]: 每个页面都附加了结构信息：
                       - part_title, chapter_title, section_title
                       - is_toc
        
        说明：
            - 使用状态变量维护当前层级
            - 如果页面中未找到该级别的标题，继续使用前一页的值
            - 这样可以处理标题可能跨越多页的情况
        """
        # 状态变量：维护当前识别的标题（跨页保持）
        current_part = ""       # 当前篇标题
        current_chapter = ""    # 当前章标题
        current_section = ""    # 当前节标题
        
        for page in pages_data:
            text = page['cleaned_text']
            page_no = page['page_no']
            
            # 本页识别到的标题（可能为空）
            page_part = ""
            page_chapter = ""
            page_section = ""
            
            # 逐行扫描，查找标题
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                
                # 篇标题：只在行首匹配
                if self.part_pattern.match(line):
                    # 检查是否有实际内容（避免匹配模式本身）
                    if len(line) > 10:
                        page_part = line
                        current_part = line
                
                # 章标题：只在行首匹配
                elif self.chapter_pattern.match(line):
                    if len(line) > 10:
                        page_chapter = line
                        current_chapter = line
                
                # 节标题：只在行首匹配
                elif self.section_pattern.match(line):
                    if len(line) > 5:
                        page_section = line
                        current_section = line
            
            # 如果当前页未找到某级标题，使用前一页的值
            # 这样可以处理标题跨页的情况
            if not page_part:
                page_part = current_part
            if not page_chapter:
                page_chapter = current_chapter
            if not page_section:
                page_section = current_section
            
            # 判断是否为目录页
            is_toc = self._is_toc_page(text)
            
            # 将结构信息附加到页面数据
            page['part_title'] = page_part
            page['chapter_title'] = page_chapter
            page['section_title'] = page_section
            page['is_toc'] = is_toc
        
        return pages_data
    
    def _is_toc_page(self, text: str) -> bool:
        """
        判断一页是否为目录页
        
        使用多个规则的组合判断：
            规则1：包含配置中定义的目录关键词（如"目录"）
            规则2：同页出现多个标题（可能是目录列表）
            规则3：高密度的点线（省略号，常见于目录的页码连接线）
            规则4：高密度的括号页码（如 （123）、（!@#）等）
        
        参数：
            text: 页面文本
        
        返回：
            bool: True 表示是目录页，应该被过滤
        
        说明：
            只要满足任何一个规则，就判定为目录页
        """
        toc_config = self.config['toc_detection']
        
        # 规则 1: 包含目录关键词（最可靠）
        for keyword in toc_config['keywords']:
            if re.search(keyword, text):
                return True
        
        # 规则 2: 同一页出现多个不同级别的标题（可能是目录内容）
        title_count = 0
        title_count += len(self.part_pattern.findall(text))
        title_count += len(self.chapter_pattern.findall(text))
        title_count += len(self.section_pattern.findall(text))
        
        if title_count >= toc_config['title_threshold']:
            return True
        
        # 规则 3: 高密度的点线（目录页常用的页码连接线）
        dotted_pattern = toc_config['dotted_line_pattern']
        if len(re.findall(dotted_pattern, text)) >= 5:
            return True
        
        # 规则 4: 括号页码密度高（目录特有的格式）
        bracket_pages = re.findall(r'（\s*[!"\#\$%&\d]+\s*）', text)
        if len(bracket_pages) >= 8:
            return True
        
        return False
    
    def _build_document_tree(self, pages_with_structure: List[dict]) -> List[Section]:
        """
        构建文档树
        
        算法：
            1. 初始化当前节的状态
            2. 逐页遍历
            3. 当检测到新的节标题时，保存前一个节
            4. 累积本页的内容到当前节
            5. 文件末尾时，保存最后一个节
        
        参数：
            pages_with_structure: 包含结构信息的页面列表
        
        返回：
            List[Section]: 节对象列表
        
        说明：
            - 一个节可能由多个页组成
            - 节按照标题的变化而拆分
            - 目录页在这一步会被标记，但不过滤（过滤在 parse 方法中进行）
        """
        sections = []
        current_section_pages = []  # 当前节包含的页面
        current_part = ""           # 当前节的篇标题
        current_chapter = ""        # 当前节的章标题
        current_section = ""        # 当前节的节标题
        
        total_pages = len(pages_with_structure)
        toc_pages = sum(1 for p in pages_with_structure if p.get('is_toc', False))
        
        print(f"   构建文档树: 总页数={total_pages}, 目录页={toc_pages}")
        
        for i, page in enumerate(pages_with_structure):
            # 跳过目录页（在构建树时）
            if page.get('is_toc', False):
                continue
            
            new_section = False
            
            # 检测到新的节
            if page['section_title'] and page['section_title'] != current_section:
                new_section = True
                current_part = page['part_title']
                current_chapter = page['chapter_title']
                current_section = page['section_title']
            
            # 检测到新的章（但无新节时）
            elif page['chapter_title'] and page['chapter_title'] != current_chapter and not page['section_title']:
                new_section = True
                current_part = page['part_title']
                current_chapter = page['chapter_title']
                current_section = ""
            
            # 如果检测到新的节，保存前一个节
            if new_section and current_section_pages:
                section = self._create_section(
                    current_section_pages,
                    current_part,
                    current_chapter,
                    # 如果有节标题则用节，否则用章作为标题
                    current_section if current_section else current_chapter
                )
                if not section.is_toc:
                    sections.append(section)
                current_section_pages = []
            
            # 累积到当前节
            current_section_pages.append(page)
        
        # 保存最后一个节
        if current_section_pages:
            section = self._create_section(
                current_section_pages,
                current_part,
                current_chapter,
                current_section if current_section else current_chapter
            )
            if not section.is_toc:
                sections.append(section)
        
        print(f"   生成节数: {len(sections)}")
        
        return sections
    
    def _create_section(self, pages: List[dict], part: str, 
                       chapter: str, section: str) -> Section:
        """
        从页面列表创建一个节对象
        
        参数：
            pages: 属于该节的所有页面
            part: 篇标题
            chapter: 章标题
            section: 节标题（可能是节级或章级标题）
        
        返回：
            Section: 创建的节对象
        
        说明：
            - 合并所有页面的内容
            - 计算总字符数
            - 记录页码范围
        """
        # 合并所有非目录页的内容
        content_parts = [p['cleaned_text'] for p in pages if not p['is_toc']]
        content = '\n\n'.join(content_parts)
        
        # 判断该节是否含有任何目录页
        is_toc = any(p['is_toc'] for p in pages)
        
        return Section(
            part_title=part,
            chapter_title=chapter,
            section_title=section,
            page_start=pages[0]['page_no'],
            page_end=pages[-1]['page_no'],
            content=content,
            char_count=len(content),
            is_toc=is_toc
        )
    
    def save(self, output_file: str) -> None:
        """
        保存结构化节为 JSON
        
        格式：
            [
              {
                "part_title": "第一篇 ...",
                "chapter_title": "第一章 ...",
                "section_title": "第一节 ...",
                "page_start": 1,
                "page_end": 5,
                "content": "...",
                "char_count": 2500,
                "is_toc": false
              },
              ...
            ]
        
        参数：
            output_file: 输出 JSON 文件路径
        
        说明：
            - 使用 asdict 将数据类转换为字典
            - 使用 UTF-8 编码处理中文
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 转换为字典列表
        sections_data = [asdict(s) for s in self.sections]
        
        # 写入 JSON 文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(sections_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 已保存到: {output_path}")
    
    def get_statistics(self) -> dict:
        """
        获取结构解析的统计信息
        
        返回：
            dict: 包含以下指标的字典：
                - total_sections: 总节数
                - unique_parts: 唯一篇数
                - unique_chapters: 唯一章数
                - avg_chars_per_section: 平均每节字符数
                - min_chars: 最少字符数的节
                - max_chars: 最多字符数的节
        
        说明：
            - 如果未解析任何节，返回默认的零值字典
        """
        if not self.sections:
            return {
                'total_sections': 0,
                'unique_parts': 0,
                'unique_chapters': 0,
                'avg_chars_per_section': 0,
                'min_chars': 0,
                'max_chars': 0
            }
        
        # 统计唯一的篇和章
        parts = set(s.part_title for s in self.sections if s.part_title)
        chapters = set(s.chapter_title for s in self.sections if s.chapter_title)
        
        # 统计字符数
        char_counts = [s.char_count for s in self.sections]
        
        return {
            'total_sections': len(self.sections),
            'unique_parts': len(parts),
            'unique_chapters': len(chapters),
            'avg_chars_per_section': sum(char_counts) / len(self.sections),
            'min_chars': min(char_counts),
            'max_chars': max(char_counts)
        }


def main():
    """
    命令行主函数
    
    支持的参数：
        --input:  输入 JSON 文件路径（默认: output/intermediate/cleaned_pages.json）
        --output: 输出 JSON 文件路径（默认: output/intermediate/structured_sections.json）
        --config: 配置文件路径（默认: config/config.yaml）
    
    示例：
        python scripts/parse_structure.py --input output/cleaned_pages.json
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='文档结构解析')
    parser.add_argument('--input', default='output/intermediate/cleaned_pages.json',
                        help='输入清理后的页面 JSON')
    parser.add_argument('--output', default='output/intermediate/structured_sections.json',
                        help='输出结构化 JSON')
    parser.add_argument('--config', default='config/config.yaml',
                        help='配置文件')
    
    args = parser.parse_args()
    
    # 加载页面数据
    with open(args.input, 'r', encoding='utf-8') as f:
        pages_data = json.load(f)
    
    # 执行解析
    parser_obj = StructureParser(args.config)
    sections = parser_obj.parse(pages_data)
    
    # 保存结果
    parser_obj.save(args.output)
    
    # 显示统计信息
    stats = parser_obj.get_statistics()
    print(f"\n📊 结构统计:")
    print(f"   总节数: {stats['total_sections']}")
    print(f"   唯一篇数: {stats['unique_parts']}")
    print(f"   唯一章数: {stats['unique_chapters']}")
    print(f"   平均每节字符数: {stats['avg_chars_per_section']:.0f}")


if __name__ == '__main__':
    main()
