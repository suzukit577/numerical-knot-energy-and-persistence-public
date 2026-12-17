# Code Review Policy

## 目的

この文書は、独立 reviewer が requirement と repository evidence を比較し、数理、数値計算、実装、文書、公開境界の問題を報告するための基準を定める。Review 中は原則として file を変更しない。

## Review の入力

1. Requirement と acceptance criteria。
2. Base と head、または対象 Git diff。
3. 関連する数理・設計文書。
4. 実行済みの検証と未確認領域。

## Review dimensions

優先順位は次のとおり。

1. **Requirement correctness**：依頼された挙動と保証範囲を満たすか。
2. **Mathematical correctness**：定義域、仮定、記号、制約、導出、引用結果と独自導出の区別が正しいか。
3. **Numerical validity**：離散化誤差、有限精度、収束・安定性、乱数 seed、標本条件、許容誤差が主張と対応するか。
4. **Topology and geometry invariants**：閉曲線、等辺制約、自己交差、非隣接辺距離、PH の対象と規約を壊さないか。
5. **Implementation correctness**：C++／Python 境界、配列長、index、例外、file I/O、failure behavior が正しいか。
6. **Reproducibility**：依存 version、command、parameter、入力、出力、生成条件を追跡できるか。
7. **Test adequacy**：正常系だけでなく退化配置、境界値、不正入力、回帰条件を検証するか。
8. **Documentation consistency**：README、数理文書、data contract、実装、計算例が一致するか。
9. **Scope discipline**：無関係な refactor、format、rename、生成物を混ぜていないか。
10. **Security and publication**：秘密情報、個人 path、第三者成果物、再配布条件不明の data や生成物が含まれないか。

## Publication readiness

公開、release、外部 data・画像・文書・code の追加時だけ適用する。

- Code、data、画像、PDF、引用、生成物を asset ごとに inventory する。
- Author／provider、source URL、version、取得・生成方法、license、attribution、再配布条件を確認する。
- Current tree だけでなく Git history、tag、release、Git LFS に公開不可 asset がないか確認する。
- `examples/` が自作の再生成可能な計算例であり、条件と限界が文書化されているか確認する。
- `AGENTS.md`、`CLAUDE.md`、`REVIEW.md` と共有設定に credential、個人 path、private endpoint、過大な permission がないか確認する。
- 条件不明の asset は公開可能と推定せず、`Blocked／unknown` とする。

## Finding format

各 finding は次を含める。

- ID。
- Severity：`BLOCKER`、`MAJOR`、`MINOR`。
- File と line。
- Category。
- Problem。
- Failure scenario。
- Evidence。
- Recommended direction。
- Confidence。

Summary には overall assessment、確認した requirement と test、未確認領域、残る不確実性を記載する。Style の好みではなく、結果、保守性、再現性、公開可否へ影響する問題を優先する。

## Review artifact

Claude Code は、finding がない場合も含め、完了した review を `.ai/reviews/current.md` へ保存する。独立性を保つため、repository、requirement、Git diff、test 結果による分析が完了するまで、既存の review artifact を読まない。

既存の `current.md` がある場合は、内容を判断材料にせず `.ai/reviews/archive/<YYYY-MM-DD-HHMM>.md` へ移してから新しい結果を書く。Artifact には review 日時、base／head または対象 diff、確認した requirement・文書・test、summary、finding、未確認領域、残る不確実性を記録する。各 finding には `Codex validation: UNREVIEWED` を付ける。

`.ai/reviews/` は local-only の一時成果物であり、Git 管理しない。Credential、個人の絶対 path、private data、不要な code 全文を転記しない。Codex は各 finding を検証し、`VALID`、`PARTIALLY_VALID`、`INVALID`、根拠、対応、verification、resolution commit を artifact へ追記する。恒久的な設計判断だけを architecture、ADR、仕様、test へ反映し、raw review を正本にしない。

## Verification

```sh
make format-check
make check-analysis
make check-dashboard DEFORMATION_DATA=examples/deformation ENERGY_FLOW_DATA=examples/scholtes-flow
git diff --check
```

Reviewer の finding は修正命令ではない。Codex が repository evidence と requirement に照らして妥当性を分類し、成立する部分だけを最小変更で修正する。

## 可読性と文章の意味の確認

[可読性と日本語の推敲](AGENTS.md#可読性と日本語の推敲)を、既存の対象範囲と severity に従って確認する。命名・コメント・テスト名の不一致は、呼び出し経路と仕様を根拠に、誤読や変更時の失敗を説明する。未確認事項を finding へ昇格させず、整形や好みだけの提案は分ける。

文章の修正では、主張、条件、否定、数量、確実性、許可・義務・保証と時制を原文に照合する。正確性・安全性・数値的妥当性などの既存レビューを、可読性の確認だけで代替しない。

## 設計説明と根拠の対応

[仕様の理解と階層化した説明](AGENTS.md#仕様の理解と階層化した説明)に従い、変更の要点から判断理由と根拠へたどれるか確認する。
特に、定義域、仮定、離散化、制約、C++ と Python の境界、有限精度の観測と数学的保証の違いが、対象の仕様・コード・テストと一致するかを確認する。
計画と実装の差、根拠のない説明、未検証事項の完了扱いを区別する。
説明は案内として使い、独立レビューでは元の根拠を照合する。文書の長さ、図や HTML の有無、人間の理解確認への未回答だけを不具合の根拠にしない。

## データ処理の確認

[実践手順](docs/data-engineering-practice.md) の再実行・失敗・復旧の説明を、実際の保存処理、読取り側、合成入力の検証と照合する。旧版保持、復旧、無停止提供を別々に判断し、未実施の実運用や本人の理解を確認済みと扱わない。
