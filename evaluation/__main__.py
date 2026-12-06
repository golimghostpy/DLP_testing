from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.analysis import build_registry
from evaluation.compare import compare_files
from evaluation.metrics import build_metrics_rows
from evaluation.parsers import load_samples
from evaluation.protocol import write_matrix, write_metrics, write_protocol, write_registry
from evaluation.report import write_summary
from evaluation.runner import Inspector, Runner

ROOT = Path(__file__).resolve().parents[1]


def _evaluate(args: argparse.Namespace) -> int:
    inspector = Inspector(engine=args.engine, rules_path=args.rules)
    entities = [rule.name for rule in inspector.rules]
    samples = load_samples(args.data, entities)
    observations = Runner(inspector).run(samples)

    metrics_rows = build_metrics_rows(observations, args.threshold)
    registry_rows = build_registry(observations, inspector.rules, inspector.validator)

    output: Path = args.out
    output.mkdir(parents=True, exist_ok=True)
    write_protocol(output / f"protocol_{args.label}.csv", observations)
    write_metrics(output / f"metrics_{args.label}.csv", metrics_rows)
    write_matrix(output / f"matrix_{args.label}.csv", metrics_rows)
    write_registry(output / f"error_registry_{args.label}.csv", registry_rows)
    write_summary(
        output / f"summary_{args.label}.md",
        label=args.label,
        engine=args.engine,
        threshold=args.threshold,
        sample_count=len(samples),
        observation_count=len(observations),
        metrics_rows=metrics_rows,
        registry_rows=registry_rows,
    )

    overall = next(row for row in metrics_rows if row["scope"] == "overall")
    weak = [row for row in metrics_rows if row["scope"] == "rule" and row["passed"] is False]

    print(f"[{args.label}] движок={args.engine} фрагментов={len(samples)} проверок={len(observations)}")
    print(
        f"TP={overall['tp']} FP={overall['fp']} TN={overall['tn']} FN={overall['fn']} "
        f"precision={overall['precision']:.2f} recall={overall['recall']:.2f} f1={overall['f1']:.2f}"
    )
    if weak:
        print("Ниже порога: " + ", ".join(str(row["name"]) for row in weak))
    else:
        print("Все правила прошли порог")
    print(f"Артефакты: {output}")
    return 0


def _compare(args: argparse.Namespace) -> int:
    rows = compare_files(args.baseline, args.optimized, args.out)
    overall = next((row for row in rows if row["scope"] == "overall"), None)
    if overall is not None:
        print(
            f"F1: {overall['f1_before']:.2f} -> {overall['f1_after']:.2f} "
            f"(Δ {overall['delta_f1']:.2f}), FP: {overall['fp_before']} -> {overall['fp_after']}, "
            f"FN: {overall['fn_before']} -> {overall['fn_after']}"
        )
    charts = sorted(args.out.parent.glob(f"{args.out.stem}_*.png"))
    if charts:
        print("Диаграммы: " + ", ".join(path.name for path in charts))
    print(f"Сравнение: {args.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evaluation",
        description="Тестирование инспекции контента DLP и расчет метрик точности",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    evaluate = subparsers.add_parser("evaluate", help="прогнать правила по контрольному набору")
    evaluate.add_argument("--data", type=Path, default=ROOT / "testdata")
    evaluate.add_argument("--out", type=Path, default=ROOT / "artifacts")
    evaluate.add_argument("--label", default="baseline")
    evaluate.add_argument("--engine", choices=["pipeline", "analyzer"], default="pipeline")
    evaluate.add_argument("--rules", type=Path, default=None)
    evaluate.add_argument("--threshold", type=float, default=0.85)
    evaluate.set_defaults(func=_evaluate)

    compare = subparsers.add_parser("compare", help="сравнить два прогона по метрикам")
    compare.add_argument("--baseline", type=Path, required=True)
    compare.add_argument("--optimized", type=Path, required=True)
    compare.add_argument("--out", type=Path, required=True)
    compare.set_defaults(func=_compare)

    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    return arguments.func(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
