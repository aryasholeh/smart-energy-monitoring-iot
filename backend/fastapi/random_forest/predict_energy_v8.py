"""Stateless 10-second inference helper. Caller supplies current reading and
at most two immediately preceding readings from the same active session.
Only load trusted, locally generated model files. No database/network access.
"""
from pathlib import Path
import hashlib
import json
import math
from collections.abc import Mapping
from statistics import mean, stdev
import joblib
import pandas as pd
import sklearn

VERSION = "V8"
HORIZON_SECONDS = 10
MAX_HISTORY_GAP_SECONDS = 15
CURRENT = ["voltage", "current", "power", "frequency", "power_factor"]
HISTORY = ["power_lag_1", "power_lag_2", "current_lag_1", "delta_power",
           "power_rolling_mean_3", "power_rolling_std_3"]
FEATURES = CURRENT + HISTORY + ["device_id", "operating_condition"]
MODEL_NAME = "rf_full_lag_v8.pkl"
ROUTES = {
    ("KIPAS-01", "SPEED_1"): "BASELINE_POWER",
    ("KIPAS-01", "SPEED_2"): "BASELINE_POWER",
    ("KIPAS-01", "SPEED_3"): "BASELINE_POWER",
    ("LAMPU-01", "ON"): "BASELINE_POWER",
    ("MAGIC-COM-02", "COOK"): "BASELINE_POWER",
    ("MAGIC-COM-02", "WARM"): "BASELINE_POWER",
    ("MESIN-CUCI-01", "JEDA_BILAS_MANUAL"): "BASELINE_POWER",
    ("MESIN-CUCI-01", "SPIN"): "BASELINE_POWER",
    ("MESIN-CUCI-01", "WASH"): "RF_FULL_LAG",
}


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def numeric(value):
    if isinstance(value, bool):
        raise ValueError("Boolean bukan pembacaan numerik.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Pembacaan numerik harus finite.")
    return result


def timestamp(reading):
    value = reading.get("waktu_pembacaan", reading.get("recorded_at"))
    t = pd.Timestamp(value)
    if pd.isna(t) or t.tzinfo is None:
        raise ValueError("Timestamp harus valid dan memuat zona waktu.")
    return t.tz_convert("UTC")


def session_key(reading):
    s = reading.get("session_id")
    if s is None or isinstance(s, bool) or pd.isna(s) or not str(s).strip():
        raise ValueError("session_id tidak tersedia.")
    return (str(reading.get("device_id", "")), str(reading.get("operating_condition", "")), str(s))


def build_features(current, history):
    """Return model feature map or raise an explanatory ValueError.
    No future readings, fake lag values or cross-session observations allowed.
    """
    if len(history) < 2:
        raise ValueError("WARMUP_HISTORY")
    p2, p1 = history[-2:]
    if not isinstance(p1, Mapping) or not isinstance(p2, Mapping):
        raise ValueError("INVALID_HISTORY")
    try:
        key = session_key(current)
        if session_key(p1) != key or session_key(p2) != key:
            raise ValueError("SESSION_OR_CONDITION_CHANGED")
    except (TypeError, ValueError) as exc:
        raise ValueError("SESSION_OR_CONDITION_CHANGED") from exc
    try:
        t0, t1, t2 = timestamp(current), timestamp(p1), timestamp(p2)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("INVALID_HISTORY_TIMESTAMP") from exc
    gaps = ((t0-t1).total_seconds(), (t1-t2).total_seconds())
    if min(gaps) <= 0:
        raise ValueError("HISTORY_NOT_STRICTLY_IN_PAST")
    if max(gaps) > MAX_HISTORY_GAP_SECONDS:
        raise ValueError("HISTORY_GAP_TOO_LARGE")
    try:
        f = {k: numeric(current[k]) for k in CURRENT}
        a, b = numeric(p1["power"]), numeric(p2["power"])
        c = numeric(p1["current"])
        if min(a, b, c, f["power"], f["current"], f["voltage"], f["frequency"]) < 0:
            raise ValueError("negative reading")
        if not 0 <= f["power_factor"] <= 1:
            raise ValueError("power factor outside range")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError("INVALID_RF_FEATURES") from exc
    f.update(power_lag_1=a, power_lag_2=b, current_lag_1=c,
             delta_power=f["power"]-a,
             power_rolling_mean_3=mean([b,a,f["power"]]),
             power_rolling_std_3=stdev([b,a,f["power"]]),
             device_id=key[0], operating_condition=key[1])
    return f


class EnergyPredictorV8:
    def __init__(self, directory):
        directory = Path(directory)
        self.metadata = json.loads((directory/"metadata_v8.json").read_text(encoding="utf-8"))
        if self.metadata["version"] != VERSION or self.metadata["features"] != FEATURES:
            raise ValueError("Metadata dan kontrak fitur tidak cocok.")
        if self.metadata["sklearn_version"] != sklearn.__version__:
            raise RuntimeError("Versi scikit-learn berbeda. Latih ulang V8 di lingkungan ini.")
        model_path = directory/MODEL_NAME
        if sha256(model_path) != self.metadata["model_sha256"]:
            raise ValueError("Hash model tidak cocok. Jangan muat file yang berubah.")
        # joblib is unsafe on untrusted files; hash is an integrity check, not authentication.
        self.model = joblib.load(model_path)
        if list(self.model.feature_names_in_) != FEATURES:
            raise ValueError("Urutan fitur model tidak sesuai.")

    def predict(self, current, history=()):
        """Return forecast for [timestamp, timestamp+10s] in kWh and Wh.
        Missing/invalid power or current timestamp is an input error, not zero energy.
        History must be supplied in ascending time order by the caller.
        """
        if not isinstance(current, Mapping):
            raise ValueError("current harus mapping.")
        power = numeric(current["power"])
        if power < 0:
            raise ValueError("Power tidak boleh negatif.")
        t = timestamp(current)
        device = str(current.get("device_id", ""))
        condition = str(current.get("operating_condition", ""))
        route = ROUTES.get((device, condition))
        baseline = power * HORIZON_SECONDS / 3_600_000.0
        prediction, method = baseline, "BASELINE_POWER"
        if route == "RF_FULL_LAG":
            try:
                f = build_features(current, history)
            except (ValueError, TypeError) as exc:
                reason = str(exc)
            else:
                # Fail loudly if the artifact itself is broken; no silent exception masking.
                value = float(self.model.predict(pd.DataFrame([f], columns=FEATURES))[0])
                if not math.isfinite(value):
                    raise RuntimeError("RF mengembalikan prediksi nonfinite.")
                prediction, method, reason = max(0.0, value), "RF_FULL_LAG", "RF_ROUTE"
        else:
            reason = "KNOWN_BASELINE_ROUTE" if route else "UNKNOWN_DEVICE_OR_CONDITION"
        return {"model_version": VERSION, "device_id": device,
                "operating_condition": condition, "session_id": current.get("session_id"),
                "forecast_start": t.isoformat(),
                "forecast_end": (t + pd.Timedelta(seconds=HORIZON_SECONDS)).isoformat(),
                "horizon_seconds": HORIZON_SECONDS, "prediction_method": method,
                "routing_reason": reason, "predicted_energy_kwh": prediction,
                "predicted_energy_wh": prediction*1000}
