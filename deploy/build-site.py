"""手順書 site/index.html を site/index.template.html から作る。

開催ごとの値 (プロジェクト・バケット・人数) は deploy/common.sh を正本にし、ここで埋め込む。
スクリーンショットは 1 ファイルで配れるよう base64 で埋め込む。

  python3 deploy/build-site.py
"""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = (ROOT / "deploy" / "common.sh").read_text(encoding="utf-8")


def conf(name: str) -> str:
    """common.sh の NAME=${NAME:-既定値} から既定値を読む。"""
    return re.search(rf"^{name}=\$\{{{name}:-([^}}]+)\}}", COMMON, re.M).group(1)


def shot(name: str, alt: str) -> str:
    """site/ の画像を手順書に埋め込む (手順書は 1 ファイルで配るため)。"""
    data = base64.b64encode((ROOT / "site" / name).read_bytes()).decode()
    mime = "image/png" if name.endswith(".png") else "image/jpeg"
    return f'<img class="shot" src="data:{mime};base64,{data}" alt="{alt}" loading="lazy">'


projects = re.search(r"^PROJECTS=\(\$\{PROJECTS:-([^}]+)\}\)", COMMON, re.M).group(1).split()
vals = {
    "PROJECTS_JS": json.dumps(projects),
    "PER_PROJECT": conf("PER_PROJECT"),
    "TOTAL": conf("TOTAL"),
    "BUCKET": conf("BUCKET"),
    "EXPLORER_IMG": shot("explorer.jpg", "エクスプローラーの開き方"),
}

out = (ROOT / "site" / "index.template.html").read_text(encoding="utf-8")
out = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: vals[m.group(1)], out)
left = re.findall(r"\{\{[^}]*\}\}", out)
assert not left, f"置き換えていない値があります: {left}"
(ROOT / "site" / "index.html").write_text(out, encoding="utf-8")
print("site/index.html を更新しました", len(out.encode()), "bytes")
