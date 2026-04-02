#!/usr/bin/env python3
"""
Enhanced: 严格长度控制的 Chunk 切片器（优先级 2）
目标: 500-800 字，上限 900 字，下限 180 字
"""
import re
from typing import List, Tuple


class SmartChunker:
    """智能 Chunk 切片器 - 严格长度控制"""
    
    # 长度控制参数（严格标准）
    TARGET_MIN = 500
    TARGET_MAX = 800
    HARD_MAX = 900          # 硬上限，超过必须切
    HARD_MIN = 180          # 硬下限，低于必须合并
    SPLIT_THRESHOLD = 850   # 切分阈值（> 850 就尝试切分）
    
    # 句子结束标记
    SENTENCE_ENDS = ['。', '！', '？', '；', '.\n', '!\n', '?\n']
    
    @classmethod
    def chunk_section(cls, text: str, section_title: str = '') -> List[str]:
        """
        将 section 文本切分为多个 chunks
        
        策略:
        1. 如果整节在 500-800 字，直接返回
        2. 如果 < 180 字，标记为待合并（返回单块，由上层处理）
        3. 如果 > 900 字，强制切分
        
        Args:
            text: section 正文
            section_title: section 标题（用于判断）
            
        Returns:
            List[str]: chunk 列表
        """
        text = text.strip()
        text_len = len(text)
        
        # Case 1: 理想长度，直接返回
        if cls.TARGET_MIN <= text_len <= cls.TARGET_MAX:
            return [text]
        
        # Case 2: 太短，标记待合并
        if text_len < cls.HARD_MIN:
            return [text]  # 单块返回，外层会合并
        
        # Case 3: 可接受但略长（800-850），保留
        if cls.TARGET_MAX < text_len <= cls.SPLIT_THRESHOLD:
            return [text]  # 不切分，800-850 可接受
        
        # Case 4: 较长（850-900），尝试优雅切分
        if cls.SPLIT_THRESHOLD < text_len <= cls.HARD_MAX:
            # 尝试按段落切分为 2 块
            chunks = cls._split_by_paragraphs(text, target_count=2)
            if all(cls.HARD_MIN <= len(c) <= cls.HARD_MAX for c in chunks):
                return chunks
            # 切分失败，返回原文（宁可略长）
            return [text]
        
        # Case 5: 超长（> 900），强制切分
        return cls._split_long_text(text)
    
    @classmethod
    def _split_long_text(cls, text: str) -> List[str]:
        """
        强制切分超长文本（> 900 字）
        
        策略:
        1. 先按段落切
        2. 如果段落仍超长，按句子切
        3. 确保每块在 180-900 字之间
        4. **新增**: 目标切分为 TARGET_MAX (800) 以下
        """
        # 1. 按段落切分
        paragraphs = cls._split_paragraphs(text)
        chunks = []
        current_chunk = []
        current_len = 0
        
        for para in paragraphs:
            para_len = len(para)
            
            # 单段落已超长，需二次切分
            if para_len > cls.HARD_MAX:
                # 先保存当前累积
                if current_chunk:
                    chunks.append('\n'.join(current_chunk))
                    current_chunk = []
                    current_len = 0
                
                # 按句子切分超长段落
                sub_chunks = cls._split_long_paragraph(para)
                chunks.extend(sub_chunks)
                continue
            
            # 加入当前段落会超长，先保存（降低阈值到 TARGET_MAX）
            if current_len + para_len > cls.TARGET_MAX:
                if current_chunk:
                    chunks.append('\n'.join(current_chunk))
                current_chunk = [para]
                current_len = para_len
            else:
                current_chunk.append(para)
                current_len += para_len
        
        # 保存最后一块
        if current_chunk:
            chunks.append('\n'.join(current_chunk))
        
        # 2. 后处理：合并过短块
        chunks = cls._merge_short_chunks(chunks)
        
        return chunks
    
    @classmethod
    def _split_by_paragraphs(cls, text: str, target_count: int = 2) -> List[str]:
        """按段落切分为指定数量的块"""
        paragraphs = cls._split_paragraphs(text)
        
        if len(paragraphs) < target_count:
            return [text]  # 段落不够，返回原文
        
        # 简单平分
        chunk_size = len(paragraphs) // target_count
        chunks = []
        
        for i in range(target_count):
            start = i * chunk_size
            end = start + chunk_size if i < target_count - 1 else len(paragraphs)
            chunk_paras = paragraphs[start:end]
            chunks.append('\n'.join(chunk_paras))
        
        return chunks
    
    @classmethod
    def _split_paragraphs(cls, text: str) -> List[str]:
        """切分段落（按双换行或长句）"""
        # 先按双换行切
        paras = re.split(r'\n{2,}', text)
        
        # 再按单换行切（如果没有双换行）
        if len(paras) == 1:
            paras = text.split('\n')
        
        return [p.strip() for p in paras if p.strip()]
    
    @classmethod
    def _split_long_paragraph(cls, paragraph: str) -> List[str]:
        """切分超长段落（按句子）"""
        # 按句子切分
        sentences = cls._split_sentences(paragraph)
        
        chunks = []
        current = []
        current_len = 0
        
        for sent in sentences:
            sent_len = len(sent)
            
            # 单句已超长，直接作为一块
            if sent_len > cls.HARD_MAX:
                if current:
                    chunks.append(''.join(current))
                    current = []
                    current_len = 0
                chunks.append(sent)
                continue
            
            # 加入当前句子会超长
            if current_len + sent_len > cls.TARGET_MAX:
                chunks.append(''.join(current))
                current = [sent]
                current_len = sent_len
            else:
                current.append(sent)
                current_len += sent_len
        
        if current:
            chunks.append(''.join(current))
        
        return chunks
    
    @classmethod
    def _split_sentences(cls, text: str) -> List[str]:
        """按句子切分"""
        sentences = []
        current = ''
        
        for char in text:
            current += char
            if char in cls.SENTENCE_ENDS:
                sentences.append(current)
                current = ''
        
        if current:
            sentences.append(current)
        
        return sentences
    
    @classmethod
    def _merge_short_chunks(cls, chunks: List[str]) -> List[str]:
        """合并过短的 chunks（< 180 字）"""
        if not chunks:
            return []
        
        merged = []
        i = 0
        
        while i < len(chunks):
            chunk = chunks[i]
            chunk_len = len(chunk)
            
            # 当前块足够长
            if chunk_len >= cls.HARD_MIN:
                merged.append(chunk)
                i += 1
                continue
            
            # 当前块太短，尝试合并下一块
            if i + 1 < len(chunks):
                next_chunk = chunks[i + 1]
                combined = chunk + '\n' + next_chunk
                
                # 合并后不超限
                if len(combined) <= cls.HARD_MAX:
                    merged.append(combined)
                    i += 2
                    continue
            
            # 无法合并，保留原块
            merged.append(chunk)
            i += 1
        
        return merged


# 测试用例
if __name__ == '__main__':
    # Test 1: 理想长度（直接返回）
    text1 = "这是一段长度在 500-800 字之间的文本。" * 30
    chunks1 = SmartChunker.chunk_section(text1)
    print(f"Test 1 (理想): {len(chunks1)} chunks, 长度: {[len(c) for c in chunks1]}")
    
    # Test 2: 太短（标记待合并）
    text2 = "这是一段很短的文本。"
    chunks2 = SmartChunker.chunk_section(text2)
    print(f"Test 2 (太短): {len(chunks2)} chunks, 长度: {[len(c) for c in chunks2]}")
    
    # Test 3: 超长（强制切分）
    text3 = "这是一个超长的段落，需要被强制切分成多个 chunks。" * 50
    chunks3 = SmartChunker.chunk_section(text3)
    print(f"Test 3 (超长): {len(chunks3)} chunks, 长度: {[len(c) for c in chunks3]}")
    
    # 验证长度范围
    for i, c in enumerate(chunks3):
        c_len = len(c)
        status = "✅" if SmartChunker.HARD_MIN <= c_len <= SmartChunker.HARD_MAX else "❌"
        print(f"  Chunk {i+1}: {c_len} 字 {status}")
