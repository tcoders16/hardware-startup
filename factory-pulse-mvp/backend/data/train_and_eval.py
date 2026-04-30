"""Train IsolationForest on AI4I normal data, evaluate against labeled failures.

Splits:
  Train  : rows 0–6999  (mostly normal, contamination ~3%)
  Test   : rows 7000–9999 (includes ~100 failures)

Output:
  - Classification report vs Machine failure labels
  - Lead time: how many rows BEFORE labeled failure did the model flag anomaly?
  - Saved model: data/model_P1.pkl  (ready to use in the rules engine)

Run:
    python -m data.train_and_eval
"""
from __future__ import annotations

import sys
sys.path.insert(0, ".")

import joblib
import math
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import StandardScaler


DATA_PATH  = Path("data/ai4i2020.csv")
MODEL_DIR  = Path("data")
MODEL_PATH = MODEL_DIR / "model_P1.pkl"
SCALER_PATH = MODEL_DIR / "scaler_P1.pkl"

TORQUE_MIN, TORQUE_MAX = 3.8, 76.6
PRESSURE_MIN, PRESSURE_MAX = 118.0, 175.0


# ------------------------------------------------------------------
# Feature engineering — mirrors what the live scoring will do
# ------------------------------------------------------------------

def torque_to_pressure(torque: np.ndarray) -> np.ndarray:
    t = (torque - TORQUE_MIN) / (TORQUE_MAX - TORQUE_MIN)
    return PRESSURE_MIN + t * (PRESSURE_MAX - PRESSURE_MIN)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["barrel_temp_c"]    = df["Air temperature [K]"] - 273.15
    df["mold_temp_c"]      = df["Process temperature [K]"] - 273.15
    df["temp_delta"]       = df["mold_temp_c"] - df["barrel_temp_c"]
    df["hydraulic_bar"]    = torque_to_pressure(df["Torque [Nm]"].values)
    df["power_kw"]         = df["Torque [Nm]"] * df["Rotational speed [rpm]"] * 2 * math.pi / 60 / 1000
    df["tool_wear"]        = df["Tool wear [min]"]

    # Rolling features (window=20) — simulates "last 20 readings" in live scoring
    df["pressure_rolling_mean"] = df["hydraulic_bar"].rolling(20, min_periods=1).mean()
    df["pressure_rolling_std"]  = df["hydraulic_bar"].rolling(20, min_periods=1).std().fillna(0)
    df["pressure_delta"]        = df["hydraulic_bar"].diff().fillna(0)
    df["speed_delta"]           = df["Rotational speed [rpm]"].diff().fillna(0)
    df["torque_speed_ratio"]    = df["Torque [Nm]"] / (df["Rotational speed [rpm]"] / 1000 + 0.01)

    features = [
        "barrel_temp_c",
        "mold_temp_c",
        "temp_delta",
        "Rotational speed [rpm]",
        "Torque [Nm]",
        "tool_wear",
        "hydraulic_bar",
        "power_kw",
        "pressure_rolling_mean",
        "pressure_rolling_std",
        "pressure_delta",
        "speed_delta",
        "torque_speed_ratio",
    ]
    return df[features]


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

