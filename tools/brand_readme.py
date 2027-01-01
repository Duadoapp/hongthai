"""用目前的品牌設定更新根目錄 README，切回舊名也跑同一支。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hongthai.brand import render_readme  # noqa: E402

if __name__ == "__main__":
    path = ROOT / "README.md"
    path.write_text(render_readme(path.read_text("utf-8")), encoding="utf-8")
