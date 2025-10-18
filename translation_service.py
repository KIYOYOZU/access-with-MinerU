#!/usr/bin/env python3
"""
Translation Service Module
Implements the three-phase translation workflow for Markdown files
"""

import os
import re
import time
from pathlib import Path
from typing import List, Dict, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum

from translation_provider import TranslationProvider, create_provider


class EventType(Enum):
    """Event types for progress reporting"""
    STARTED = "started"
    PROGRESS = "progress"
    PHASE_START = "phase_start"
    PHASE_COMPLETE = "phase_complete"
    SECTION_START = "section_start"
    SECTION_COMPLETE = "section_complete"
    WARNING = "warning"
    ERROR = "error"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass
class TranslationEvent:
    """Event data structure for translation progress"""
    event_type: EventType
    message: str
    data: Optional[Dict[str, Any]] = None
    timestamp: Optional[float] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()


@dataclass
class DocumentSection:
    """Represents a section of the document"""
    index: int
    title: str
    start_line: int
    end_line: int
    content: str
    para_count: int = 0
    fig_count: int = 0
    table_count: int = 0


@dataclass
class TranslationConfig:
    """Configuration for translation service"""
    source_language: str = "en"
    target_language: str = "zh"
    max_sections: int = 6
    provider_type: str = "openai"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None
    temperature: float = 0.3
    max_tokens: Optional[int] = None
    timeout: int = 300


