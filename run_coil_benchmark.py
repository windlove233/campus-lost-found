"""Offline ranking experiment using the official COIL-100 archive."""

import argparse
from dataclasses import asdict, replace
from datetime import date, timedelta
from itertools import product
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from image_search import build_candidate_features, encode_image
from ranking_features import FEATURE_NAMES
from train_ranking_model import Pair, fit_ranker, hit_rates, save_model


SOURCE = "https://www.cs.columbia.edu/CAVE/software/softlib/coil-100.php"
ANGLES = (0, 55, 145, 235)
AREAS = ("主教 214", "实验楼 302", "图书馆 205")
OTHER_ROOMS = ("主教 216", "实验楼 308", "图书馆 208")
START = date(2026, 10, 1)

# Each row is one visual group. Each numbered object is a distinct physical item.
OBJECTS = {
    "train": [
        [(10, "白底红绿条纹陶瓷杯"), (16, "白底彩色花纹大把手马克杯"),
         (43, "印西瓜图案的绿杯"), (45, "红苹果图案白马克杯")],
        [(8, "黄绿色低矮玩具跑车"), (15, "橙黄色玩具跑车"), (23, "红色玩具跑车")],
        [(5, "绿色圆盖白色瓶"), (24, "橙红色圆盖白色瓶"), (13, "白色瓶盖蓝标签方瓶")],
        [(1, "印红字的亮黄色长盒"), (54, "带绿字红斜条的黄盒"), (79, "印黑字的黄色长方盒")],
    ],
    "validation": [
        [(6, "黄绿色敞篷玩具车"), (27, "深绿色玩具皮卡")],
        [(18, "有黑色汉字的白杯"), (59, "有柑橘图案的橙色杯")],
        [(49, "绿色汽水铝罐"), (62, "红色汽水铝罐")],
    ],
    "test": [
        [(81, "深色花纹有把手陶瓷杯"), (89, "有高脚花纹的白色有把杯")],
        [(69, "带红色部件的白色玩具车"), (76, "橙色低矮玩具跑车")],
        [(7, "浅绿蓝花纹的圆柱罐"), (93, "带斜体字的红色饮料罐")],
    ],
}
SCENARIOS = ("对齐", "日期冲突", "地点冲突", "日期地点均冲突", "日期地点均缺失")


def prepare_candidates(archive: Path, output: Path):
    candidates, descriptions, profiles, peers = {}, {}, {}, {}
    photos = output / "photos"
    photos.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as source:
        members = {Path(name).name: name for name in source.namelist() if name.endswith(".png")}
        for split, visual_groups in OBJECTS.items():
            candidates[split] = []
            for group_index, group in enumerate(visual_groups):
                for index, (object_id, description) in enumerate(group):
                    area_index = index % len(AREAS)
                    peer_area_index = ((index + 1) % len(group)) % len(AREAS)
                    shifted_index = next(i for i in range(len(AREAS)) if i not in {area_index, peer_area_index})
                    day = START + timedelta(days=group_index * 15 + index * 4)
                    descriptions[object_id] = description
                    profiles[object_id] = (day, AREAS[area_index])
                    peers[object_id] = group[(index + 1) % len(group)][0]
                    metadata = (
                        (day, AREAS[area_index]),
                        (day + timedelta(days=9), AREAS[shifted_index]),
                        (day + timedelta(days=1), OTHER_ROOMS[area_index]),
                        (None, None),
                    )
                    for angle, (found_on, found_area) in zip(ANGLES, metadata, strict=True):
                        name = f"obj{object_id}__{angle}.png"
                        destination = photos / name
                        destination.write_bytes(source.read(members[name]))
                        with Image.open(destination) as image:
                            embedding = encode_image(image)
                        candidates[split].append({
                            "id": object_id * 1000 + angle,
                            "object_id": object_id,
                            "angle": angle,
                            "filename": name,
                            "found_on": found_on,
                            "found_area": found_area,
                            "image_embedding": embedding,
                        })
    return candidates, descriptions, profiles, peers


def make_queries(candidates, descriptions, profiles, peers):
    benchmark = {}
    contexts = {}
    for split, items in candidates.items():
        queries = {}
        contexts[split] = {}
        for target in dict.fromkeys(item["object_id"] for item in items):
            day, area = profiles[target]
            similar = peers[target]
            peer_day, peer_area = profiles[similar]
            scenarios = (
                (day, area), (peer_day, area), (day, peer_area), (peer_day, peer_area), (None, None)
            )
            for scenario, (lost_on, lost_area) in zip(SCENARIOS, scenarios, strict=True):
                key = (target, scenario)
                contexts[split][key] = {"lost_on": lost_on, "lost_area": lost_area}
                pairs = build_candidate_features(
                    descriptions[target], items, lost_on=lost_on, lost_area=lost_area
                )
                queries[key] = [
                    Pair(item["id"], features, int(item["object_id"] == target))
                    for item, features in pairs
                ]
        benchmark[split] = queries
    return benchmark, contexts


