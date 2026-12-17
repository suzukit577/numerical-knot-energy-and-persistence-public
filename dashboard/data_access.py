"""保存形式を読み、表示層へ DataFrame を渡すデータアクセス境界

数値の再計算やディレクトリの自動探索は行わず、``results.json`` の宣言だけを読む
"""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class DeformationData:
    """可逆変形とエネルギー変形に共通する保存形式を扱う"""

    root: Path
    results: dict

    @classmethod
    def load(cls, root: Path) -> "DeformationData":
        """results.json を基準に一つのデータセットを読み込む"""
        resolved = root.expanduser().resolve()
        results_path = data_file(resolved, "results.json")
        if not results_path.is_file():
            raise FileNotFoundError(f"変形データが見つからない: {results_path}")
        # results.json に書かれた実験だけを表示し、別のディレクトリを自動探索しない
        # これにより、指定されたローカルデータの外へ読込範囲が広がるのを防ぐ
        return cls(resolved, read_results(results_path))

    def trajectory(self, label: str) -> pd.DataFrame:
        """全頂点の時系列を返す"""
        return pd.read_csv(data_file(self.root, label, "trajectory.csv"))

    @property
    def experiment_labels(self) -> list[str]:
        """results.json の順序を保って、表示可能な実験名を返す"""
        return [str(entry["knot"]) for entry in self.results["knots"]]

    def summary(self, label: str) -> pd.DataFrame:
        """フレーム単位の幾何・PH 要約を返す"""
        return pd.read_csv(data_file(self.root, label, "summary.csv"))

    def pairs(self, label: str) -> pd.DataFrame:
        """フレーム番号を付けた有限 1 次対を返す"""
        return pd.read_csv(data_file(self.root, label, "pairs.csv"))


def data_file(root: Path, *parts: str) -> Path:
    """シンボリックリンクを解決し、登録したルート外への読込を拒否する"""
    candidate = root.joinpath(*parts).resolve()
    if not candidate.is_relative_to(root.resolve()):
        raise ValueError("データファイルが指定ルートの外を参照しています")
    return candidate


def read_results(path: Path) -> dict:
    """JSON の構文と最上位の型を、画面の組立てより前に検証する"""
    results = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(results, dict):
        raise ValueError("results.json は JSON object である必要があります")
    return results
