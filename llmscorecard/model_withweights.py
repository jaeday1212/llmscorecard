import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import OneHotEncoder  # One hot encoding for model binary creation of my array when passing it in
from collections.abc import Callable
from typing import Any, TypeVar, List, Dict

generic_type = TypeVar("T")

class Model_Evaluator:
    """Runs predictions over rows and computes metrics."""
    def __init__(
        self,
        predict: List[generic_type],
        metrics: Dict[str, generic_type],
    ) -> None:  # Not sure of inputs or returns yet
        self.predict = predict
        self.metrics = metrics
    def rating_check(self):
        if not isinstance(self.predict, list) or len(self.predict) == 0:
            raise ValueError("predict must be a non-empty List[dict]")

        rows: List[dict] = self.predict  # expected: {model_id, task_id, score}
        required = {"model_id", "task_id", "score"}

        model_ids: List[str] = []
        task_ids: List[str] = []
        y_vals: List[float] = []
        for i, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError(f"predict[{i}] must be a dict")
            missing = required - set(row.keys())
            if missing:
                raise ValueError(f"predict[{i}] missing keys: {sorted(missing)}")

            model_ids.append(str(row["model_id"]))
            task_ids.append(str(row["task_id"]))
            try:
                y_vals.append(float(row["score"]))
            except (TypeError, ValueError) as e:
                raise ValueError(f"predict[{i}].score must be float-like") from e

        X_cat = np.array(list(zip(model_ids, task_ids)), dtype=object)
        y = np.array(y_vals, dtype=float)

        try:
            enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        except TypeError:
            enc = OneHotEncoder(handle_unknown="ignore", sparse=False)

        X = enc.fit_transform(X_cat)
        reg = LinearRegression(fit_intercept=True)
        reg.fit(X, y)

        feature_names = enc.get_feature_names_out(["model_id", "task_id"])
        coefs = np.asarray(reg.coef_, dtype=float)
        intercept = float(reg.intercept_)

        model_ratings: Dict[str, float] = {}
        for name, coef in zip(feature_names, coefs):
            if name.startswith("model_id_"):
                model = name[len("model_id_") :]
                model_ratings[model] = intercept + float(coef)

        if not model_ratings:
            raise ValueError("No model_id_* features found; cannot compute model ratings")

        mean_rating = float(np.mean(list(model_ratings.values())))
        model_ratings = {m: float(r - mean_rating) for m, r in model_ratings.items()}

        result: Dict[str, Any] = {
            "model_ratings": model_ratings,
            "n_rows": int(len(rows)),
            "regression_r2": float(reg.score(X, y)),
        }

        if len(set(model_ids)) <= 1 or len(set(task_ids)) <= 1:
            result["warning"] = (
                "Degenerate design: only one unique model_id or task_id; ratings may collapse."
            )

        return result
