"""変形実験で共通する CSV の列形状と書き出し規約だけを管理する

科学的な指標の定義は持たず、空表と列順を呼出側から独立させる
"""

import csv
from pathlib import Path

import numpy as np

PAIR_FIELDNAMES = (
    "frame",
    "time",
    "birth_radius",
    "death_radius",
    "persistence",
)


def read_pairs(path: Path) -> np.ndarray:
    """空の場合も形状 (0, 2) を保ち、有限の生成消滅対を読む"""
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    # 第 2 次元を固定し、有限対がないフレームでも呼出側が CSV 解析の分岐なしに
    # 存続時間を計算できるようにする
    if not rows:
        return np.empty((0, 2))
    return np.array([[float(row["birth_radius"]), float(row["death_radius"])] for row in rows])


def write_rows(path: Path, rows: list[dict]) -> None:
    """同じ列構成の辞書を、安定した列順で書き出す"""
    if not rows:
        raise ValueError("write_rows requires at least one row")
    # Pythonは挿入順を保つため、別の列名一覧を管理せず、先頭行をヘッダーと
    # データ双方の唯一のスキーマ定義として使う
    _write_rows(path, rows, tuple(rows[0]))


def write_pair_rows(path: Path, rows: list[dict]) -> None:
    """有限対が空でも、時系列 pairs.csv の固定ヘッダーを書き出す"""
    _write_rows(path, rows, PAIR_FIELDNAMES)


def _write_rows(path: Path, rows: list[dict], fieldnames: tuple[str, ...]) -> None:
    """呼出側が確定した列順で CSV を書く内部処理"""
    with path.open("w", encoding="utf-8", newline="") as output:
        # Git 管理する計算例を OS によらず同じバイト列にするため、改行を LF へ固定する
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
