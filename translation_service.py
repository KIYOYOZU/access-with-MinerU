import os
import re
from typing import List, Optional, Tuple

try:
    from googletrans import Translator as _GTTranslator  # type: ignore
except Exception:  # pragma: no cover - graceful optional dependency
    _GTTranslator = None  # type: ignore


class SimpleTranslator:
    """A thin wrapper around googletrans with graceful fallback.

    If googletrans is not available or translation fails, returns the original text.
    """

    def __init__(self, src: str = "auto", dest: str = "zh-cn") -> None:
        self.src = src
        self.dest = dest
        self._translator = _GTTranslator() if _GTTranslator else None

    def translate_text(self, text: str) -> str:
        if not text.strip():
            return text
        if not self._translator:
            return text  # fallback: no-op
        try:
            # googletrans handles up to certain sizes; translate chunk by chunk if necessary
            # Here we keep it simple per paragraph/line usage, so single call is fine
            result = self._translator.translate(text, src=self.src, dest=self.dest)
            return getattr(result, "text", text)
        except Exception:
            return text


_MATH_PATTERN = re.compile(r"(\${1,2})(.+?)\1", re.DOTALL)


def _mask_math(text: str) -> Tuple[str, List[str]]:
    """Replace LaTeX math segments with placeholders to avoid translation, return masked text and placeholders."""
    placeholders: List[str] = []

    def repl(match: re.Match) -> str:
        placeholders.append(match.group(0))
        return f"[[MATH_{len(placeholders)-1}]]"

    masked = _MATH_PATTERN.sub(repl, text)
    return masked, placeholders


def _unmask_math(text: str, placeholders: List[str]) -> str:
    for idx, val in enumerate(placeholders):
        text = text.replace(f"[[MATH_{idx}]]", val)
    return text


def make_bilingual_markdown(md_text: str, translator: Optional[SimpleTranslator] = None) -> str:
    """Create bilingual (EN first, then ZH) markdown from a single markdown document.

    Rules followed (simplified):
    - Keep code blocks as-is
    - Duplicate images in both language sections
    - Headings: EN heading first, Chinese translation below with same level
    - Paragraphs: EN paragraph followed by Chinese translation
    - Math ($..$ or $$..$$) segments are preserved (not translated)
    """
    if translator is None:
        translator = SimpleTranslator()

    lines = md_text.splitlines()
    out: List[str] = []
    in_code = False
    para_buf: List[str] = []

    def flush_paragraph():
        if not para_buf:
            return
        text = "\n".join(para_buf).strip("\n")
        out.append(text)
        # translate paragraph preserving math
        masked, holders = _mask_math(text)
        zh = translator.translate_text(masked)
        zh = _unmask_math(zh, holders)
        out.append("")
        out.append(zh)
        out.append("")
        para_buf.clear()

    heading_re = re.compile(r"^(#{1,6})\s+(.*)$")
    image_re = re.compile(r"^!\[.*?\]\(.*?\)")

    for line in lines:
        if line.strip().startswith("```"):
            # entering or leaving code block
            flush_paragraph()
            in_code = not in_code
            out.append(line)
            continue
        if in_code:
            out.append(line)
            continue

        m = heading_re.match(line)
        if m:
            flush_paragraph()
            level, title = m.group(1), m.group(2)
            out.append(f"{level} {title}")
            zh_title = translator.translate_text(title)
            out.append(f"{level} {zh_title}")
            out.append("")
            continue

        if not line.strip():
            flush_paragraph()
            out.append("")
            continue

        if image_re.match(line):
            flush_paragraph()
            # EN section
            out.append(line)
            out.append("")
            # CN section (duplicate image line)
            out.append(line)
            out.append("")
            continue

        # default: accumulate into paragraph
        para_buf.append(line)

    flush_paragraph()

    return "\n".join(out).strip() + "\n"


def translate_file_to_bilingual(input_md_path: str, output_md_path: Optional[str] = None,
                                 translator: Optional[SimpleTranslator] = None) -> str:
    """Translate a markdown file into bilingual format and write to file.

    Returns the output file path.
    """
    if translator is None:
        translator = SimpleTranslator()

    with open(input_md_path, "r", encoding="utf-8") as f:
        content = f.read()

    bilingual = make_bilingual_markdown(content, translator)

    if output_md_path is None:
        base_dir = os.path.dirname(input_md_path)
        base_name = os.path.basename(input_md_path)
        output_md_path = os.path.join(base_dir, f"中英文对照-{base_name}")

    with open(output_md_path, "w", encoding="utf-8") as f:
        f.write(bilingual)

    return output_md_path
