"""Gemini をモックにした自動テスト (ネットワーク不要)。"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

BRIEF = {
    "title": "ランダムランチで部門をつなぐ",
    "one_liner": "1 部署で 3 か月試し、現物支給で非課税枠内に収める",
    "personas": [
        {"role": r, "icon": "🧐", "tsukkomi": ["それ本当？"], "verdict": "条件付き賛成"}
        for r in ["決裁者", "現場代表", "法務・セキュリティ", "ファクトチェッカー"]
    ],
    "facts": [
        {"claim": "食事の現物支給は月7,500円まで非課税", "source_no": 1, "confidence": "高"},
        {"claim": "出典のない主張", "source_no": 9, "confidence": "高"},
    ],
    "improved_points": ["現物支給にする"],
    "before": [{"label": "部門内で昼食"}],
    "after": [{"label": "4人でランチ"}],
    "cost_benefit": [{"label": "補助", "cost_yen_per_year": 100000, "benefit_yen_per_year": 200000}],
    "payback_months": 6,
    "risks": [{"risk": "給与課税", "likelihood": 2, "impact": 3, "mitigation": "現物支給"}],
    "persuasion": ["小さく始める"],
    "qa": [{"asked_by": "決裁者", "q": f"Q{i}", "a": "A"} for i in range(10)],
    "pilot": [{"phase": "準備", "start_week": 1, "weeks": 2, "task": "対象部署を決める", "kpi": "参加率"}],
}


class FakeModels:
    def __init__(self):
        self.calls = []

    def generate_content(self, model, contents, config):
        self.calls.append(config)
        if config.tools:  # 1 回目: 検索グラウンディング
            chunk = SimpleNamespace(web=SimpleNamespace(uri="https://www.nta.go.jp/x", title="国税庁", domain="nta.go.jp"))
            cand = SimpleNamespace(grounding_metadata=SimpleNamespace(grounding_chunks=[chunk]))
            return SimpleNamespace(text="- 月7,500円まで非課税", candidates=[cand])
        return SimpleNamespace(text=json.dumps(BRIEF, ensure_ascii=False))  # 2 回目: JSON


def client_with_fake(monkeypatch):
    fake = SimpleNamespace(models=FakeModels())
    monkeypatch.setattr(main, "get_client", lambda: fake)
    monkeypatch.setattr(main, "read_data", lambda name: (main.LOCAL_DATA / name).read_text(encoding="utf-8"))
    return TestClient(main.app), fake


def test_index_served(monkeypatch):
    c, _ = client_with_fake(monkeypatch)
    r = c.get("/")
    assert r.status_code == 200 and "360 度ツッコミ" in r.text
    for label in ["慎重派の上司を説得する比較図解", "想定 Q&amp;A 10 選", "スモールスタート工程表", "スタンドアロン HTML で保存"]:
        assert label in r.text


def test_samples_has_three(monkeypatch):
    c, _ = client_with_fake(monkeypatch)
    ids = [p["id"] for p in c.get("/api/samples").json()["proposals"]]
    assert ids == ["A", "B", "C"]


def test_brief_uses_grounding_and_maps_sources(monkeypatch):
    c, fake = client_with_fake(monkeypatch)
    r = c.post("/api/brief", json={"text": "ランチ補助 1,500円"})
    assert r.status_code == 200
    d = r.json()
    assert fake.models.calls[0].tools[0].google_search is not None
    assert d["facts"][0]["source"]["uri"] == "https://www.nta.go.jp/x"
    assert d["facts"][1]["source"] is None and d["facts"][1]["confidence"] == "未確認"
    assert len(d["qa"]) == 10 and len(d["personas"]) == 4


def test_empty_input_rejected(monkeypatch):
    c, _ = client_with_fake(monkeypatch)
    assert c.post("/api/brief", json={"text": "  "}).status_code == 400
