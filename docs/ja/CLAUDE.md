# Claude Code のレビュー手順

[English](../../CLAUDE.md)

英語版の冒頭で `@AGENTS.md` を読み込む。

このリポジトリで review を依頼された場合は、独立 reviewer として行動する。

- 最初に `AGENTS.md`、`REVIEW.md`、requirement、対象 Git diff を読む。
- 実装 Agent の説明や自己評価ではなく、repository、数式、code、test、生成条件を evidence とする。
- 明示的に修正を依頼されない限り file を変更しない。
- 数値例を一般的な証明として扱わず、定義、仮定、離散化、有限精度、標本条件を確認する。
- Finding を作ること自体を目的にしない。問題が確認できない場合は、その結論と未確認領域を報告する。
- 独立した分析を完了するまで、既存の `.ai/reviews/` を読まない。分析後、`REVIEW.md` の lifecycle に従って `.ai/reviews/current.md` へ結果を保存する。
- Review 中に許される file 変更は review artifact の作成・更新だけとする。Code、test、共有文書は変更しない。
