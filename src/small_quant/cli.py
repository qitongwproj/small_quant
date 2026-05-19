from __future__ import annotations

import argparse
from pathlib import Path

from .backtest import run_backtest
from .config import load_config
from .data_loader import MarketDataLoader
from .report import write_report
from .signal_export import export_latest_signal
from .strategies import get_strategy


def main() -> None:
    parser = argparse.ArgumentParser(prog="small-quant")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run-backtest", help="Download data and run backtest")
    run_parser.add_argument("--config", default="config.yaml", help="Path to config YAML")
    run_parser.add_argument(
        "--refresh",
        action="store_true",
        help="Refresh raw data instead of using existing cache files",
    )

    args = parser.parse_args()
    if args.command == "run-backtest":
        run_backtest_command(Path(args.config), refresh=args.refresh)


def run_backtest_command(config_path: Path, refresh: bool = False) -> None:
    config = load_config(config_path)
    strategy = get_strategy(config["strategy"]["name"])

    loader = MarketDataLoader(config, refresh=refresh)
    data = loader.load_strategy_data()
    features = strategy.build_features(data, config)
    target_weights = strategy.generate_target_weights(features, config)
    results = run_backtest(features, target_weights, config)

    paths = write_report(results, config)
    signal_path = export_latest_signal(strategy, features, target_weights, config)

    print(f"Backtest complete: {paths['report']}")
    print(f"Latest signal: {signal_path}")


if __name__ == "__main__":
    main()

