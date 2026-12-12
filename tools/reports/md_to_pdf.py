"""Teslim raporlarını Markdown'dan PDF'e çevirir (yönerge §8: PDF raporlar).

    uv run --no-project --with markdown python tools/reports/md_to_pdf.py

Markdown → HTML (python-markdown, tablolar) → PDF (Google Chrome headless). Kaynak
Markdown dosyaları değişmez; PDF'ler aynı klasöre, yönergedeki adlarla yazılır.
"""

# ruff: noqa: E501 — HTML/CSS şablon satırları tek satırda okunur kalsın

import html
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[2]
CHROME = (
    shutil.which("google-chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)

# kaynak Markdown → PDF adı
DOCS = {
    "02_Test_Planning/Test_Plan.md": "02_Test_Planning/Software_Test_Plan.pdf",
    "04_Static_Verification/Code_Review_Report.md": "04_Static_Verification/Code_Review_Report.pdf",
    "04_Static_Verification/Static_Analysis_Report.md": "04_Static_Verification/Static_Analysis_Report.pdf",
    "05_Dynamic_Testing/Unit_Test_Report.md": "05_Dynamic_Testing/Unit_Test_Report.pdf",
    "05_Dynamic_Testing/Integration_Test_Report.md": "05_Dynamic_Testing/Integration_Test_Report.pdf",
    "05_Dynamic_Testing/System_Test_Report.md": "05_Dynamic_Testing/System_Test_Report.pdf",
    "05_Dynamic_Testing/CI_Report.md": "05_Dynamic_Testing/CI_Report.pdf",
    "06_Validation/UAT_Report.md": "06_Validation/UAT_Report.pdf",
    "06_Validation/UAT_Guide.md": "06_Validation/UAT_Guide.pdf",
    "06_Validation/Usability_Test.md": "06_Validation/Usability_Test.pdf",
    "07_Defect_Management/Change_Request.md": "07_Defect_Management/Change_Request.pdf",
    "07_Defect_Management/Regression_Test_Report.md": "07_Defect_Management/Regression_Test_Report.pdf",
    "08_Final_Assessment/Quality_Metrics_Report.md": "08_Final_Assessment/Quality_Metrics_Report.pdf",
    "08_Final_Assessment/VV_Summary_Report.md": "08_Final_Assessment/VV_Summary_Report.pdf",
    "08_Final_Assessment/Individual_Contributions.md": "08_Final_Assessment/Individual_Contributions.pdf",
    "08_Final_Assessment/AI_Usage_Declaration.md": "08_Final_Assessment/AI_Usage_Declaration.pdf",
}

CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; font-size: 10pt; line-height: 1.4; color: #111; }
h1 { font-size: 17pt; border-bottom: 2px solid #2f5597; padding-bottom: 4px; }
h2 { font-size: 13pt; color: #2f5597; margin-top: 18px; }
h3 { font-size: 11pt; }
table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 8.5pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #999; padding: 3px 5px; vertical-align: top; text-align: left; word-break: break-word; }
th { background: #ddebf7; }
code { font-family: Menlo, monospace; font-size: 8pt; background: #f2f2f2; padding: 0 2px; }
pre { background: #f2f2f2; padding: 6px; font-size: 8pt; white-space: pre-wrap; }
blockquote { border-left: 3px solid #999; margin: 6px 0; padding: 2px 10px; color: #333; background: #fafafa; }
.footer { margin-top: 24px; font-size: 7.5pt; color: #666; }
"""


def render(md_path: Path, pdf_path: Path, tmp: Path) -> None:
    text = md_path.read_text(encoding="utf-8")
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    title = html.escape(text.splitlines()[0].lstrip("# ").strip())
    page = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>{title}</title>
<style>{CSS}</style></head><body>{body}
<div class="footer">AIVO · Yazılım Doğrulama ve Geçerleme Final Projesi · kaynak: {md_path.relative_to(ROOT)}</div></body></html>"""
    html_file = tmp / (md_path.stem + ".html")
    html_file.write_text(page, encoding="utf-8")
    subprocess.run(  # noqa: S603 — sabit komut, yerel dosyalar
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_file.as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        for src, dst in DOCS.items():
            render(ROOT / src, ROOT / dst, Path(t))
            print(f"{dst} ({(ROOT / dst).stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
