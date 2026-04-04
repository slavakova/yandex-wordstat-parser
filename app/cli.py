from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from app.clients.yandex_wordstat import YandexWordstatClient
from app.config import RuntimeConfig, Settings
from app.services.classifier import QueryClassifier
from app.services.cleaner import QueryCleaner
from app.services.clusterizer import QueryClusterizer
from app.services.collector import QueryCollector
from app.services.exporter import QueryExporter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Yandex Wordstat SEO/Direct MVP parser")
    parser.add_argument("--seed", nargs="+", required=True, help="Seed phrases")
    parser.add_argument("--region-id", nargs="*", type=int, default=[])
    parser.add_argument("--region-name", nargs="*", default=[])
    parser.add_argument("--device", default="all", choices=["all", "desktop", "mobile"])
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--mode", default="all", choices=["seo", "search", "rsya", "all"])
    parser.add_argument("--domain", default=None)
    parser.add_argument("--stop-words-file", default="data/input/stop_words.txt")
    parser.add_argument("--minus-file", default="data/input/minus_phrases.txt")
    parser.add_argument("--output-dir", default=None)
    return parser.parse_args()


def _load_word_set(path: str) -> set[str]:
    file_path = Path(path)
    if not file_path.exists():
        return set()
    return {line.strip().lower() for line in file_path.read_text(encoding="utf-8").splitlines() if line.strip()}


def run() -> dict[str, str]:
    args = parse_args()
    settings = Settings()

    runtime = RuntimeConfig(
        seed_phrases=args.seed,
        region_ids=args.region_id,
        region_names=args.region_name,
        device=args.device,
        phrase_limit=args.limit,
        mode=args.mode,
        domain=args.domain,
        stop_words=_load_word_set(args.stop_words_file),
        minus_phrases=_load_word_set(args.minus_file),
    )

    collector = QueryCollector(YandexWordstatClient(settings), settings)
    cleaner = QueryCleaner()
    classifier = QueryClassifier()
    clusterizer = QueryClusterizer()
    exporter = QueryExporter()

    rows = collector.collect(runtime)
    rows = cleaner.clean(rows, runtime.stop_words, runtime.minus_phrases)
    rows = classifier.classify(rows, runtime.mode)
    rows = clusterizer.clusterize(rows, runtime.domain)

    output_dir = args.output_dir or settings.default_output_dir
    csv_path, xlsx_path = exporter.export(rows, output_dir)

    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    processed_dump = settings.processed_dir / "last_run_summary.json"
    summary = {
        "rows": len(rows),
        "csv": str(csv_path),
        "xlsx": str(xlsx_path),
        "mode": runtime.mode,
    }
    processed_dump.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    run()
