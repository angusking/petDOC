#!/usr/bin/env python3
"""
Task 6: Chunk 切片模块
将 section 按自然段智能切分为 400-800 字的 chunk
"""

import json
import re
from dataclasses import dataclass
from typing import List
from pathlib import Path


@dataclass
class Chunk:
    """Chunk 对象"""
    doc_id: str
    source: str
    chunk_id: str
    chunk_type: str  # "section_content" | "chapter_intro"
    content: str
    char_count: int
    page_start: int
    page_end: int
    part_title: str
    chapter_title: str
    section_title: str


class ChunkBuilder:
    """Chunk 构建器"""
    
    def __init__(self, config_file: str = 'config/config.yaml'):
        self.config = self._load_config(config_file)
        self.chunks: List[Chunk] = []
        
        # 切片参数
        self.target_length = self.config['chunking']['target_length']
        self.min_length = self.config['chunking']['min_length']
        self.max_length = self.config['chunking']['max_length']
    
    def _load_config(self, config_file: str) -> dict:
        """加载配置"""
        import yaml
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def build(self, sections_data: List[dict]) -> List[Chunk]:
        """
        构建 chunks
        
        Args:
            sections_data: section 数据列表
            
        Returns:
            List[Chunk]: chunk 列表
        """
        print(f"🔨 开始构建 chunks...")
        
        doc_id = self.config['doc_id']
        source = self.config['source']
        
        chunk_seq = 1
        
        for section in sections_data:
            char_count = section['char_count']
            
            # 情况1：长度理想，直接作为一个 chunk
            if self.min_length <= char_count <= self.max_length:
                chunk = self._create_chunk(
                    section, doc_id, source, chunk_seq
                )
                self.chunks.append(chunk)
                chunk_seq += 1
            
            # 情况2：过长，需要二次切分
            elif char_count > self.max_length:
                sub_chunks = self._split_long_section(
                    section, doc_id, source, chunk_seq
                )
                self.chunks.extend(sub_chunks)
                chunk_seq += len(sub_chunks)
            
            # 情况3：过短，单独保留（后续可选择性合并）
            else:
                chunk = self._create_chunk(
                    section, doc_id, source, chunk_seq
                )
                self.chunks.append(chunk)
                chunk_seq += 1
        
        print(f"✅ 构建完成: 共 {len(self.chunks)} 个 chunks")
        return self.chunks
    
    def _create_chunk(self, section: dict, doc_id: str, 
                     source: str, chunk_seq: int) -> Chunk:
        """创建单个 chunk"""
        chunk_id = f"{doc_id}_p{section['page_start']:04d}_c{chunk_seq:04d}"
        
        # 判断类型
        chunk_type = "section_content"
        if section['section_title'] and "前言" in section['section_title']:
            chunk_type = "chapter_intro"
        
        return Chunk(
            doc_id=doc_id,
            source=source,
            chunk_id=chunk_id,
            chunk_type=chunk_type,
            content=section['content'],
            char_count=section['char_count'],
            page_start=section['page_start'],
            page_end=section['page_end'],
            part_title=section['part_title'],
            chapter_title=section['chapter_title'],
            section_title=section['section_title']
        )
    
    def _split_long_section(self, section: dict, doc_id: str,
                           source: str, start_seq: int) -> List[Chunk]:
        """切分长 section"""
        content = section['content']
        
        # 按双换行切分段落
        paragraphs = re.split(r'\n\n+', content)
        
        chunks = []
        current_chunk_text = []
        current_length = 0
        chunk_seq = start_seq
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            para_len = len(para)
            
            # 如果单段过长，进一步按句子切分
            if para_len > self.max_length:
                # 先保存当前累积的
                if current_chunk_text:
                    chunk = self._create_chunk_from_text(
                        '\n\n'.join(current_chunk_text),
                        section, doc_id, source, chunk_seq
                    )
                    chunks.append(chunk)
                    chunk_seq += 1
                    current_chunk_text = []
                    current_length = 0
                
                # 按句子切分长段
                sentences = re.split(r'([。！？；])', para)
                for i in range(0, len(sentences), 2):
                    if i + 1 < len(sentences):
                        sentence = sentences[i] + sentences[i + 1]
                    else:
                        sentence = sentences[i]
                    
                    sentence_len = len(sentence)
                    
                    if current_length + sentence_len > self.max_length:
                        if current_chunk_text:
                            chunk = self._create_chunk_from_text(
                                ''.join(current_chunk_text),
                                section, doc_id, source, chunk_seq
                            )
                            chunks.append(chunk)
                            chunk_seq += 1
                        current_chunk_text = [sentence]
                        current_length = sentence_len
                    else:
                        current_chunk_text.append(sentence)
                        current_length += sentence_len
                
                continue
            
            # 检查是否超过目标长度
            if current_length + para_len > self.target_length and current_chunk_text:
                # 保存当前 chunk
                chunk = self._create_chunk_from_text(
                    '\n\n'.join(current_chunk_text),
                    section, doc_id, source, chunk_seq
                )
                chunks.append(chunk)
                chunk_seq += 1
                
                # 开始新 chunk
                current_chunk_text = [para]
                current_length = para_len
            else:
                # 累积到当前 chunk
                current_chunk_text.append(para)
                current_length += para_len
        
        # 保存最后一个 chunk
        if current_chunk_text:
            chunk = self._create_chunk_from_text(
                '\n\n'.join(current_chunk_text),
                section, doc_id, source, chunk_seq
            )
            chunks.append(chunk)
        
        return chunks
    
    def _create_chunk_from_text(self, text: str, section: dict,
                                doc_id: str, source: str, 
                                chunk_seq: int) -> Chunk:
        """从文本创建 chunk"""
        chunk_id = f"{doc_id}_p{section['page_start']:04d}_c{chunk_seq:04d}"
        
        return Chunk(
            doc_id=doc_id,
            source=source,
            chunk_id=chunk_id,
            chunk_type="section_content",
            content=text,
            char_count=len(text),
            page_start=section['page_start'],
            page_end=section['page_end'],
            part_title=section['part_title'],
            chapter_title=section['chapter_title'],
            section_title=section['section_title']
        )
    
    def save(self, output_file: str) -> None:
        """保存 chunks"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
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
            for c in self.chunks
        ]
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(chunks_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 已保存到: {output_path}")
    
    def get_statistics(self) -> dict:
        """获取统计信息"""
        if not self.chunks:
            return {}
        
        char_counts = [c.char_count for c in self.chunks]
        
        return {
            'total_chunks': len(self.chunks),
            'avg_chars': sum(char_counts) / len(self.chunks),
            'min_chars': min(char_counts),
            'max_chars': max(char_counts),
            'in_target_range': sum(1 for c in char_counts 
                                   if self.target_length * 0.67 <= c <= self.target_length * 1.33)
        }


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Chunk 切片')
    parser.add_argument('--input', default='output/intermediate/structured_sections.json',
                        help='输入 sections JSON')
    parser.add_argument('--output', default='output/intermediate/chunks.json',
                        help='输出 chunks JSON')
    parser.add_argument('--config', default='config/config.yaml',
                        help='配置文件')
    
    args = parser.parse_args()
    
    # 加载 sections
    with open(args.input, 'r', encoding='utf-8') as f:
        sections_data = json.load(f)
    
    # 构建 chunks
    builder = ChunkBuilder(args.config)
    chunks = builder.build(sections_data)
    
    # 保存
    builder.save(args.output)
    
    # 统计
    stats = builder.get_statistics()
    print(f"\n📊 Chunk 统计:")
    print(f"   总数: {stats['total_chunks']}")
    print(f"   平均长度: {stats['avg_chars']:.0f} 字")
    print(f"   最短: {stats['min_chars']} 字")
    print(f"   最长: {stats['max_chars']} 字")
    print(f"   在目标范围内: {stats['in_target_range']} ({stats['in_target_range']/stats['total_chunks']*100:.1f}%)")


if __name__ == '__main__':
    main()