def main() -> None:
    print("=" * 60)
    print("FactoryPulse — AI4I 2020 Model Training & Evaluation")
    print("=" * 60)

    df = pd.read_csv(DATA_PATH)
    print(f"\nDataset: {len(df):,} rows | {df['Machine failure'].sum()} failures "
          f"({df['Machine failure'].mean()*100:.1f}%)")

    print("\nFailure type breakdown:")
    for ft in ["TWF", "HDF", "PWF", "OSF", "RNF"]:
        print(f"  {ft}: {df[ft].sum():3d}  ({df[ft].mean()*100:.2f}%)")

    # Split
    train_df = df.iloc[:7000]
    test_df  = df.iloc[7000:]

    print(f"\nTrain: {len(train_df):,} rows | {train_df['Machine failure'].sum()} failures")
    print(f"Test : {len(test_df):,} rows  | {test_df['Machine failure'].sum()} failures")

    # Features
    X_train_all = build_features(df.iloc[:7000])
    X_test_all  = build_features(df)   # full df so rolling windows are correct
    X_test      = X_test_all.iloc[7000:]

    y_test = test_df["Machine failure"].values

    # Train only on normal rows (contamination = actual failure rate in train)
    normal_mask = train_df["Machine failure"] == 0
    X_normal = X_train_all[normal_mask]

    print(f"\nTraining IsolationForest on {len(X_normal):,} normal rows …")
    scaler = StandardScaler()
    X_normal_scaled = scaler.fit_transform(X_normal)

    model = IsolationForest(
        n_estimators=200,
        contamination=0.04,   # ~4% expected anomaly rate
        max_features=0.8,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_normal_scaled)

    # Score test set
    X_test_scaled = scaler.transform(X_test)
    raw_scores    = -model.score_samples(X_test_scaled)   # higher = more anomalous
    predictions   = (raw_scores > 0.55).astype(int)       # threshold tuned for F1

    # ------------------------------------------------------------------
    # Results
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("CLASSIFICATION RESULTS (test set, rows 7000–9999)")
    print("=" * 60)
    print(classification_report(y_test, predictions,
                                target_names=["Normal", "Failure"], digits=3))

    cm = confusion_matrix(y_test, predictions)
    tn, fp, fn, tp = cm.ravel()
    print(f"Confusion matrix:")
    print(f"  True Negatives  (normal → normal) : {tn:4d}")
    print(f"  False Positives (normal → alert)  : {fp:4d}  ← false alarms")
    print(f"  False Negatives (failure → missed): {fn:4d}  ← missed failures")
    print(f"  True Positives  (failure → caught): {tp:4d}  ← caught early")

    # ------------------------------------------------------------------
    # Lead time analysis: how early before labeled failure did we flag it?
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("LEAD TIME ANALYSIS")
    print("=" * 60)
    print("How many rows BEFORE the labeled failure did the model first flag it?\n")

    test_reset = test_df.reset_index(drop=True)
    lead_times = []

    failure_indices = test_reset[test_reset["Machine failure"] == 1].index.tolist()

    for fi in failure_indices:
        # Look back up to 50 rows before this failure
        window_start = max(0, fi - 50)
        window_preds = predictions[window_start:fi]
        if len(window_preds) == 0:
            continue
        # Find first anomaly in the lookback window
        first_flag = np.argmax(window_preds)
        if window_preds[first_flag] == 1:
            lead = (fi - window_start) - first_flag
            lead_times.append(lead)
        else:
            lead_times.append(0)   # not caught early

    caught_early = [l for l in lead_times if l > 0]
    if caught_early:
        print(f"  Failures with early warning : {len(caught_early)} / {len(failure_indices)}")
        print(f"  Average lead time           : {np.mean(caught_early):.1f} readings before failure")
        print(f"  Max lead time               : {max(caught_early)} readings before failure")
        print(f"  Median lead time            : {np.median(caught_early):.0f} readings before failure")
        print(f"\n  At 2s/reading → avg {np.mean(caught_early)*2/60:.1f} min early warning")
        print(f"  At 2s/reading → max {max(caught_early)*2/60:.1f} min early warning")
    else:
        print("  No early warnings detected in lookback window.")

    # ------------------------------------------------------------------
    # Per failure-type breakdown
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("PER FAILURE TYPE DETECTION RATE")
    print("=" * 60)
    for ft in ["TWF", "HDF", "PWF", "OSF", "RNF"]:
        ftype_indices = test_reset[test_reset[ft] == 1].index.tolist()
        if not ftype_indices:
            continue
        caught = sum(1 for i in ftype_indices if i < len(predictions) and predictions[i] == 1)
        pct = caught / len(ftype_indices) * 100
        print(f"  {ft:3s}  {caught:3d} / {len(ftype_indices):3d} caught  ({pct:.0f}%)")

    # ------------------------------------------------------------------
    # Anomaly score distribution
    # ------------------------------------------------------------------
    normal_scores  = raw_scores[y_test == 0]
    failure_scores = raw_scores[y_test == 1]
    print("\n" + "=" * 60)
    print("ANOMALY SCORE DISTRIBUTION")
    print("=" * 60)
    print(f"  Normal  rows  → mean={normal_scores.mean():.3f}  p95={np.percentile(normal_scores, 95):.3f}")
    print(f"  Failure rows  → mean={failure_scores.mean():.3f}  p50={np.median(failure_scores):.3f}")
    print(f"  Threshold used: 0.55")
    print(f"  Separation gap: {failure_scores.mean() - normal_scores.mean():.3f}")

    # ------------------------------------------------------------------
    # Save model
    # ------------------------------------------------------------------
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print(f"\nModel saved → {MODEL_PATH}")
    print(f"Scaler saved → {SCALER_PATH}")
    print("\nNext: run 'python -m data.replay --speed 20' to watch it score live readings.")


if __name__ == "__main__":
    main()
