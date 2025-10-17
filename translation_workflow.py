#!/usr/bin/env python3
"""Translation workflow engine driven by translation_prompt.md and an external API."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import requests


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class TranslationWorkflowError(Exception):
    """Base exception for translation workflow issues."""


class TranslationAPIError(TranslationWorkflowError):
    """Raised when the translation API returns an error or invalid payload."""


class TranslationAPIConfigurationError(TranslationAPIError):
    """Raised when the translation API is not properly configured."""


class LargeDocumentError(TranslationWorkflowError):
    """Raised when the document exceeds the supported paragraph threshold."""


# ---------------------------------------------------------------------------
# Dataclasses representing prompt and document structure
# ---------------------------------------------------------------------------


@dataclass
class WorkflowPhase:
    index: int
    title: str
    subtitle: Optional[str]
    tasks: List[str] = field(default_factory=list)
    heading: str = ""


@dataclass
class FormattingRule:
    title: str
    bullet_points: List[str] = field(default_factory=list)


@dataclass
class TranslationPrompt:
    name: Optional[str]
    description: Optional[str]
    phases: List[WorkflowPhase]
    formatting_rules: Dict[str, FormattingRule]
    raw_text: str
    path: Path

    def get_phase(self, index: int) -> Optional[WorkflowPhase]:
        for phase in self.phases:
            if phase.index == index:
                return phase
        return None

    def build_phase_summary(self) -> str:
        lines: List[str] = []
        for phase in self.phases:
            lines.append(f"{phase.heading}")
            for task in phase.tasks:
                lines.append(f"  - {task}")
        return "\n".join(lines)

    def build_section_prompt(self, section_title: str) -> str:
        """Compile instructions specific to translating a single section."""
        phase_two = self.get_phase(2)
        lines: List[str] = []
        if self.description:
            lines.append(self.description.strip())
        if phase_two:
            lines.append("\nPhase 2 Directives:")
            for task in phase_two.tasks:
                lines.append(f"- {task}")
        if self.formatting_rules:
            lines.append("\nFormatting Expectations:")
            for rule in self.formatting_rules.values():
                lines.append(f"* {rule.title}")
                for bullet in rule.bullet_points:
                    lines.append(f"  - {bullet}")
        lines.append("\nTranslate the section titled '{title}' into bilingual Markdown with English first, Chinese below, preserving figures, tables, and formulas.".format(title=section_title))
        return "\n".join(lines)


@dataclass
class DocumentSection:
    index: int
    title: str
    level: int
    start_line: int
    end_line: int
    body_lines: List[str]
    paragraph_count: int
    figure_count: int
    table_count: int
    glossary_candidates: Dict[str, str] = field(default_factory=dict)

    def english_heading(self) -> str:
        level = max(1, self.level)
        return f"{'#' * level} {self.title}".strip()

    def english_blocks(self) -> List[str]:
        blocks: List[str] = []
        current: List[str] = []
        for line in self.body_lines:
            if not line.strip():
                if current:
                    blocks.append("\n".join(current).strip())
                    current = []
                continue
            current.append(line.rstrip())
        if current:
            blocks.append("\n".join(current).strip())
        return [block for block in blocks if block]

    def paragraphs(self) -> List[str]:
        paragraphs: List[str] = []
        current: List[str] = []
        for line in self.body_lines:
            stripped = line.strip()
            if not stripped:
                if current:
                    paragraphs.append(" ".join(current).strip())
                    current = []
                continue
            if stripped.startswith('![') or stripped.startswith('|'):
                if current:
                    paragraphs.append(" ".join(current).strip())
                    current = []
                continue
            if stripped.startswith('#'):
                continue
            current.append(stripped)
        if current:
            paragraphs.append(" ".join(current).strip())
        return [para for para in paragraphs if para]


@dataclass
class MarkdownDocument:
    path: Path
    title: str
    sections: List[DocumentSection]
    glossary: Dict[str, str]

    @property
    def total_paragraphs(self) -> int:
        return sum(section.paragraph_count for section in self.sections)

    @property
    def total_figures(self) -> int:
        return sum(section.figure_count for section in self.sections)

    @property
    def total_tables(self) -> int:
        return sum(section.table_count for section in self.sections)


@dataclass
class TranslationResult:
    chinese_title: str
    chinese_paragraphs: List[str]
    raw_payload: Any = None
    used_fallback: bool = False
    error: Optional[str] = None
    glossary_terms: Dict[str, str] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Prompt parser utilities
# ---------------------------------------------------------------------------


class TranslationPromptParser:
    """Parse translation_prompt.md into structured workflow metadata."""

    def __init__(self, prompt_path: Path):
        self.prompt_path = Path(prompt_path)

    def parse(self) -> TranslationPrompt:
        text = self.prompt_path.read_text(encoding="utf-8")
        lines = text.splitlines()
        metadata, offset = self._parse_front_matter(lines)
        phases = self._parse_phases(lines[offset:])
        formatting_rules = self._parse_formatting_rules(lines[offset:])
        return TranslationPrompt(
            name=metadata.get("name"),
            description=metadata.get("description"),
            phases=phases,
            formatting_rules=formatting_rules,
            raw_text=text,
            path=self.prompt_path,
        )

    def _parse_front_matter(self, lines: List[str]) -> Tuple[Dict[str, str], int]:
        metadata: Dict[str, str] = {}
        if not lines:
            return metadata, 0
        if lines[0].strip() != "---":
            return metadata, 0
        idx = 1
        while idx < len(lines) and lines[idx].strip() != "---":
            line = lines[idx]
            if ":" in line:
                key, value = line.split(":", 1)
                metadata[key.strip()] = value.strip()
            idx += 1
        while idx < len(lines) and lines[idx].strip() == "---":
            idx += 1
        return metadata, idx

    def _parse_phases(self, lines: List[str]) -> List[WorkflowPhase]:
        phases: List[WorkflowPhase] = []
        current: Optional[WorkflowPhase] = None
        phase_pattern = re.compile(r"^##\s+Phase\s+(\d+):\s*(.+)$", re.IGNORECASE)
        task_pattern = re.compile(r"^(?:\d+\.\s+|[-*]\s+)(.+)$")

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            match = phase_pattern.match(line)
            if match:
                if current:
                    phases.append(current)
                phase_index = int(match.group(1))
                title_block = match.group(2).strip()
                subtitle = None
                if title_block.endswith(")") and "(" in title_block:
                    paren_index = title_block.rfind("(")
                    subtitle = title_block[paren_index + 1 : -1].strip()
                    title = title_block[:paren_index].strip()
                else:
                    title = title_block
                current = WorkflowPhase(
                    index=phase_index,
                    title=title,
                    subtitle=subtitle,
                    heading=raw_line.strip(),
                )
                continue
            if current and task_pattern.match(line):
                task_text = task_pattern.sub(r"\1", line).strip()
                current.tasks.append(task_text)
        if current:
            phases.append(current)
        return phases

    def _parse_formatting_rules(self, lines: List[str]) -> Dict[str, FormattingRule]:
        rules: Dict[str, FormattingRule] = {}
        inside_core_rules = False
        current_rule: Optional[FormattingRule] = None

        for raw_line in lines:
            stripped = raw_line.strip()
            if not stripped:
                continue
            if stripped.startswith("# Core Rules"):
                inside_core_rules = True
                current_rule = None
                continue
            if inside_core_rules and stripped.startswith("# ") and not stripped.startswith("## "):
                # encountered a new top-level section, stop collecting
                break
            if not inside_core_rules:
                continue
            if stripped.startswith("## "):
                if current_rule:
                    rules[current_rule.title] = current_rule
                title = stripped[3:].strip()
                current_rule = FormattingRule(title=title)
                continue
            if current_rule:
                if stripped.startswith(('-', '*')):
                    current_rule.bullet_points.append(stripped[1:].strip())
                else:
                    current_rule.bullet_points.append(stripped)
        if inside_core_rules and current_rule:
            rules[current_rule.title] = current_rule
        return rules


# ---------------------------------------------------------------------------
# Markdown loader
# ---------------------------------------------------------------------------


class MarkdownDocumentLoader:
    def __init__(self, max_sections: int = 6):
        self.max_sections = max_sections

    def load(self, file_path: Path) -> MarkdownDocument:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Markdown source not found: {file_path}")
        lines = path.read_text(encoding="utf-8").splitlines()
        sections, glossary, document_title = self._split_into_sections(lines)
        sections = self._enforce_section_limit(sections)
        for idx, section in enumerate(sections, start=1):
            section.index = idx
        if not document_title:
            document_title = path.stem
        return MarkdownDocument(path=path, title=document_title, sections=sections, glossary=glossary)

    def prepare_output_skeleton(self, document: MarkdownDocument, output_dir: Optional[Path] = None) -> Path:
        output_directory = Path(output_dir) if output_dir else document.path.parent
        output_directory.mkdir(parents=True, exist_ok=True)
        output_name = f"中英文对照-{document.path.name}"
        output_path = output_directory / output_name
        primary_section = document.sections[0] if document.sections else None
        heading_level = primary_section.level if primary_section else 1
        english_heading = f"{'#' * heading_level} {document.title}".strip()
        chinese_heading_placeholder = f"{'#' * heading_level} {document.title}（待翻译）".strip()
        skeleton_lines = [
            "<!-- Auto-generated bilingual translation skeleton -->",
            english_heading,
            chinese_heading_placeholder,
            "",
        ]
        output_path.write_text("\n".join(skeleton_lines) + "\n", encoding="utf-8")
        return output_path

    # Internal helpers -----------------------------------------------------

    def _split_into_sections(self, lines: List[str]) -> Tuple[List[DocumentSection], Dict[str, str], Optional[str]]:
        sections: List[DocumentSection] = []
        glossary: Dict[str, str] = {}
        document_title: Optional[str] = None

        heading_pattern = re.compile(r"^(#{1,6})\s+(.*)$")
        current_title: Optional[str] = None
        current_level: int = 2
        current_lines: List[str] = []
        current_start_line: int = 1

        def finalize_section(title: Optional[str], level: int, start: int, end: int, body: List[str]) -> None:
            if title is None and not body:
                return
            resolved_title = title or "Section"
            paragraph_count, figure_count, table_count, glossary_entries = self._analyze_body(resolved_title, body)
            section = DocumentSection(
                index=len(sections) + 1,
                title=resolved_title,
                level=max(1, level),
                start_line=start,
                end_line=end,
                body_lines=list(body),
                paragraph_count=paragraph_count,
                figure_count=figure_count,
                table_count=table_count,
                glossary_candidates=glossary_entries,
            )
            sections.append(section)
            glossary.update(glossary_entries)

        for idx, raw_line in enumerate(lines, start=1):
            match = heading_pattern.match(raw_line.strip())
            if match:
                hashes, heading_text = match.groups()
                level = len(hashes)
                if level == 1 and not document_title:
                    document_title = heading_text.strip()
                if level <= 2:
                    if current_title is None and current_lines:
                        finalize_section("Preface", current_level, current_start_line, idx - 1, current_lines)
                        current_lines = []
                    elif current_title is not None:
                        finalize_section(current_title, current_level, current_start_line, idx - 1, current_lines)
                        current_lines = []
                    current_title = heading_text.strip()
                    current_level = level
                    current_start_line = idx
                    continue
            current_lines.append(raw_line)

        # Finalize remaining content
        end_line = len(lines)
        if current_title is None and not sections:
            finalize_section(document_title or "Document", 1, 1, end_line, current_lines)
        else:
            finalize_section(current_title, current_level, current_start_line, end_line, current_lines)

        if not sections and lines:
            paragraph_count, figure_count, table_count, glossary_entries = self._analyze_body(document_title or "Document", lines)
            section = DocumentSection(
                index=1,
                title=document_title or "Document",
                level=1,
                start_line=1,
                end_line=len(lines),
                body_lines=list(lines),
                paragraph_count=paragraph_count,
                figure_count=figure_count,
                table_count=table_count,
                glossary_candidates=glossary_entries,
            )
            sections.append(section)
            glossary.update(glossary_entries)
        return sections, glossary, document_title

    def _analyze_body(self, section_title: str, body_lines: List[str]) -> Tuple[int, int, int, Dict[str, str]]:
        paragraph_count = 0
        figure_count = 0
        table_count = 0
        glossary_entries: Dict[str, str] = {}

        current_paragraph: List[str] = []
        in_table = False
        for line in body_lines:
            stripped = line.strip()
            if not stripped:
                if current_paragraph:
                    paragraph_count += 1
                    current_paragraph = []
                in_table = False
                continue
            if stripped.startswith('!['):
                figure_count += 1
                continue
            if stripped.startswith('|'):
                if not in_table:
                    table_count += 1
                    in_table = True
                continue
            in_table = False
            if stripped.startswith('#'):
                continue
            current_paragraph.append(stripped)
            if current_paragraph:
                # Detect glossary entries in dedicated sections
                lowered_title = section_title.lower()
                if ("glossary" in lowered_title or "术语" in section_title) and stripped.startswith(('-', '*')):
                    entry_line = stripped[1:].strip()
                    term, definition = self._split_glossary_entry(entry_line)
                    if term:
                        glossary_entries[term] = definition
        if current_paragraph:
            paragraph_count += 1
        return paragraph_count, figure_count, table_count, glossary_entries

    def _split_glossary_entry(self, text: str) -> Tuple[str, str]:
        separators = [":", "-", "—", "–"]
        for sep in separators:
            if sep in text:
                term, definition = text.split(sep, 1)
                return term.strip(), definition.strip()
        return text.strip(), ""

    def _enforce_section_limit(self, sections: List[DocumentSection]) -> List[DocumentSection]:
        if len(sections) <= self.max_sections:
            return sections
        merged_sections = list(sections)
        while len(merged_sections) > self.max_sections:
            idx_to_merge = self._find_merge_candidate(merged_sections)
            merged = self._merge_sections(merged_sections[idx_to_merge], merged_sections[idx_to_merge + 1])
            merged_sections[idx_to_merge : idx_to_merge + 2] = [merged]
        for idx, section in enumerate(merged_sections, start=1):
            section.index = idx
        return merged_sections

    def _find_merge_candidate(self, sections: List[DocumentSection]) -> int:
        min_weight = float("inf")
        min_index = 0
        for idx in range(len(sections) - 1):
            weight = sections[idx].paragraph_count + sections[idx + 1].paragraph_count
            if weight < min_weight:
                min_weight = weight
                min_index = idx
        return min_index

    def _merge_sections(self, left: DocumentSection, right: DocumentSection) -> DocumentSection:
        merged_title = f"{left.title} + {right.title}"
        merged_body = list(left.body_lines)
        if merged_body and merged_body[-1].strip():
            merged_body.append("")
        merged_body.extend(right.body_lines)
        paragraph_count = left.paragraph_count + right.paragraph_count
        figure_count = left.figure_count + right.figure_count
        table_count = left.table_count + right.table_count
        glossary_entries = {**left.glossary_candidates, **right.glossary_candidates}
        return DocumentSection(
            index=left.index,
            title=merged_title,
            level=min(left.level, right.level),
            start_line=left.start_line,
            end_line=right.end_line,
            body_lines=merged_body,
            paragraph_count=paragraph_count,
            figure_count=figure_count,
            table_count=table_count,
            glossary_candidates=glossary_entries,
        )


# ---------------------------------------------------------------------------
# Translation API client
# ---------------------------------------------------------------------------


@dataclass
class TranslationAPISettings:
    url: Optional[str]
    api_key: Optional[str]
    model: Optional[str]
    timeout: int
    max_retries: int
    retry_delay: int
    extra_headers: Dict[str, str] = field(default_factory=dict)


def load_translation_settings(env_path: Optional[Path] = None) -> TranslationAPISettings:
    """Load translation API settings from the repository .env file."""
    path = Path(env_path) if env_path else Path(__file__).parent / ".env"
    defaults: Dict[str, Optional[str]] = {
        "TRANSLATION_API_URL": None,
        "TRANSLATION_API_KEY": None,
        "TRANSLATION_API_MODEL": None,
        "TRANSLATION_API_TIMEOUT": "60",
        "TRANSLATION_API_MAX_RETRIES": "3",
        "TRANSLATION_API_RETRY_DELAY": "2",
        "TRANSLATION_API_EXTRA_HEADERS": None,
    }
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            if '=' not in stripped:
                continue
            key, value = stripped.split('=', 1)
            key = key.strip()
            value = value.strip()
            if key in defaults:
                defaults[key] = value or None
    extra_headers: Dict[str, str] = {}
    if defaults["TRANSLATION_API_EXTRA_HEADERS"]:
        try:
            extra_headers = json.loads(defaults["TRANSLATION_API_EXTRA_HEADERS"] or "{}")
            if not isinstance(extra_headers, dict):
                extra_headers = {}
        except json.JSONDecodeError:
            extra_headers = {}
    timeout = int(defaults["TRANSLATION_API_TIMEOUT"] or 60)
    max_retries = int(defaults["TRANSLATION_API_MAX_RETRIES"] or 3)
    retry_delay = int(defaults["TRANSLATION_API_RETRY_DELAY"] or 2)
    return TranslationAPISettings(
        url=defaults["TRANSLATION_API_URL"],
        api_key=defaults["TRANSLATION_API_KEY"],
        model=defaults["TRANSLATION_API_MODEL"],
        timeout=timeout,
        max_retries=max_retries,
        retry_delay=retry_delay,
        extra_headers=extra_headers,
    )


class TranslationAPIClient:
    def __init__(self, settings: TranslationAPISettings):
        self.settings = settings

    def is_configured(self) -> bool:
        return bool(self.settings.url)

    def translate_section(
        self,
        section: DocumentSection,
        prompt: TranslationPrompt,
        content_blocks: List[str],
        document_metadata: Dict[str, Any],
    ) -> TranslationResult:
        if not self.settings.url:
            raise TranslationAPIConfigurationError("Translation API URL is not configured")
        payload = self._build_payload(section, prompt, content_blocks, document_metadata)
        headers = self._build_headers()
        last_error: Optional[Exception] = None
        for attempt in range(self.settings.max_retries):
            try:
                response = requests.post(
                    self.settings.url,
                    headers=headers,
                    json=payload,
                    timeout=self.settings.timeout,
                )
                if response.status_code >= 500:
                    raise TranslationAPIError(f"Server error: {response.status_code}")
                if response.status_code >= 400:
                    raise TranslationAPIError(
                        f"Client error: {response.status_code} - {response.text.strip()}"
                    )
                data = response.json()
                return self._extract_translation(section, content_blocks, data)
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = exc
                if attempt < self.settings.max_retries - 1:
                    time.sleep(self.settings.retry_delay)
                    continue
                raise TranslationAPIError("Translation API request failed after retries") from exc
            except requests.RequestException as exc:
                raise TranslationAPIError(f"Unexpected request error: {exc}") from exc
            except json.JSONDecodeError as exc:
                last_error = exc
                if attempt < self.settings.max_retries - 1:
                    time.sleep(self.settings.retry_delay)
                    continue
                raise TranslationAPIError("Translation API returned invalid JSON") from exc
            except TranslationAPIError:
                raise
        if last_error:
            raise TranslationAPIError(str(last_error))
        raise TranslationAPIError("Translation API request failed")

    def _build_payload(
        self,
        section: DocumentSection,
        prompt: TranslationPrompt,
        content_blocks: List[str],
        document_metadata: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "prompt": prompt.build_section_prompt(section.title),
            "section": {
                "index": section.index,
                "title": section.title,
                "level": section.level,
                "stats": {
                    "paragraphs": section.paragraph_count,
                    "figures": section.figure_count,
                    "tables": section.table_count,
                },
            },
            "document": {
                "title": document_metadata.get("title"),
                "filename": document_metadata.get("filename"),
                "total_sections": document_metadata.get("total_sections"),
            },
            "blocks": content_blocks,
        }
        if prompt.formatting_rules:
            payload["formatting"] = {
                rule.title: rule.bullet_points for rule in prompt.formatting_rules.values()
            }
        if document_metadata.get("glossary"):
            payload["glossary"] = document_metadata["glossary"]
        if self.settings.model:
            payload["model"] = self.settings.model
        return payload

    def _build_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            **self.settings.extra_headers,
        }
        if self.settings.api_key:
            headers.setdefault("Authorization", f"Bearer {self.settings.api_key}")
        return headers

    def _extract_translation(
        self,
        section: DocumentSection,
        content_blocks: List[str],
        response_json: Any,
    ) -> TranslationResult:
        payload = response_json
        if isinstance(payload, dict) and "data" in payload and isinstance(payload["data"], dict):
            payload = payload["data"]
        translations: Optional[List[str]] = None
        chinese_title: Optional[str] = None
        glossary_terms: Dict[str, str] = {}

        if isinstance(payload, dict):
            potential_lists = [
                payload.get("translations"),
                payload.get("translation"),
                payload.get("outputs"),
                payload.get("result"),
            ]
            for candidate in potential_lists:
                if isinstance(candidate, list) and all(isinstance(item, str) for item in candidate):
                    translations = [item.strip() for item in candidate]
                    break
            if translations is None:
                for key in ("translation", "result", "output"):
                    candidate = payload.get(key)
                    if isinstance(candidate, str) and candidate.strip():
                        translations = [seg.strip() for seg in candidate.split("\n\n") if seg.strip()]
                        break
            for key in ("title", "title_translation", "section_title_cn"):
                value = payload.get(key)
                if isinstance(value, str) and value.strip():
                    chinese_title = value.strip()
                    break
                if isinstance(value, list) and value:
                    chinese_title = str(value[0]).strip()
                    break
            glossary_candidate = payload.get("glossary")
            if isinstance(glossary_candidate, dict):
                glossary_terms = {str(k): str(v) for k, v in glossary_candidate.items()}
        elif isinstance(payload, list) and all(isinstance(item, str) for item in payload):
            translations = [item.strip() for item in payload]

        if translations is None and isinstance(response_json, dict) and "choices" in response_json:
            choice_texts: List[str] = []
            for choice in response_json["choices"]:
                if isinstance(choice, dict):
                    if "message" in choice and isinstance(choice["message"], dict):
                        content = choice["message"].get("content")
                        if isinstance(content, str) and content.strip():
                            choice_texts.append(content.strip())
                    elif "text" in choice and isinstance(choice["text"], str):
                        choice_texts.append(choice["text"].strip())
            if choice_texts:
                joined = "\n\n".join(choice_texts)
                translations = [seg.strip() for seg in joined.split("\n\n") if seg.strip()]

        if translations is None:
            raise TranslationAPIError("Translation API response missing translations field")

        if len(translations) < len(content_blocks):
            deficit = len(content_blocks) - len(translations)
            translations.extend(["（缺少翻译段落）"] * deficit)
        elif len(translations) > len(content_blocks):
            translations = translations[: len(content_blocks)]

        if not chinese_title:
            chinese_title = f"{section.title}（译文）"

        return TranslationResult(
            chinese_title=chinese_title,
            chinese_paragraphs=translations,
            raw_payload=response_json,
            glossary_terms=glossary_terms,
        )


# ---------------------------------------------------------------------------
# Section translator orchestrating API + fallback
# ---------------------------------------------------------------------------


class SectionTranslator:
    def __init__(self, api_client: TranslationAPIClient):
        self.api_client = api_client

    def translate(
        self,
        section: DocumentSection,
        prompt: TranslationPrompt,
        document_metadata: Dict[str, Any],
    ) -> TranslationResult:
        content_blocks = section.english_blocks()
        if not content_blocks:
            return TranslationResult(
                chinese_title=f"{section.title}（无正文）",
                chinese_paragraphs=[],
                used_fallback=True,
                error="Section contains no translatable content",
            )
        try:
            result = self.api_client.translate_section(section, prompt, content_blocks, document_metadata)
            result.used_fallback = False
            return result
        except TranslationAPIError as exc:
            return self._fallback(section, content_blocks, str(exc))

    def _fallback(self, section: DocumentSection, content_blocks: List[str], error_message: str) -> TranslationResult:
        chinese_paragraphs = [
            f"（翻译失败：{error_message}。请参考对应的英文原文。）" for _ in content_blocks
        ]
        return TranslationResult(
            chinese_title=f"{section.title}（翻译失败）",
            chinese_paragraphs=chinese_paragraphs,
            used_fallback=True,
            error=error_message,
        )


# ---------------------------------------------------------------------------
# Reporting utilities
# ---------------------------------------------------------------------------


class StructureReporter:
    def __init__(self, document: MarkdownDocument):
        self.document = document

    def render(self) -> str:
        sections = self.document.sections
        lines = [
            f"Document: {self.document.path.name} - Total {len(sections)} sections (max 6)",
        ]
        for section in sections:
            lines.append(
                f"Section {section.index}: {section.title} [Lines: {section.start_line}-{section.end_line}] - "
                f"{section.paragraph_count} para, {section.figure_count} fig, {section.table_count} tables"
            )
        lines.append(f"Est. time: {self._estimate_minutes()} min")
        return "\n".join(lines)

    def _estimate_minutes(self) -> int:
        base_minutes = max(1, self.document.total_paragraphs // 20)
        figure_minutes = max(0, self.document.total_figures // 5)
        table_minutes = self.document.total_tables
        return max(3, base_minutes + figure_minutes + table_minutes)


class OutputWriter:
    def __init__(self, output_path: Path):
        self.output_path = output_path

    def append_section(
        self,
        section: DocumentSection,
        translation: TranslationResult,
    ) -> None:
        with self.output_path.open("a", encoding="utf-8") as handle:
            if section.index > 1:
                handle.write("\n---\n\n")
            english_heading = section.english_heading()
            chinese_heading = f"{'#' * max(1, section.level)} {translation.chinese_title}".strip()
            handle.write(f"{english_heading}\n")
            handle.write(f"{chinese_heading}\n\n")
            english_blocks = section.english_blocks()
            chinese_blocks = translation.chinese_paragraphs
            for idx, block in enumerate(english_blocks):
                handle.write(block.strip() + "\n\n")
                chinese = chinese_blocks[idx] if idx < len(chinese_blocks) else "（缺少对应翻译）"
                handle.write(chinese.strip() + "\n\n")
            if translation.used_fallback and translation.error:
                handle.write(f"> 翻译API错误: {translation.error}\n\n")

    def append_final_summary(
        self,
        summary_text: str,
    ) -> None:
        with self.output_path.open("a", encoding="utf-8") as handle:
            handle.write("\n---\n\n")
            handle.write(summary_text.strip() + "\n")


# ---------------------------------------------------------------------------
# Workflow engine
# ---------------------------------------------------------------------------


class TranslationWorkflowEngine:
    def __init__(
        self,
        prompt_path: Path,
        api_settings: Optional[TranslationAPISettings] = None,
        max_sections: int = 6,
    ):
        self.prompt_parser = TranslationPromptParser(prompt_path)
        self.loader = MarkdownDocumentLoader(max_sections=max_sections)
        self.api_client = TranslationAPIClient(api_settings or load_translation_settings())
        self.section_translator = SectionTranslator(self.api_client)

    def run(
        self,
        markdown_path: Path,
        output_dir: Optional[Path] = None,
        allow_large_document: bool = False,
    ) -> Dict[str, Any]:
        document = self.loader.load(markdown_path)
        if document.total_paragraphs > 500 and not allow_large_document:
            raise LargeDocumentError(
                f"Document contains {document.total_paragraphs} paragraphs which exceeds the 500 paragraph limit"
            )
        prompt = self.prompt_parser.parse()
        output_path = self.loader.prepare_output_skeleton(document, output_dir)
        writer = OutputWriter(output_path)

        reporter = StructureReporter(document)
        analysis_report = reporter.render()
        print(analysis_report)

        glossary = document.glossary.copy()
        translation_results: List[TranslationResult] = []

        for section in document.sections:
            print(f"Translating Section {section.index}/{len(document.sections)}: {section.title}")
            metadata = {
                "title": document.title,
                "filename": document.path.name,
                "total_sections": len(document.sections),
                "glossary": glossary,
            }
            translation = self.section_translator.translate(section, prompt, metadata)
            translation_results.append(translation)
            if translation.glossary_terms:
                glossary.update(translation.glossary_terms)
                section_glossaries[section.title] = translation.glossary_terms
            writer.append_section(section, translation)
            print(
                f"✓ Section {section.index} done: {section.paragraph_count} para, {section.figure_count} fig, "
                f"{section.table_count} tables - Written to file"
            )

        final_summary = self._build_final_summary(document, translation_results, glossary)
        writer.append_final_summary(final_summary)
        print(final_summary)

        return {
            "analysis_report": analysis_report,
            "output_path": str(output_path),
            "glossary": glossary,
            "used_fallback": any(result.used_fallback for result in translation_results),
        }

    def _build_final_summary(
        self,
        document: MarkdownDocument,
        translation_results: Iterable[TranslationResult],
        glossary: Dict[str, str],
    ) -> str:
        lines = ["# Final Summary", ""]
        lines.append(f"Total sections: {len(document.sections)}")
        lines.append(f"Total paragraphs: {document.total_paragraphs}")
        lines.append(f"Figures: {document.total_figures}")
        lines.append(f"Tables: {document.total_tables}")
        fallback_sections = sum(1 for result in translation_results if result.used_fallback)
        if fallback_sections:
            lines.append(f"Sections with fallback translations: {fallback_sections}")
        lines.append("")
        lines.append("## Key Terms Glossary")
        if glossary:
            for term in sorted(glossary.keys()):
                definition = glossary[term]
                if definition:
                    lines.append(f"- {term}: {definition}")
                else:
                    lines.append(f"- {term}")
        else:
            lines.append("- No glossary entries detected")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def _build_arg_parser():
    import argparse

    parser = argparse.ArgumentParser(description="Run the translation workflow for a Markdown document")
    parser.add_argument("markdown", type=Path, help="Path to the Markdown file to translate")
    parser.add_argument(
        "--prompt",
        type=Path,
        default=Path(__file__).parent / "translation_prompt.md",
        help="Path to the translation prompt Markdown file",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional output directory for the bilingual Markdown file",
    )
    parser.add_argument(
        "--allow-large-document",
        action="store_true",
        help="Allow processing documents with more than 500 paragraphs",
    )
    return parser


def main() -> None:
    parser = _build_arg_parser()
    args = parser.parse_args()
    api_settings = load_translation_settings()
    engine = TranslationWorkflowEngine(prompt_path=args.prompt, api_settings=api_settings)
    engine.run(args.markdown, output_dir=args.output_dir, allow_large_document=args.allow_large_document)


if __name__ == "__main__":
    try:
        main()
    except LargeDocumentError as exc:
        print(f"❌ {exc}")
        raise SystemExit(1)
    except TranslationWorkflowError as exc:
        print(f"❌ Translation workflow error: {exc}")
        raise SystemExit(1)
    except KeyboardInterrupt:
        print("⚠️  Operation cancelled by user")
        raise SystemExit(130)
