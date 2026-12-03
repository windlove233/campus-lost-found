import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from logistic_ranker import MODEL_PATH, LogisticRanker, is_finite_number
from ranking_features import FEATURE_NAMES, MatchFeatures


@dataclass(frozen=True)
class Pair:
    candidate_id: int
    features: MatchFeatures
    label: int


def read_dataset(path: Path) -> dict[str, dict[int, list[Pair]]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("feature_names") != list(FEATURE_NAMES):
        raise ValueError("特征名称或顺序不匹配，请重新导出数据集。")
    rows = data.get("rows")
    if not isinstance(rows, list):
        raise ValueError("数据集须包含 rows 列表。")
    groups = {"train": defaultdict(list), "test": defaultdict(list)}
    object_splits = {}
    query_owners = {}
    candidate_owners = {}
    seen = set()

    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"第 {index} 行不是样本对象。")
        split, label = row.get("split"), row.get("label")
        query_index, candidate_id = row.get("query_index"), row.get("candidate_id")
        target, candidate = row.get("object_id"), row.get("candidate_object_id")
        features = row.get("features")
        if (
            split not in ("train", "test")
            or type(label) is not int or label not in (0, 1)
            or type(query_index) is not int or query_index < 1
            or type(candidate_id) is not int or candidate_id < 1
            or not isinstance(target, str) or not target.strip()
            or not isinstance(candidate, str) or not candidate.strip()
            or label != int(target == candidate)
            or not isinstance(features, dict) or set(features) != set(FEATURE_NAMES)
            or not all(is_finite_number(value) for value in features.values())
        ):
            raise ValueError(f"第 {index} 行的配对、标签或特征无效。")
        if any(object_splits.setdefault(obj, split) != split for obj in (target, candidate)):
            raise ValueError(f"第 {index} 行的实物同时出现在训练集和测试集中。")
        if (
            query_owners.setdefault(query_index, (split, target)) != (split, target)
            or candidate_owners.setdefault(candidate_id, candidate) != candidate
            or (query_index, candidate_id) in seen
        ):
            raise ValueError(f"第 {index} 行的查询或候选编号重复或不一致。")
        seen.add((query_index, candidate_id))
        groups[split][query_index].append(Pair(candidate_id, MatchFeatures(**features), label))

    for split, queries in groups.items():
        if not queries or any({pair.label for pair in pairs} != {0, 1} for pairs in queries.values()):
            raise ValueError(f"{split} 中每条查询都需要至少一个正例和一个负例。")
    return groups


def fit_ranker(queries: dict[int, list[Pair]], *, regularization_c: float = 1.0) -> LogisticRanker:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    samples = [sample for candidates in queries.values() for sample in candidates]
    matrix = [[getattr(sample.features, name) for name in FEATURE_NAMES] for sample in samples]
    scaler = StandardScaler()
    standardized = scaler.fit_transform(matrix)
    model = LogisticRegression(C=regularization_c, max_iter=1000)
    model.fit(standardized, [sample.label for sample in samples])
    return LogisticRanker(
        coefficients=tuple(model.coef_[0].tolist()),
        intercept=float(model.intercept_[0]),
        means=tuple(scaler.mean_.tolist()),
        scales=tuple(scaler.scale_.tolist()),
    )


def hit_rates(queries: dict[int, list[Pair]], score) -> tuple[float, float]:
    hits_first = hits_top_three = 0
    for pairs in queries.values():
        ranked = sorted(pairs, key=lambda pair: (score(pair.features), pair.candidate_id), reverse=True)
        hits_first += ranked[0].label
        hits_top_three += any(pair.label for pair in ranked[:3])
    return hits_first / len(queries), hits_top_three / len(queries)


def save_model(path: Path, ranker: LogisticRanker):
    contents = json.dumps(ranker.to_model_data(), indent=2, allow_nan=False) + "\n"
    file = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary_path = Path(file.name)
    try:
        with file:
            file.write(contents)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="训练并评估校园失物招领逻辑回归模型")
    parser.add_argument("dataset", type=Path, help="导出后的样本 JSON")
    parser.add_argument("--output", type=Path, default=MODEL_PATH, help="模型 JSON 输出路径")
    args = parser.parse_args()
    if args.dataset.resolve() == args.output.resolve():
        parser.error("模型不能覆盖训练数据集。")

    try:
        groups = read_dataset(args.dataset)
        ranker = fit_ranker(groups["train"])
        test = groups["test"]
        baseline = hit_rates(test, lambda features: features.cosine_similarity)
        combined = hit_rates(test, ranker.logit)
        save_model(args.output, ranker)
    except ModuleNotFoundError as error:
        if error.name != "sklearn":
            raise
        parser.error("请先使用项目虚拟环境安装 scikit-learn。")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"训练查询 {len(groups['train'])} 条，测试查询 {len(test)} 条")
    print(f"余弦相似度  Hit@1 {baseline[0]:.1%}  Hit@3 {baseline[1]:.1%}")
    print(f"逻辑回归    Hit@1 {combined[0]:.1%}  Hit@3 {combined[1]:.1%}")
    small_queries = sum(len(pairs) <= 3 for pairs in test.values())
    if small_queries:
        print(f"其中 {small_queries} 条查询的候选不足 4 件，Hit@3 对这些查询没有区分度。")
    print(f"模型已保存到 {args.output}")


if __name__ == "__main__":
    main()
