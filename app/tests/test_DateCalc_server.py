"""DateCalc_server.py（Flask 層）のリクエストテスト。

計算ロジック本体の検証は test_DateCalc.py が担当する。ここでは HTTP の入出力
（ステータスコード・JSON の形状・400 ハンドリング・公開範囲）だけを確認し、サーバーが
DateCalc.calculate へ正しく橋渡ししていることを保証する。
"""

from datetime import date

import pytest

import DateCalc_server
from DateCalc_server import app

TODAY = date(2026, 12, 1)   # テストの基準日（固定）。実際の今日に左右されず、期待値を一定に保つため


@pytest.fixture
def client(monkeypatch):
    # サーバーが使う「今日」を基準日に固定し、応答の値を正確に確かめられるようにする
    monkeypatch.setattr(DateCalc_server, "get_today", lambda: TODAY)
    app.config.update(TESTING=True)
    return app.test_client()


def test_index_returns_html(client):
    """GET / は DateCalc.html を返す。"""
    with client.get("/") as resp:   # ファイルを返す応答は、使い終わったら閉じる
        assert resp.status_code == 200
        assert "text/html" in resp.content_type


def test_api_today_returns_date_and_weekday(client):
    """GET /api/today（ヘルスチェック用）は今日の年月日と曜日を JSON で返す。"""
    resp = client.get("/api/today")
    assert resp.status_code == 200
    assert resp.content_type.startswith("application/json")
    assert resp.get_json() == {"year": 2026, "month": 12, "day": 1, "weekday": "火"}


def test_api_calculate_valid_date_returns_result(client):
    """正常な year/month/day で差分計算結果（ok=True）が返る。"""
    resp = client.get("/api/calculate", query_string={"year": 2030, "month": 3, "day": 15})
    assert resp.status_code == 200
    assert resp.get_json() == {
        "ok": True,
        "date_label": "2030年3月15日 (金)",
        "diff": 1200,
        "diff_label": "1200日後 / 3年104日後",
        "cls": "future",
    }


def test_api_calculate_negative_year_is_bc(client):
    """負の年（歴史年代）が API 経由で受理され、BC 表記のラベルが返る。"""
    resp = client.get("/api/calculate", query_string={"year": -100, "month": 3, "day": 1})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is True
    assert data["date_label"].startswith("BC100年3月1日")


def test_api_calculate_invalid_date_returns_ok_false(client):
    """暦上存在しない日付は 200 のまま ok=False で返る（400 ではない）。"""
    resp = client.get("/api/calculate", query_string={"year": 2021, "month": 2, "day": 29})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is False
    assert "error" in data


def test_api_calculate_year_out_of_range_returns_ok_false(client):
    """対応範囲外の年も 200 のまま ok=False で返る（date の上限超えで 500 にしない）。"""
    resp = client.get("/api/calculate", query_string={"year": 10000, "month": 1, "day": 1})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is False
    assert "error" in data


@pytest.mark.parametrize("query", [
    {"year": "abc", "month": 3, "day": 15},    # year が文字
    {"year": "", "month": 3, "day": 15},       # year が空
    {"year": 2030, "month": "x", "day": 15},   # month が文字
    {"year": 2030, "month": 3, "day": "1.5"},  # day が小数
])
def test_api_calculate_non_integer_returns_400(client, query):
    """どのパラメータでも、整数に変換できなければ（ValueError）400。"""
    resp = client.get("/api/calculate", query_string=query)
    assert resp.status_code == 400
    assert resp.get_json()["ok"] is False


@pytest.mark.parametrize("query", [
    {"month": 3, "day": 15},                   # year が欠落
    {"year": 2030, "day": 15},                 # month が欠落
    {"year": 2030, "month": 3},                # day が欠落
    {},                                        # すべて欠落
])
def test_api_calculate_missing_param_returns_400(client, query):
    """どのパラメータでも、欠けていれば（KeyError）400。"""
    resp = client.get("/api/calculate", query_string=query)
    assert resp.status_code == 400
    assert resp.get_json()["ok"] is False


def test_api_calculate_content_type_is_json(client):
    """正常時も 400 のときも Content-Type は application/json。

    HTML 側は「JSON でない応答 = 通信エラー」で切り分けるので、この Content-Type が
    崩れると正常な ok=False（存在しない日付など）が通信エラー表示に化ける。カバレッジ
    では検知できない契約なので、両ケースで明示的に固定する。
    """
    ok = client.get("/api/calculate", query_string={"year": 2030, "month": 3, "day": 15})
    assert ok.content_type.startswith("application/json")
    bad = client.get("/api/calculate", query_string={"year": "abc", "month": 3, "day": 15})
    assert bad.status_code == 400
    assert bad.content_type.startswith("application/json")


@pytest.mark.parametrize("path", [
    "/static/DateCalc.html",
    "/DateCalc.html",
    "/DateCalc.py",
    "/src/DateCalc.py",
])
def test_static_files_and_sources_are_not_exposed(client, path):
    """自動の静的配信を無効にしているので、画面とソースは / 以外から取得できない。"""
    assert client.get(path).status_code == 404
