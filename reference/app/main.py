"""360 度ツッコミ & 裏どり図解シミュレーター (講師用の参照実装)。

日本語 2.まで終わった状態の完成形。参加者には配らず、事前検証と講師デモの予備に使う。
- Vertex AI (ADC) 経由で Gemini を呼ぶ。API キーは使わない。
- 1 回目の呼び出し: Google 検索グラウンディングで裏どり (ファクトチェッカー)
- 2 回目の呼び出し: 4 視点の議論・改善案・図解データを JSON で生成 (ツールなし)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

HERE = Path(__file__).parent
LOCAL_DATA = HERE.parent.parent / "data"
BUCKET = os.environ.get("DATA_BUCKET", "antigravity-handson-2026")
MODEL = os.environ.get("MODEL", "gemini-4-hydrogen")
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "global")
THINKING = os.environ.get("THINKING_LEVEL", "low")  # 待ち時間を短くする。空にするとモデル既定

app = FastAPI(title="360 度ツッコミ & 裏どり図解シミュレーター")

_client = None


def get_client():
    """Vertex AI の genai クライアント (ADC)。テストでは差し替える。"""
    global _client
    if _client is None:
        from google import genai

        _client = genai.Client(
            vertexai=True,
            project=os.environ.get("GOOGLE_CLOUD_PROJECT"),
            location=LOCATION,
        )
    return _client


def read_data(name: str) -> str:
    """GCS から読む。読めなければローカルの data/ を使う。"""
    try:
        from google.cloud import storage

        blob = storage.Client().bucket(BUCKET).blob(name)
        return blob.download_as_text(encoding="utf-8")
    except Exception:
        return (LOCAL_DATA / name).read_text(encoding="utf-8")


# ---------- 出力スキーマ ----------

class Persona(BaseModel):
    role: str = Field(description="決裁者／現場代表／法務・セキュリティ／ファクトチェッカー")
    icon: str = Field(description="絵文字 1 文字")
    tsukkomi: list[str] = Field(description="辛口のツッコミ 2〜3 個。口調はその人らしく")
    verdict: str = Field(description="このままだと賛成か反対か、一言で")


class Fact(BaseModel):
    claim: str = Field(description="裏どりした事実・相場・統計 (数字を含める)")
    source_no: int = Field(description="参照元リストの番号。該当なしは 0")
    confidence: str = Field(description="高／中／低")


class Step(BaseModel):
    label: str


class CostItem(BaseModel):
    label: str
    cost_yen_per_year: int
    benefit_yen_per_year: int


class Risk(BaseModel):
    risk: str
    likelihood: int = Field(description="1〜3")
    impact: int = Field(description="1〜3")
    mitigation: str


class QA(BaseModel):
    asked_by: str
    q: str
    a: str


class PilotTask(BaseModel):
    phase: str
    start_week: int
    weeks: int
    task: str
    kpi: str


class Brief(BaseModel):
    title: str
    one_liner: str = Field(description="改善後の企画を 1 文で")
    personas: list[Persona]
    facts: list[Fact]
    improved_points: list[str] = Field(description="弱点を補強した改善ポイント 3〜5 個")
    before: list[Step] = Field(description="今の流れ 3〜5 ステップ")
    after: list[Step] = Field(description="改善後の流れ 3〜5 ステップ")
    cost_benefit: list[CostItem]
    payback_months: int
    risks: list[Risk]
    persuasion: list[str] = Field(description="慎重派の上司を説得する比較ポイント 3〜4 個")
    qa: list[QA] = Field(description="会議で飛んでくる鋭い想定 Q&A を 10 個")
    pilot: list[PilotTask] = Field(description="1 部署で試すスモールスタート工程 4〜6 個")


class BriefRequest(BaseModel):
    text: str


# ---------- Gemini 呼び出し ----------

def _thinking():
    from google.genai import types

    return types.ThinkingConfig(thinking_level=THINKING) if THINKING else None


def fact_check(text: str) -> tuple[str, list[dict[str, str]]]:
    """Google 検索グラウンディングで裏どりする。本文と参照元を返す。"""
    from google.genai import types

    prompt = (
        "あなたはファクトチェッカーです。次の社内企画について、Google 検索で"
        "世間の導入相場・統計・法令 (税務・労務など) ・他社事例を調べ、"
        "数字と出典つきで日本語の箇条書き 5〜8 個にまとめてください。\n\n"
        f"企画: {text}"
    )
    resp = get_client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            thinking_config=_thinking(),
        ),
    )
    sources: list[dict[str, str]] = []
    try:
        meta = resp.candidates[0].grounding_metadata
        for ch in (meta.grounding_chunks or []):
            if ch.web and ch.web.uri:
                sources.append({"title": ch.web.title or ch.web.domain or "", "uri": ch.web.uri})
    except (AttributeError, IndexError, TypeError):
        pass
    return resp.text or "", sources


def build_brief(text: str, criteria: str, findings: str, sources: list[dict[str, str]]) -> dict[str, Any]:
    from google.genai import types

    src_list = "\n".join(f"[{i}] {s['title']}" for i, s in enumerate(sources, 1)) or "(なし)"
    prompt = f"""あなたは社内会議の「持ち帰り」をゼロにする参謀チームです。
次の企画メモに対し、4 人の視点で議論し、弱点を補強した『武装図解ブリーフ』を作ってください。

4 人の視点:
1. コストと ROI にシビアな決裁者
2. 多忙で手間が増えるのを嫌う現場代表
3. リスクを突く法務・セキュリティ担当
4. 世間の相場・統計で裏どりするファクトチェッカー (下の裏どり結果だけを根拠にする)

社内の決裁基準:
{criteria}

裏どり結果:
{findings}

参照元リスト (facts.source_no はこの番号):
{src_list}

企画メモ:
{text}

金額は日本円。数字は裏どり結果か、明示した仮定に基づくこと。想定 Q&A はちょうど 10 個。"""
    resp = get_client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Brief,
            thinking_config=_thinking(),
        ),
    )
    return json.loads(resp.text)


def attach_sources(brief: dict[str, Any], sources: list[dict[str, str]]) -> dict[str, Any]:
    """facts.source_no を URL に置き換える。参照元がない事実は信頼度を「未確認」にする。"""
    for f in brief.get("facts", []):
        n = f.get("source_no", 0)
        if 1 <= n <= len(sources):
            f["source"] = sources[n - 1]
        else:
            f["source"] = None
            f["confidence"] = "未確認"
    brief["sources"] = sources
    return brief


# ---------- API ----------

@app.get("/")
def index():
    return FileResponse(HERE / "static" / "index.html")


@app.get("/api/samples")
def samples():
    return json.loads(read_data("sample_proposals.json"))


@app.post("/api/brief")
def brief(req: BriefRequest):
    text = req.text.strip()
    if not text:
        raise HTTPException(400, "企画メモを入力してください")
    try:
        findings, sources = fact_check(text)
        data = build_brief(text, read_data("review_criteria.md"), findings, sources)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"Gemini の呼び出しに失敗しました: {e}") from e
    data = attach_sources(data, sources)
    data["input"] = text
    return data


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
