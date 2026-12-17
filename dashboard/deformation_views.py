"""結び目型を監視した変形と PH の時間発展を構成する Web 画面

データ読込と Plotly figure の生成は別モジュールへ委ね、説明文と画面配置を担当する
"""

from presentation import Page
from data_access import DeformationData
from deformation_figures import synchronized_deformation_figure
from history_figures import deformation_history_figure, energy_flow_history_figure


def _experiment_selector(data: DeformationData, label: str, key: str, page: Page) -> str:
    """results.json に列挙された実験から、表示対象を選ぶ"""
    display_names = {
        "trefoil": "三葉結び目",
        "figure-eight": "8 の字結び目",
        "cinquefoil": "五葉結び目",
        "septfoil": "七葉結び目",
        "torus-3-4": "トーラス結び目 T(3,4)",
    }
    return page.select(
        label,
        data.experiment_labels,
        key=key,
        format_func=lambda value: display_names.get(value, value),
    )


def render_knot_deformation(data: DeformationData, page: Page) -> None:
    """解析的に結び目型を保つ可逆変形を表示する"""
    page.heading("可逆変形")
    experiment = _experiment_selector(data, "変形する結び目", "deformation-knot", page)
    trajectory = data.trajectory(experiment)
    summary = data.summary(experiment)
    pairs = data.pairs(experiment)
    with page.details("保存フレームの指標と生成消滅対"):
        page.table(summary)
        page.table(pairs)
    page.metric("頂点数", f"{data.results['point_count']}")
    page.metric("フレーム数", f"{data.results['frame_count']}")
    page.metric("最小辺間距離", f"{summary['min_nonadjacent_edge_distance'].min():.6f}")
    page.metric("最小行列式", f"{summary['ambient_determinant'].min():.3e}")
    page.notice(
        "この変形は正の行列式をもつ線形写像で与えているため、フレーム 0 と同じ結び目型を保つ。",
        tone="success",
    )
    page.figure(
        synchronized_deformation_figure(trajectory, pairs, summary),
    )
    page.figure(deformation_history_figure(summary))
    page.text(
        "非隣接辺間距離は、自己交差までにどれだけ余裕があるかを表す。"
        "ただし、結び目型が保たれる理由はこの値ではなく、変形に使う写像の可逆性にある。"
        "初期曲線の結び目型そのものは別のプログラムでは確認していない。"
    )


def render_knot_energy_flow(data: DeformationData, page: Page) -> None:
    """数値的に検査したエネルギー降下と PH 指標を表示する"""
    energy_model = str(data.results.get("energy_model", "scholtes"))
    energy_names = {"scholtes": "Scholtes 離散 Möbius", "fukuhara": "Fukuhara 型"}
    energy_name = energy_names.get(energy_model, energy_model)
    page.heading(f"{energy_name}エネルギー変形")
    experiment = _experiment_selector(data, "初期形状", "energy-flow-knot", page)
    trajectory = data.trajectory(experiment)
    summary = data.summary(experiment)
    pairs = data.pairs(experiment)
    with page.details("保存フレームの指標と生成消滅対"):
        page.table(summary)
        page.table(pairs)
    page.metric(
        "エネルギー",
        f"{summary['energy'].iloc[-1]:.6g}",
        delta=f"{summary['energy'].iloc[-1] - summary['energy'].iloc[0]:.6g}",
    )
    page.metric(
        "最小辺間距離",
        f"{summary['min_nonadjacent_edge_distance'].min():.6f}",
    )
    page.metric(
        "非局所辺間距離",
        f"{summary['nonlocal_clearance'].min():.6f}",
    )
    page.metric(
        "補間の安全下界",
        f"{summary['transition_clearance_lower_bound'].min():.6f}",
    )
    page.metric("最大辺長誤差", f"{summary['max_edge_error'].max():.3e}")
    page.metric("最終 Bottleneck 距離", f"{summary['bottleneck_from_initial'].iloc[-1]:.6f}")
    # この判定は浮動小数点計算なので、形式認証と混同しないよう条件を図のそばに置く
    page.notice(
        "各受理ステップで c - 2d > 0 を確認している（c: 更新前の非隣接辺間距離、d: 最大頂点変位）。"
    )
    page.figure(
        synchronized_deformation_figure(trajectory, pairs, summary),
    )
    page.figure(
        energy_flow_history_figure(summary, f"{energy_name}エネルギー"),
    )
    page.text(
        f"{energy_name}エネルギーの指数 a = {data.results['exponent']:g}、全長 1 の等辺多角形。"
        "保存フレーム間に複数の受理ステップがある場合、図にはその間の最小値を表示する。"
        f"終端の最小離隔は辺 {int(summary['min_clearance_edge_i'].iloc[-1])} と"
        f" {int(summary['min_clearance_edge_j'].iloc[-1])} が与え、巡回添字差は"
        f" {int(summary['min_clearance_index_separation'].iloc[-1])}。"
        f"累積棄却はレトラクション {int(summary['rejected_by_retraction'].iloc[-1])} 回、"
        f"型保存ガード {int(summary['rejected_by_guard'].iloc[-1])} 回、"
        f"エネルギー条件 {int(summary['rejected_by_energy'].iloc[-1])} 回。"
        "検査は倍精度計算によるもので、初期曲線の結び目型そのものは別途確認していない。"
    )