def attenuation(ranker, time_factor, place_factor):
    factors = (1, time_factor, time_factor, place_factor, place_factor, place_factor, place_factor)
    weights = tuple(weight * factor for weight, factor in zip(ranker.coefficients, factors, strict=True))
    return replace(ranker, coefficients=weights)


def measure(queries, score, peers):
    scenarios = {
        scenario: hit_rates({key: rows for key, rows in queries.items() if key[1] == scenario}, score)
        for scenario in SCENARIOS
    }
    comparisons = []
    hard_comparisons = []
    for (target, scenario), rows in queries.items():
        if scenario != "日期地点均冲突":
            continue
        # The target's shifted capture and the similar object's perfectly aligned capture.
        positive = next(row for row in rows if row.candidate_id == target * 1000 + ANGLES[1])
        negative = next(row for row in rows if row.candidate_id == peers[target] * 1000)
        left, right = score(positive.features), score(negative.features)
        comparisons.append((left > right) + 0.5 * (left == right))
        hard_negative = max(
            (row for row in rows if row.candidate_id // 1000 == peers[target]),
            key=lambda row: row.features.cosine_similarity,
        )
        # Keep the aligned time/place of the reference negative and vary its image view.
        hard_features = replace(
            negative.features, cosine_similarity=hard_negative.features.cosine_similarity
        )
        hard_score = score(hard_features)
        hard_comparisons.append((left > hard_score) + 0.5 * (left == hard_score))
    return {
        "overall": hit_rates(queries, score),
        "by_scenario": scenarios,
        "conflict_pair_win": sum(comparisons) / len(comparisons),
        "hard_conflict_pair_win": sum(hard_comparisons) / len(hard_comparisons),
    }


def calibration_key(metrics, time_factor, place_factor):
    return (
        min(rates[0] for rates in metrics["by_scenario"].values()),
        metrics["hard_conflict_pair_win"],
        metrics["conflict_pair_win"],
        *metrics["overall"],
        -(time_factor + place_factor),
    )


def run(archive: Path, output: Path):
    candidates, descriptions, profiles, peers = prepare_candidates(archive, output)
    samples, contexts = make_queries(candidates, descriptions, profiles, peers)
    validation = []
    selected_ranker = None
    selected_key = None
    for c in (0.01, 0.1, 1.0, 10.0):
        base = fit_ranker(samples["train"], regularization_c=c)
        for time_factor, place_factor in product((0.0, 0.25, 0.5, 1.0), repeat=2):
            ranker = attenuation(base, time_factor, place_factor)
            metrics = measure(samples["validation"], ranker.logit, peers)
            parameters = {"C": c, "time_factor": time_factor, "place_factor": place_factor}
            validation.append({"parameters": parameters, "metrics": metrics})
            key = calibration_key(metrics, time_factor, place_factor)
            if selected_key is None or key > selected_key:
                selected_ranker, selected_key, selected_parameters = ranker, key, parameters

    baseline = lambda features: features.cosine_similarity
    default = fit_ranker(samples["train"])
    tests = {
        "cosine": measure(samples["test"], baseline, peers),
        "default": measure(samples["test"], default.logit, peers),
        "selected": measure(samples["test"], selected_ranker.logit, peers),
    }
    report = {
        "data_source": SOURCE,
        "photo_counts": {split: len(items) for split, items in candidates.items()},
        "query_counts": {split: len(rows) for split, rows in samples.items()},
        "pair_counts": {split: sum(map(len, rows.values())) for split, rows in samples.items()},
        "selected_parameters": selected_parameters,
        "weights": {
            "default": dict(zip(FEATURE_NAMES, default.coefficients, strict=True)),
            "selected": dict(zip(FEATURE_NAMES, selected_ranker.coefficients, strict=True)),
        },
        "validation_grid": validation,
        "test": tests,
    }
    manifest = {
        "source": SOURCE,
        "metadata": "synthetic dates and campus locations",
        "candidates": {
            split: [{key: value for key, value in item.items() if key != "image_embedding"} for item in items]
            for split, items in candidates.items()
        },
        "query_descriptions": descriptions,
        "similar_objects": peers,
        "queries_and_pairs": {
            split: [{"object_id": target, "scenario": scenario, **contexts[split][target, scenario],
                     "pairs": [asdict(pair) for pair in pairs]}
                    for (target, scenario), pairs in rows.items()]
            for split, rows in samples.items()
        },
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (output / "benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    save_model(output / "experimental-model.json", selected_ranker)
    print(json.dumps({key: value for key, value in report.items() if key != "validation_grid"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/coil100-benchmark.local"))
    args = parser.parse_args()
    run(args.archive, args.output)
