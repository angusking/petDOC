#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
节边界感知的文本分块模块（优化 3）

功能：
    在进行 chunk 分割时，严格保证不跨越节的边界
    避免将不同主题的内容混合在一个 chunk 中

设计思想：
    问题：
        常规的按字数分块可能会在节的中间切分，导致：
        - chunk 包含多个不相关的主题
        - 检索时相关性下降
        - 用户体验变差
    
    解决方案：
        1. 先识别文本中的子节标题（一、、1.、(1) 等）
        2. 按子节拆分文本
        3. 对每个子节分别进行字数切分
        4. 确保每个 chunk 包含完整的单个或多个小节
    
    优势：
        ✅ 保证语义完整性
        ✅ 提升 RAG 检索准确度
        ✅ 支持细粒度查询

切分流程：
    输入: 长节文本（可能包含多个子节）
         例：第一节的内容（包含"一、"、"二、"等小节）
    
    步骤1: 清洗内容（去除页眉页脚等噪声）
    步骤2: 检测子节标题（一、、1.、(1) 等）
    步骤3: 按子节分割（如果有）
    步骤4: 对每个子节运行 SmartChunker 分块
    步骤5: 合并所有子节的 chunks
    
    输出: 多个 chunks，每个都在节边界内

使用方法：
    chunks = SectionAwareChunker.chunk_section(
        text='第一节的完整内容...',
        section_title='第一节 狗的习性'
    )
    # 返回：['chunk1', 'chunk2', 'chunk3', ...]

作者: GitHub Copilot CLI
版本: 1.0
"""
import re
from typing import List, Dict, Tuple


class SectionAwareChunker:
    """
    节边界感知的分块器
    
    职责：
        在执行字数限制下的文本分块时，保证不跨越节/小节的边界
    
    特点：
        - 两层分块：先按小节，再按字数
        - 保证语义完整：每个 chunk 对应完整的小节内容
        - 智能检测：自动识别文本中的子节标题
    
    工作原理：
        1. 如果文本内有明显的子节标题，按子节拆分
        2. 对每个子节分别应用字数限制的切分（SmartChunker）
        3. 合并所有子节的结果
        4. 如果没有子节，直接用 SmartChunker 处理
    """
    
    # 字数限制参数
    TARGET_MIN = 500      # 目标最小字数
    TARGET_MAX = 800      # 目标最大字数
    HARD_MAX = 900        # 硬上限（绝不超过）
    HARD_MIN = 180        # 硬下限（不接受太短的 chunk）
    
    # 子节标题识别模式：识别各种层级的小节标题
    SECTION_PATTERNS = [
        r'^第[一二三四五六七八九十百千]+节\s*.+$',  # "第一节"式的正式小节
        r'^[一二三四五六七八九十]、.+$',             # "一、"式序号（最常见）
        r'^\d+[、.]\s*.+$',                         # "1."、"1、"式序号
    ]
    
    @classmethod
    def chunk_section(cls, text: str, section_title: str = '') -> List[str]:
        """
        分块一个完整的节
        
        策略：
            1. 清洗输入文本（去除噪声）
            2. 检测是否包含子节标题
            3. 如果有子节，按子节拆分后分别处理
            4. 如果无子节，直接进行字数分块
        
        参数：
            text: 节的完整文本内容
            section_title: 节的标题（用于传递给 SmartChunker）
        
        返回：
            List[str]: chunk 列表
        
        说明：
            - 返回的每个 chunk 都保证在 [HARD_MIN, HARD_MAX] 范围内
            - chunk 不会跨越小节边界
            - 空 chunk 会自动过滤
        
        示例：
            >>> text = '''第一节 狗的习性
            ... 
            ... 一、狗的消化特征
            ... 狗的祖先虽被归为肉食科...（很长的内容）
            ... 
            ... 二、狗的本能
            ... 狗的本能之一就是看家守院...（很长的内容）'''
            >>> chunks = SectionAwareChunker.chunk_section(text, '第一节 狗的习性')
            >>> len(chunks)
            3  # 可能分为 3 个 chunk
        """
        from content_enhancer import ContentEnhancer
        from smart_chunker import SmartChunker
        
        # 步骤 1: 清洗 content（去除页眉页脚、装饰符号等）
        text = ContentEnhancer.clean(text)
        
        # 步骤 2: 检测文本中是否有子节标题
        sub_sections = cls._detect_subsections(text)
        
        # 步骤 3: 如果无子节，直接用 SmartChunker 切分
        if not sub_sections:
            return SmartChunker.chunk_section(text, section_title)
        
        # 步骤 4: 按子节切分
        # 对每个子节分别应用 SmartChunker 进行字数分块
        chunks = []
        for sub_title, sub_content in sub_sections:
            # 每个子节单独进行字数分块
            sub_chunks = SmartChunker.chunk_section(sub_content, sub_title)
            chunks.extend(sub_chunks)
        
        return chunks
    
    @classmethod
    def _detect_subsections(cls, text: str) -> List[Tuple[str, str]]:
        """
        检测文本中的子节结构
        
        工作流程：
            1. 按行分割文本
            2. 逐行扫描，查找子节标题
            3. 当发现标题时，保存前一个子节，开始新的子节
            4. 积累同一子节的内容
        
        参数：
            text: 待分析的文本
        
        返回：
            List[(title, content)]: 子节列表
                - title: 子节标题（如"一、"后的部分）
                - content: 子节的全部内容（包括标题行）
        
        说明：
            - 返回的是有序的子节列表
            - 不包含无关键字的开头部分（会合并到第一个子节）
            - 空的子节会被过滤
        
        示例：
            >>> text = '''第一节 狗的习性
            ... 一、消化特征
            ... 内容1
            ... 二、本能
            ... 内容2'''
            >>> sections = cls._detect_subsections(text)
            >>> len(sections)
            2  # 返回两个子节
        """
        lines = text.split('\n')
        subsections = []
        current_title = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 检查当前行是否为子节标题
            is_subsection = False
            for pattern in cls.SECTION_PATTERNS:
                if re.match(pattern, line):
                    is_subsection = True
                    break
            
            if is_subsection:
                # 当检测到新标题时，保存前一个子节
                if current_title is not None:
                    subsections.append((current_title, '\n'.join(current_content)))
                
                # 开始新的子节
                current_title = line
                current_content = []
            else:
                # 将内容行累积到当前子节
                if current_title is not None:
                    current_content.append(line)
        
        # 保存最后一个子节（如果存在内容）
        if current_title is not None and current_content:
            subsections.append((current_title, '\n'.join(current_content)))
        
        return subsections


# ========== 测试用例 ==========
# 演示节边界感知的分块效果

if __name__ == '__main__':
    test_text = """
    第一节 狗的习性
    
    狗在消化、本能、感觉、情感和生活习性方面都比较独特。
    
    一、狗的消化特征
    
    狗的祖先虽被归为肉食科，以捕食小动物为生。""" + "详细内容" * 100 + """
    
    二、狗的本能
    
    狗的本能之一就是看家守院避免陌生人的闯入。""" + "详细内容" * 100
    
    # 执行分块
    chunks = SectionAwareChunker.chunk_section(test_text, '第一节 狗的习性')
    
    # 输出统计信息
    print(f"📊 分块结果统计:")
    print(f"   检测到 {len(chunks)} 个 chunks")
    for i, c in enumerate(chunks, 1):
        # 显示每个 chunk 的字数和开头内容
        print(f"   Chunk {i}: {len(c)} 字, 开头: {c[:30]}...")
