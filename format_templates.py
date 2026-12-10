
from pathlib import Path
import re

from jinja2 import Environment

TEMPLATE_DIR = Path("typetrack_ui/templates/tt")
env = Environment()


def format_template(source):
    # Separate adjacent tags without modifying Jinja expressions.
    source = re.sub(r">\s*<", ">\n<", source)
    source = re.sub(r"%}\s*<", "%}\n<", source)
    source = re.sub(r">\s*{%", ">\n{%", source)
    source = re.sub(r"%}\s*{%", "%}\n{%", source)

    return source.strip() + "\n"


for path in TEMPLATE_DIR.glob("*.html"):
    original = path.read_text(encoding="utf-8")

    try:
        env.parse(original)

        formatted = format_template(original)

        # Validate before saving.
        env.parse(formatted)

        path.write_text(formatted, encoding="utf-8")

        print(f"[PASS] {path.name}")

    except Exception as error:
        print(f"[SKIPPED] {path.name}: {error}")

print("\nFormatting complete.")