class TranslationService:
    """Service for translating Markdown files using the three-phase workflow"""
    
    def __init__(
        self,
        config: TranslationConfig,
        event_callback: Optional[Callable[[TranslationEvent], None]] = None
    ):
        """
        Initialize translation service
        
        Args:
            config: Translation configuration
            event_callback: Optional callback function for progress events
        """
        self.config = config
        self.event_callback = event_callback
        self._cancelled = False
        
        # Initialize provider
        self.provider = create_provider(
            provider_type=config.provider_type,
            api_key=config.api_key,
            base_url=config.base_url,
            model=config.model,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout
        )
    
    def _emit_event(self, event: TranslationEvent):
        """Emit an event to the callback"""
        if self.event_callback:
            self.event_callback(event)
    
    def cancel(self):
        """Cancel the current translation operation"""
        self._cancelled = True
        self._emit_event(TranslationEvent(
            event_type=EventType.CANCELLED,
            message="Translation cancelled by user"
        ))
    
    def _check_cancelled(self):
        """Check if operation was cancelled"""
        if self._cancelled:
            raise Exception("Translation cancelled by user")
    
    def _read_markdown_file(self, file_path: str) -> str:
        """Read and validate Markdown file"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not os.path.isfile(file_path):
            raise ValueError(f"Not a file: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if not content.strip():
                raise ValueError(f"File is empty: {file_path}")
            
            return content
        except UnicodeDecodeError:
            raise ValueError(f"File is not valid UTF-8: {file_path}")
    
    def _analyze_document_structure(self, content: str, filename: str) -> List[DocumentSection]:
        """
        Phase 1: Analyze document structure and create section map
        
        Args:
            content: The document content
            filename: Name of the file being analyzed
            
        Returns:
            List of DocumentSection objects
        """
        self._check_cancelled()
        
        self._emit_event(TranslationEvent(
            event_type=EventType.PHASE_START,
            message="Phase 1: Document Structure Analysis",
            data={"phase": 1, "filename": filename}
        ))
        
        lines = content.split('\n')
        
        # Find all heading lines
        headings = []
        for i, line in enumerate(lines):
            if line.strip().startswith('#'):
                match = re.match(r'^(#+)\s+(.+)$', line.strip())
                if match:
                    level = len(match.group(1))
                    title = match.group(2).strip()
                    headings.append((i, level, title))
        
        # If no headings, treat whole document as one section
        if not headings:
            section = DocumentSection(
                index=1,
                title="Document",
                start_line=0,
                end_line=len(lines) - 1,
                content=content
            )
            section.para_count = self._count_paragraphs(content)
            section.fig_count = self._count_figures(content)
            section.table_count = self._count_tables(content)
            
            return [section]
        
        # Create sections based on headings
        sections = []
        for i, (line_num, level, title) in enumerate(headings):
            start_line = line_num
            end_line = headings[i + 1][0] - 1 if i + 1 < len(headings) else len(lines) - 1
            
            section_content = '\n'.join(lines[start_line:end_line + 1])
            
            section = DocumentSection(
                index=i + 1,
                title=title,
                start_line=start_line,
                end_line=end_line,
                content=section_content
            )
            section.para_count = self._count_paragraphs(section_content)
            section.fig_count = self._count_figures(section_content)
            section.table_count = self._count_tables(section_content)
            
            sections.append(section)
        
        # Merge sections if exceeding max_sections
        if len(sections) > self.config.max_sections:
            sections = self._merge_sections(sections, self.config.max_sections)
        
        # Report structure
        total_paras = sum(s.para_count for s in sections)
        structure_msg = f"Document: {filename} - Total {len(sections)} sections (max {self.config.max_sections})\n"
        for section in sections:
            structure_msg += f"Section {section.index}: {section.title} [Lines: {section.start_line}-{section.end_line}] - "
            structure_msg += f"{section.para_count} para, {section.fig_count} fig, {section.table_count} tables\n"
        
        est_time = self._estimate_time(total_paras)
        structure_msg += f"Est. time: {est_time} min"
        
        self._emit_event(TranslationEvent(
            event_type=EventType.PHASE_COMPLETE,
            message=structure_msg,
            data={
                "phase": 1,
                "sections": len(sections),
                "total_paragraphs": total_paras,
                "estimated_time": est_time
            }
        ))
        
        # Warn if large document
        if total_paras > 500:
            self._emit_event(TranslationEvent(
                event_type=EventType.WARNING,
                message=f"Large document detected ({total_paras} paragraphs). Translation may take significant time."
            ))
        
        return sections
    
    def _merge_sections(self, sections: List[DocumentSection], max_count: int) -> List[DocumentSection]:
        """Merge sections to fit within max_count"""
        if len(sections) <= max_count:
            return sections
        
        # Simple strategy: merge smallest adjacent sections
        merged = list(sections)
        
        while len(merged) > max_count:
            # Find the smallest section
            min_idx = min(range(len(merged)), key=lambda i: merged[i].para_count)
            
            # Merge with adjacent section
            if min_idx == 0:
                # Merge with next
                target_idx = 0
                merge_with = 1
            elif min_idx == len(merged) - 1:
                # Merge with previous
                target_idx = min_idx - 1
                merge_with = min_idx
            else:
                # Merge with smaller neighbor
                if merged[min_idx - 1].para_count < merged[min_idx + 1].para_count:
                    target_idx = min_idx - 1
                    merge_with = min_idx
                else:
                    target_idx = min_idx
                    merge_with = min_idx + 1
            
            # Perform merge
            merged[target_idx] = DocumentSection(
                index=target_idx + 1,
                title=f"{merged[target_idx].title} + {merged[merge_with].title}",
                start_line=merged[target_idx].start_line,
                end_line=merged[merge_with].end_line,
                content=merged[target_idx].content + '\n' + merged[merge_with].content,
                para_count=merged[target_idx].para_count + merged[merge_with].para_count,
                fig_count=merged[target_idx].fig_count + merged[merge_with].fig_count,
                table_count=merged[target_idx].table_count + merged[merge_with].table_count
            )
            
            merged.pop(merge_with)
            
            # Re-index
            for i, section in enumerate(merged):
                section.index = i + 1
        
        return merged
    
    def _count_paragraphs(self, content: str) -> int:
        """Count paragraphs in content"""
        # Simple heuristic: count non-empty lines that don't start with special chars
        lines = content.split('\n')
        count = 0
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith('#') and not stripped.startswith('![') and not stripped.startswith('|'):
                count += 1
        return count
    
    def _count_figures(self, content: str) -> int:
        """Count figures in content"""
        return len(re.findall(r'!\[.*?\]\(.*?\)', content))
    
    def _count_tables(self, content: str) -> int:
        """Count tables in content"""
        # Count lines with table delimiters
        lines = content.split('\n')
        table_count = 0
        in_table = False
        
        for line in lines:
            if '|' in line:
                if not in_table:
                    table_count += 1
                    in_table = True
            else:
                in_table = False
        
        return table_count
    
    def _estimate_time(self, para_count: int) -> int:
        """Estimate translation time in minutes"""
        # Rough estimate: 10 paragraphs per minute
        return max(1, para_count // 10)
    
    def _translate_section(self, section: DocumentSection, total_sections: int) -> str:
        """
        Translate a single section following the bilingual format
        
        Args:
            section: The section to translate
            total_sections: Total number of sections for progress reporting
            
        Returns:
            Translated bilingual content
        """
        self._check_cancelled()
        
        self._emit_event(TranslationEvent(
            event_type=EventType.SECTION_START,
            message=f"Translating Section {section.index}/{total_sections}: {section.title}",
            data={
                "section_index": section.index,
                "total_sections": total_sections,
                "section_title": section.title
            }
        ))
        
        # Prepare translation prompt
        system_prompt = self._get_translation_system_prompt()
        user_prompt = f"""Translate the following Markdown section to create bilingual side-by-side format.

