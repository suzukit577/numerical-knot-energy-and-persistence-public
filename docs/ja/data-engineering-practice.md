# 計算データの来歴・再実行・復旧

[English](../data-engineering-practice.md) · [日本語の文書一覧](index.md)

## 契約の正本

計算・出力契約は [詳細仕様](data-analysis.md)、実行 command は [セットアップと実行](getting-started.md)を正本とする。入力の種類と利用条件は [初期形状の入力](input-data.md)、同梱例の版と再生成は [同梱データ](examples.md)を参照する。

入力は頂点座標であり、`compute_pd.py` は実際に解析した byte 列の SHA-256 と点数、次元、homology 次数、計算規約、Python・NumPy・HomCloud の版を `metadata.json` に保存する。座標の正規化条件を確認し、PH の birth/death は半径であって半径の二乗ではない。有限対と本質的生成時刻を別ファイルへ保存する。

変形系列では結び目・frame・vertex の粒度を区別する。`trajectory.csv` の頂点行を `summary.csv` の frame 行と混同せず、結合時には対応するキーと点数を確認する。有限対がない frame と、計算が欠落した frame は同じ状態ではない。`time` や反復番号を取得日時として扱わない。

## 新しい出力先で再計算する

各計算は既存 directory を拒否する。上書きして差分更新する方式ではなく、入力・引数・コード版を特定して新しい directory へ全件計算する。訂正入力やパラメータ変更は別の実験版として保持する。入力 hash が等しくても、依存・数値精度・計算条件の一致まで意味しない。

同じ入力版の再計算は、有限対や不変条件を許容誤差付きで比較する。出力 directory 名・環境記録・バイナリの byte 一致を論理結果の同値性に一律要求しない。一方、再実行を拒否した既存 directory の保護は、その中の全ファイルの byte が変わらないことで検査する。

## 部分失敗からの復旧

1. process の終了状態と期待するファイル・frame 数を確認する。directory が存在するだけでは完了と判定しない。
2. `metadata.json` や `results.json` は後段で書かれるが、全 directory を transaction として確定する仕組みではない。metadata の存在だけで全ファイルの完全性を保証しない。
3. 失敗 directory は調査用に保持する。欠損 frame に別の実行結果を継ぎ足さず、入力・依存・引数を確認して新しい出力先で再計算する。自動 resume は前提にしない。
4. 入力 hash、半径規約、finite 値、frame 数・頂点数、対象モデルの不変条件を照合し、読取り側が使う directory を明示する。旧版保護と自動切替え・無停止提供は別の性質である。

日常の結果を障害実験に使わず、`.build/analysis-check` の一時領域で確認する。ダッシュボードの読取り成功だけを科学的妥当性や結び目型の証明と扱わない。

## 検証と理解確認

```sh
make format-check
make check-analysis
git diff --check
```

`scripts/check-analysis.py` の円周上3点の検査は、既知の有限対、入力 hash、既存結果一式の保護、新しい directory への再計算の数値的一致を確認する。大規模実験、電源断、実データの手動復旧を試した証拠ではない。

理解確認では「1行の粒度とキー」「同じ入力版・計算条件の判定」「欠損した出力を完成扱いしない条件」「新しい出力先へ再実行する理由」を説明する。本人の回答を得るまで理解確認済みとは記録しない。
