from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from heizlastrechner.adapters.exporters.markdown import build_report_md
from heizlastrechner.model import CalculationParams, Project


def _latex_math_to_html(text: str) -> str:
    text = text.replace("\\Phi", "Φ")
    text = text.replace("\\Sigma", "Σ")
    text = text.replace("\\Delta", "Δ")
    text = text.replace("\\theta", "θ")
    text = re.sub(r"_\{([^}]+)\}", r"<sub>\1</sub>", text)
    text = re.sub(r"(?<!su)_([a-zA-Z0-9]+)(?!>)", r"<sub>\1</sub>", text)
    text = re.sub(r"\^\{([^}]+)\}", r"<sup>\1</sup>", text)
    text = re.sub(r"(?<!\w)\^([-0-9]+)(?!>)", r"<sup>\1</sup>", text)
    text = re.sub(r"\$([^$]+?)\$", r"\1", text)
    return text


def export_pdf(md_content: str, output_path: str | Path) -> None:
    try:
        import markdown
        from weasyprint import HTML
    except ImportError as e:
        raise RuntimeError(
            "PDF export requires optional dependencies. Install with:\n"
            "  pip install heizlastrechner[pdf]\n"
            "Then install system dependencies for weasyprint if needed."
        ) from e

    md_fixed = _latex_math_to_html(md_content)
    html_body = markdown.markdown(
        md_fixed,
        extensions=["tables", "nl2br"],
    )
    output_path = Path(output_path)
    doc = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8"/>
<title>Heizlastberechnung</title>
<style>
  @page {{ size: A4 landscape; margin: 1.5cm; }}
  body {{ font-family: sans-serif; font-size: 10pt; line-height: 1.35; color: #222; }}
  h1 {{ font-size: 14pt; margin-top: 0.5em; margin-bottom: 0.3em; }}
  h1:not(:first-of-type) {{ page-break-before: always; }}
  h2 {{ font-size: 12pt; margin-top: 0.6em; margin-bottom: 0.25em; }}
  h3 {{ font-size: 11pt; margin-top: 0.4em; margin-bottom: 0.2em; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 0.4em 0; }}
  th, td {{ border: 1px solid #333; padding: 0.2em 0.4em; text-align: left; }}
  th {{ background: #eee; font-weight: bold; }}
  tr:nth-child(even) {{ background: #f9f9f9; }}
  hr {{ margin: 0.6em 0; border: none; border-top: 1px solid #ccc; }}
  p {{ margin: 0.4em 0; }}
  sub {{ font-size: 0.85em; vertical-align: sub; line-height: 0; }}
  sup {{ font-size: 0.85em; vertical-align: super; line-height: 0; }}
</style>
</head>
<body>
{html_body}
</body>
</html>
"""
    base = output_path.parent if output_path.parent else Path(".")
    html_doc = HTML(string=doc, base_url=str(base.resolve()))
    out_dir = output_path.parent if output_path.parent else Path(".")
    with tempfile.NamedTemporaryFile(suffix=".pdf", dir=out_dir, delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        html_doc.write_pdf(target=tmp_path)
        os.replace(tmp_path, output_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


class PdfExporter:
    def export(
        self,
        project: Project,
        output_path: Path | str,
        params: CalculationParams,
        *,
        include_room_pages: bool = True,
    ) -> None:
        md = build_report_md(
            project,
            params,
            include_room_pages=include_room_pages,
        )
        export_pdf(md, output_path)