Section {section.index}: {section.title}

Content:
{section.content}

Follow the bilingual format rules:
- Headings: English first, Chinese below (same # level), blank line before content
- Paragraphs: Group 2-5 related EN paragraphs → full CN translation below (1 blank line between)
- Preserve LaTeX formulas 100% unchanged
- Images once per language section
- Keep code, citations, references unchanged
- Translate comments in code only

Output the bilingual version of this section:"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # Call provider for translation
        try:
            translated = self.provider.complete(messages)
        except Exception as e:
            self._emit_event(TranslationEvent(
                event_type=EventType.ERROR,
                message=f"Translation failed for section {section.index}: {e}"
            ))
            raise
        
        self._emit_event(TranslationEvent(
            event_type=EventType.SECTION_COMPLETE,
            message=f"✓ Section {section.index} done: {section.para_count} para, {section.fig_count} fig, {section.table_count} tables",
            data={
                "section_index": section.index,
                "paragraphs": section.para_count,
                "figures": section.fig_count,
                "tables": section.table_count
            }
        ))
        
        return translated
    
    def _get_translation_system_prompt(self) -> str:
        """Get the system prompt for translation"""
        return """You are an expert bilingual translator for Markdown documents, specializing in academic papers and technical documentation.

Your task is to create bilingual side-by-side translations following these rules:

1. Structure Format:
   - Headings: English first, Chinese below (same # level), blank line before content
   - Paragraphs: Group 2-5 related EN paragraphs → full CN translation below (1 blank line between)
   - Sections: Use `---` between major sections

2. Content Preservation:
   - LaTeX formulas: 100% unchanged - NO translation/notes
   - Equations: Unchanged, translate surrounding text only
   - Code: Unchanged, translate comments only
   - Images: Once per language section
   - Figure labels: Keep (a)(b)(c) order
   - Tables: Keep numbers/symbols/units
   - Citations: Keep [1],[2] format
   - References: Keep names/journals/DOIs
   - Units: Unchanged (mm, m/s, etc.)

3. Translation Quality:
   - First mention terms: "中文 (English, ABBR)"
   - Formal academic tone
   - Natural Chinese
   - NEVER break sentences mid-way
   - Complete EN paragraph before CN

Work with precision to deliver complete bilingual content."""
    
    def _write_bilingual_output(self, output_path: str, sections: List[str], filename: str):
        """
        Write translated sections to bilingual output file
        
        Args:
            output_path: Path to write the output file
            sections: List of translated section contents
            filename: Original filename for header
        """
        self._check_cancelled()
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                # Write header
                f.write(f"# Bilingual Translation - {filename}\n\n")
                f.write(f"_Original file: {filename}_\n\n")
                f.write("---\n\n")
                
                # Write sections
                for i, section_content in enumerate(sections):
                    f.write(section_content)
                    
                    # Add separator between sections (but not after last)
                    if i < len(sections) - 1:
                        f.write("\n\n---\n\n")
                
            self._emit_event(TranslationEvent(
                event_type=EventType.PROGRESS,
                message=f"Written to file: {output_path}"
            ))
            
        except Exception as e:
            raise Exception(f"Failed to write output file: {e}")
    
    def translate_file(self, input_path: str, output_dir: Optional[str] = None) -> str:
        """
        Translate a Markdown file using the three-phase workflow
        
        Args:
            input_path: Path to the input Markdown file
            output_dir: Optional directory for output (defaults to same as input)
            
        Returns:
            Path to the output bilingual file
        """
        self._cancelled = False
        
        # Validate input
        filename = os.path.basename(input_path)
        
        self._emit_event(TranslationEvent(
            event_type=EventType.STARTED,
            message=f"Starting translation of {filename}",
            data={"input_file": input_path}
        ))
        
        # Read file
        try:
            content = self._read_markdown_file(input_path)
        except Exception as e:
            self._emit_event(TranslationEvent(
                event_type=EventType.ERROR,
                message=f"Failed to read file: {e}"
            ))
            raise
        
        # Phase 1: Analyze structure
        try:
            sections = self._analyze_document_structure(content, filename)
        except Exception as e:
            self._emit_event(TranslationEvent(
                event_type=EventType.ERROR,
                message=f"Failed to analyze document structure: {e}"
            ))
            raise
        
        # Phase 2: Translate sections
        self._emit_event(TranslationEvent(
            event_type=EventType.PHASE_START,
            message="Phase 2: Sectioned Translation",
            data={"phase": 2, "total_sections": len(sections)}
        ))
        
        translated_sections = []
        for section in sections:
            try:
                translated = self._translate_section(section, len(sections))
                translated_sections.append(translated)
            except Exception as e:
                self._emit_event(TranslationEvent(
                    event_type=EventType.ERROR,
                    message=f"Failed to translate section {section.index}: {e}"
                ))
                raise
        
        self._emit_event(TranslationEvent(
            event_type=EventType.PHASE_COMPLETE,
            message=f"Phase 2 complete: {len(sections)} sections translated",
            data={"phase": 2, "sections_translated": len(sections)}
        ))
        
        # Phase 3: Write output
        self._emit_event(TranslationEvent(
            event_type=EventType.PHASE_START,
            message="Phase 3: Writing Output",
            data={"phase": 3}
        ))
        
        # Determine output path
        if output_dir is None:
            output_dir = os.path.dirname(input_path)
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Create output filename: 中英文对照-{original_filename}
        base_name = Path(filename).stem
        ext = Path(filename).suffix
        output_filename = f"中英文对照-{base_name}{ext}"
        output_path = os.path.join(output_dir, output_filename)
        
        try:
            self._write_bilingual_output(output_path, translated_sections, filename)
        except Exception as e:
            self._emit_event(TranslationEvent(
                event_type=EventType.ERROR,
                message=f"Failed to write output: {e}"
            ))
            raise
        
        self._emit_event(TranslationEvent(
            event_type=EventType.PHASE_COMPLETE,
            message=f"Phase 3 complete: Output written to {output_filename}",
            data={"phase": 3, "output_path": output_path}
        ))
        
        # Final completion
        total_paras = sum(s.para_count for s in sections)
        total_figs = sum(s.fig_count for s in sections)
        total_tables = sum(s.table_count for s in sections)
        
        self._emit_event(TranslationEvent(
            event_type=EventType.COMPLETED,
            message=f"Translation complete: {len(sections)} sections, {total_paras} paragraphs, {total_figs} figures, {total_tables} tables",
            data={
                "output_path": output_path,
                "sections": len(sections),
                "paragraphs": total_paras,
                "figures": total_figs,
                "tables": total_tables
            }
        ))
        
        return output_path
    
    def translate_files(
        self,
        input_paths: List[str],
        output_dir: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Translate multiple Markdown files
        
        Args:
            input_paths: List of paths to input Markdown files
            output_dir: Optional directory for outputs
            
        Returns:
            Dictionary mapping input paths to output paths
        """
        results = {}
        
        for i, input_path in enumerate(input_paths, 1):
            self._emit_event(TranslationEvent(
                event_type=EventType.PROGRESS,
                message=f"Processing file {i}/{len(input_paths)}: {os.path.basename(input_path)}"
            ))
            
            try:
                output_path = self.translate_file(input_path, output_dir)
                results[input_path] = output_path
            except Exception as e:
                self._emit_event(TranslationEvent(
                    event_type=EventType.ERROR,
                    message=f"Failed to translate {input_path}: {e}"
                ))
                results[input_path] = None
        
        return results


def load_translation_config_from_env(env_path: str = '.env') -> TranslationConfig:
    """
    Load translation configuration from .env file
    
    Args:
        env_path: Path to .env file
        
    Returns:
        TranslationConfig object
    """
    config = TranslationConfig()
    
    if not os.path.exists(env_path):
        return config
    
    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    if key == 'TRANSLATION_API_KEY':
                        config.api_key = value
                    elif key == 'TRANSLATION_BASE_URL':
                        config.base_url = value
                    elif key == 'TRANSLATION_MODEL':
                        config.model = value
                    elif key == 'TRANSLATION_PROVIDER':
                        config.provider_type = value
                    elif key == 'TRANSLATION_TEMPERATURE':
                        try:
                            config.temperature = float(value)
                        except ValueError:
                            pass
                    elif key == 'TRANSLATION_MAX_TOKENS':
                        try:
                            config.max_tokens = int(value)
                        except ValueError:
                            pass
                    elif key == 'TRANSLATION_TIMEOUT':
                        try:
                            config.timeout = int(value)
                        except ValueError:
                            pass
                    elif key == 'TRANSLATION_SOURCE_LANG':
                        config.source_language = value
                    elif key == 'TRANSLATION_TARGET_LANG':
                        config.target_language = value
                    elif key == 'TRANSLATION_MAX_SECTIONS':
                        try:
                            config.max_sections = int(value)
                        except ValueError:
                            pass
    except Exception as e:
        print(f"Warning: Failed to load translation config from .env: {e}")
    
    return config
