"""初期形状の種類、CLI 指定、C++ へ渡す引数と由来情報を定義する

実験設定は ``energy_flow_config``、PH 実行は ``frame_persistence`` が担当する
"""

import re
import shutil
from dataclasses import dataclass
from math import gcd
from pathlib import Path

BUILT_IN_CURVES = (
    "unknot",
    "trefoil",
    "figure-eight",
    "cinquefoil",
    "septfoil",
    "torus-3-4",
)
# 既定実験は従来の比較集合を保ち、基準円は明示指定した場合だけ加える
DEFAULT_BUILT_IN_CURVES = ("cinquefoil", "septfoil", "torus-3-4")
LATTICE_KNOTS = ("trefoil", "figure-eight")
GRID_DIAGRAMS = ("5_2", "6_1", "6_2", "6_3")
GRID_DIAGRAM_SOURCE = "https://pypi.org/project/database-knotinfo/2026.12.7/"
LABEL_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


@dataclass(frozen=True)
class InitialShape:
    """一つの入力元と、結果を識別するラベルを不変な値として持つ"""

    label: str
    curve_name: str | None = None
    lattice_name: str | None = None
    grid_name: str | None = None
    input_path: Path | None = None
    torus_parameters: tuple[int, int] | None = None
    subdivision: int = 1

    def __post_init__(self) -> None:
        # ラベルは出力ディレクトリ名になるため、パス区切りや空文字を許さない
        if not LABEL_PATTERN.fullmatch(self.label):
            raise ValueError("input labels must use letters, digits, '.', '_', or '-'")
        sources = (
            self.curve_name,
            self.lattice_name,
            self.grid_name,
            self.input_path,
            self.torus_parameters,
        )
        if sum(source is not None for source in sources) != 1:
            raise ValueError("each input must select exactly one source")
        if self.curve_name is not None and self.curve_name not in BUILT_IN_CURVES:
            raise ValueError(f"unknown built-in curve: {self.curve_name}")
        if self.lattice_name is not None and self.lattice_name not in LATTICE_KNOTS:
            raise ValueError(f"unknown built-in lattice knot: {self.lattice_name}")
        if self.grid_name is not None and self.grid_name not in GRID_DIAGRAMS:
            raise ValueError(f"unknown built-in grid diagram: {self.grid_name}")
        if self.input_path is not None and not self.input_path.is_file():
            raise ValueError(f"input point file not found: {self.input_path}")
        if self.torus_parameters is not None:
            p, q = self.torus_parameters
            if not (2 <= p <= 32 and 2 <= q <= 32 and gcd(p, q) == 1):
                raise ValueError("torus parameters must be coprime integers in [2, 32]")
        if not 1 <= self.subdivision <= 32:
            raise ValueError("subdivision factor must lie in [1, 32]")
        # 細分は既に折れ線である二種類だけに定義し、曲線標本数との二重指定を避ける
        if self.subdivision != 1 and self.lattice_name is None and self.grid_name is None:
            raise ValueError("subdivision is available only for lattice and grid inputs")

    @staticmethod
    def _discrete_spec(spec: str, choices: tuple[str, ...], option: str) -> tuple[str, str, int]:
        """``[LABEL=]NAME[@FACTOR]`` を共通の離散入力指定として解釈する"""
        label, has_label, value = spec.partition("=")
        if not has_label:
            value = label
        name, has_factor, factor_text = value.partition("@")
        try:
            factor = int(factor_text) if has_factor else 1
        except ValueError as error:
            raise ValueError(f"{option} subdivision factor must be an integer") from error
        if not has_label:
            # 自動ラベルにも点数差を残し、同じ形状の複数細分を同時指定できるようにする
            label = name if factor == 1 else f"{name}-x{factor}"
        if not label or name not in choices:
            raise ValueError(f"{option} must select one of: {', '.join(choices)}")
        return label, name, factor

    @classmethod
    def built_in(cls, name: str) -> "InitialShape":
        """組み込み媒介表示を同名のデータセット入力にする"""
        return cls(label=name, curve_name=name)

    @classmethod
    def lattice_from_spec(cls, spec: str) -> "InitialShape":
        """格子結び目の名前と任意の辺細分係数を解釈する"""
        label, name, factor = cls._discrete_spec(spec, LATTICE_KNOTS, "--lattice")
        return cls(label=label, lattice_name=name, subdivision=factor)

    @classmethod
    def grid_from_spec(cls, spec: str) -> "InitialShape":
        """Grid diagram の名前と任意の辺細分係数を解釈する"""
        label, name, factor = cls._discrete_spec(spec, GRID_DIAGRAMS, "--grid")
        return cls(label=label, grid_name=name, subdivision=factor)

    @classmethod
    def from_spec(cls, spec: str) -> "InitialShape":
        """``LABEL=PATH`` を検証し、外部頂点列入力へ変換する"""
        label, separator, path_text = spec.partition("=")
        if not separator or not path_text:
            raise ValueError("--input must have the form LABEL=PATH")
        return cls(label=label, input_path=Path(path_text).expanduser().resolve())

    @classmethod
    def torus_from_spec(cls, spec: str) -> "InitialShape":
        """``LABEL=P,Q`` を 1 成分のトーラス結び目入力へ変換する"""
        label, separator, parameter_text = spec.partition("=")
        values = parameter_text.split(",")
        if not separator or len(values) != 2:
            raise ValueError("--torus must have the form LABEL=P,Q")
        try:
            parameters = (int(values[0]), int(values[1]))
        except ValueError as error:
            raise ValueError("torus parameters must be integers") from error
        return cls(label=label, torus_parameters=parameters)

    def native_arguments(self, experiment_dir: Path, point_count: int) -> tuple[list[str], dict]:
        """C++ の引数と、結果へ保存する入力元情報を返す"""
        if self.curve_name is not None:
            return ["curve", self.curve_name, str(point_count)], {
                "kind": "built-in-curve",
                "name": self.curve_name,
            }
        if self.lattice_name is not None:
            mode = "lattice" if self.subdivision == 1 else "lattice-subdivided"
            arguments = [mode, self.lattice_name]
            if self.subdivision != 1:
                arguments.append(str(self.subdivision))
            return arguments, {
                "kind": "built-in-lattice-knot",
                "name": self.lattice_name,
                "subdivision": self.subdivision,
            }
        if self.grid_name is not None:
            mode = "grid" if self.subdivision == 1 else "grid-subdivided"
            arguments = [mode, self.grid_name]
            if self.subdivision != 1:
                arguments.append(str(self.subdivision))
            return arguments, {
                "kind": "grid-diagram",
                "name": self.grid_name,
                "subdivision": self.subdivision,
                "source": GRID_DIAGRAM_SOURCE,
            }
        if self.torus_parameters is not None:
            p, q = self.torus_parameters
            return ["torus", str(p), str(q), str(point_count)], {
                "kind": "torus-curve",
                "p": p,
                "q": q,
            }
        assert self.input_path is not None
        copied_input = experiment_dir / "input-points.txt"
        # C++ が読んだバイト列を残し、元ファイルの変更から再現性を守る
        shutil.copyfile(self.input_path, copied_input)
        return ["points", str(copied_input)], {
            "kind": "point-file",
            "file": copied_input.name,
        }
