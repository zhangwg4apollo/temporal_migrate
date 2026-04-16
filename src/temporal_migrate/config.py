from dataclasses import dataclass
from pathlib import Path

import tomllib


@dataclass(slots=True, frozen=True)
class TemporalEndpoint:
    address: str
    tls: bool


@dataclass(slots=True)
class TemporalConfig:
    source: TemporalEndpoint
    target: TemporalEndpoint
    output_dir: Path


def load_config(config_path: str | Path | None = None) -> TemporalConfig:
    if config_path is None:
        config_path = Path(__file__).parent.parent.parent / "config.toml"

    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"config.toml not found: {path}")

    data = tomllib.loads(path.read_text(encoding="utf-8"))

    source_cfg = data["temporal"]["source"]
    target_cfg = data["temporal"]["target"]
    out_cfg = data["output"]

    return TemporalConfig(
        source=TemporalEndpoint(
            address=source_cfg["address"],
            tls=source_cfg["tls"],
        ),
        target=TemporalEndpoint(
            address=target_cfg["address"],
            tls=target_cfg["tls"],
        ),
        output_dir=Path(out_cfg["dir"]),
    )
