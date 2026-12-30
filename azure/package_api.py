"""Build the deployment zip: api/ at the zip root, plus the brief schema; no tests or local settings."""
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {"tests", "__pycache__", ".venv", ".python_packages", "schemas"}
SKIP_FILES = {"local.settings.json", "local.settings.example.json", "README.md", ".funcignore"}

with zipfile.ZipFile(sys.argv[1], "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted((ROOT / "api").rglob("*")):
        rel = p.relative_to(ROOT / "api")
        if p.is_file() and not SKIP_DIRS & set(rel.parts) and p.name not in SKIP_FILES:
            z.write(p, rel.as_posix())
    z.write(ROOT / "schemas" / "sales_case_brief.schema.json", "schemas/sales_case_brief.schema.json")
    print(f"Packaged {len(z.namelist())} files")
