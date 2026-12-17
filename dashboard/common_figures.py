"""複数画面で共有する Plotly 設定と閉多角形の表示座標を提供する

画面固有の図やデータアクセスを持たせず、実際に共有する規約だけを置く
"""

import numpy as np
import pandas as pd


def closed_polygon(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """先頭のラベル付き頂点を末尾に反復した描画座標を返す"""
    ordered = frame.sort_values("vertex")
    # Plotly は開いた折れ線を描くため、先頭ラベルを反復して閉辺を表示する
    # ディスク上の科学計算用軌道自体は変更せず、表示用配列だけを閉じる
    x = np.append(ordered["x"].to_numpy(), ordered["x"].iloc[0])
    y = np.append(ordered["y"].to_numpy(), ordered["y"].iloc[0])
    z = np.append(ordered["z"].to_numpy(), ordered["z"].iloc[0])
    return x, y, z
