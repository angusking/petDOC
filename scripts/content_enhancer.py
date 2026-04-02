#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
内容增强清洗模块（优化 1）

功能：
    在 chunk 输出前进行深度内容清洗，去除 OCR 噪声和装饰符号
    
清洗目标：
    ✅ 页眉页脚（如：— 12 —、篇标题 — ) —）
    ✅ 连续特殊符号（如：!!!!!!、⋯⋯⋯⋯）
    ✅ 纯装饰线（如：-----、*****）
    ✅ 乱码行（如：纯大写字母、控制字符）
    
使用方法：
    cleaned = ContentEnhancer.clean(raw_content)

作者: GitHub Copilot CLI
版本: 1.0
"""
import re


class ContentEnhancer:
    """
    Chunk 输出前的 content 增强清洗器
    
    职责：
        清理 OCR 识别产生的页眉页脚、装饰符号、乱码等噪声
    
    特点：
        - 静态类，无需实例化
        - 基于正则表达式规则
        - 保留正文完整性
    """
    
    # 页眉页脚模式（最终加强版）
    # OCR 识别的页眉页脚通常包含页码和标题装饰
    HEADER_FOOTER_PATTERNS = [
        r'^—\s*\d+\s*—.*$',                     # — 12 — 篇标题
        r'^.*—\s*\d+\s*—$',                     # 篇标题 — 12 —
        r'^.*—\s*[)\]\}]\s*—$',                 # xxx — ) —, xxx — ] —
        r'^第[一二三四五六七八九十百千]+篇.*—.*—$',  # 篇标题 — xx —
        r'^.*—\s*!\s*\+\s*—$',                   # xxx — ! + —
        r'^.*—\s*\d+\s*\+\s*—$',                 # xxx — 12 + —
        r'^.*\([)\*\+!#\d]+\)$',                 # xxx ()*&), xxx (12)
        r'^目\s*录\s*$',                         # 纯"目 录"
        r'^\s*—\s*\d+\s*—\s*$',                  # 单独装饰页码行
    ]
    
    # 连续特殊符号行（至少5个重复字符）
    # OCR 识别的装饰线、分隔符等
    DECORATION_PATTERNS = [
        r'^[!！]{5,}.*$',                       # !!!!!!!! （允许后续字符）
        r'^.*[!！]{5,}$',                       # xxx!!!!!!（允许前面字符）
        r'^[⋯]{3,}$',                          # ⋯⋯⋯
        r'^[-—–]{5,}$',                        # -----
        r'^[*]{5,}$',                          # *****
        r'^[=]{5,}$',                          # =====
        r'^[\s!！⋯\-—–*=]{10,}$',             # 混合装饰行
    ]
    
    # 乱码行
    # OCR 误识别产生的控制字符、纯大写字母等
    GARBLED_PATTERNS = [
        r'^[A-Z\s]{20,}$',                     # 纯大写字母（OCR误识别）
        r'[\x00-\x1F\x7F-\x9F]{3,}',           # 控制字符
    ]
    
    @classmethod
    def clean(cls, content: str) -> str:
        """
        清洗 chunk content
        
        参数：
            content: 原始 chunk 内容
            
        返回：
            str: 清洗后的内容
            
        处理流程：
            1. 按行分割
            2. 逐行检查：页眉页脚、装饰行、乱码
            3. 清理行内噪声（保留行，去除行内特殊符号）
            4. 标准化空白字符
            5. 合并结果
            
        示例：
            输入: "第一篇 — ) —\\n!!!!!!!\\n正文内容\\n⋯⋯⋯"
            输出: "正文内容"
        """
        lines = content.split('\n')
        cleaned = []
        
        for line in lines:
            stripped = line.strip()
            
            # 跳过空行
            if not stripped:
                continue
            
            # 1. 检查页眉页脚
            if cls._is_header_footer(stripped):
                continue
            
            # 2. 检查装饰行
            if cls._is_decoration(stripped):
                continue
            
            # 3. 检查乱码
            if cls._is_garbled(stripped):
                continue
            
            # 4. 内联清洗（保留行，但去除行内噪声）
            cleaned_line = cls._clean_inline_noise(stripped)
            
            if cleaned_line:
                cleaned.append(cleaned_line)
        
        # 合并并标准化空白
        result = '\n'.join(cleaned)
        result = re.sub(r'\n{3,}', '\n\n', result)  # 最多2个连续换行
        result = result.strip()
        
        return result
    
    @classmethod
    def _is_header_footer(cls, line: str) -> bool:
        """
        检查是否为页眉页脚
        
        参数：
            line: 单行文本
            
        返回：
            bool: True 表示是页眉页脚，应删除
        """
        for pattern in cls.HEADER_FOOTER_PATTERNS:
            if re.match(pattern, line):
                return True
        return False
    
    @classmethod
    def _is_decoration(cls, line: str) -> bool:
        """
        检查是否为装饰行
        
        参数：
            line: 单行文本
            
        返回：
            bool: True 表示是装饰行，应删除
        """
        for pattern in cls.DECORATION_PATTERNS:
            if re.match(pattern, line):
                return True
        return False
    
    @classmethod
    def _is_garbled(cls, line: str) -> bool:
        """
        检查是否为乱码
        
        参数：
            line: 单行文本
            
        返回：
            bool: True 表示是乱码，应删除
        """
        for pattern in cls.GARBLED_PATTERNS:
            if re.search(pattern, line):
                return True
        return False
    
    @classmethod
    def _clean_inline_noise(cls, line: str) -> str:
        """
        清理行内噪声
        
        参数：
            line: 单行文本
            
        返回：
            str: 清洗后的行
            
        处理：
            - 去除行尾的连续特殊符号
            - 去除行首的连续特殊符号
            - 标准化空白字符
            
        示例：
            输入: "狗的习性!!!!!!"
            输出: "狗的习性"
        """
        # 去除行尾的连续特殊符号
        line = re.sub(r'[!！⋯\-—–*=]{3,}$', '', line)
        
        # 去除行首的连续特殊符号
        line = re.sub(r'^[!！⋯\-—–*=]{3,}', '', line)
        
        # 标准化空白
        line = re.sub(r'\s+', ' ', line)
        
        return line.strip()


# 测试用例
if __name__ == '__main__':
    test_content = """
    第一篇 宠物的生活习性与饲养繁育技术 — ) —
    !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!! !
    第一 章 犬类宠物的饲养繁育
    第一节 狗的习性
    狗在消化、本能、感觉、情感和生活习性方面都比较独特，只有深入了解这些特点，才能饲养和训练出可爱的狗。
    — ! + —
    一、狗的消化特征
    狗的祖先虽被归为肉食科，以捕食小动物为生，但它也并不是纯粹的以肉食为生，也吃些块茎植物类充饥。
    ⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯
    """
    
    cleaned = ContentEnhancer.clean(test_content)
    print("=== 清洗后 ===")
    print(cleaned)
    print(f"\n长度: {len(cleaned)} 字")
