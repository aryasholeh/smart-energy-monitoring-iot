"""V7 -- Nested leave-one-day-out validation for exact 10-second forecasting.
Rebuilds the V3 features/labels, uses the V5 candidate models and chooses the
condition-aware route exclusively on the two inner held-out training days.
No previous output, model, or backend is changed. No independent test claimed.
"""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

BASE = Path(__file__).resolve().parent
TARGET = "target_energi_10s_kwh"
GROUP = ["research_day", "session_id", "device_id"]
COND = ["device_id", "operating_condition"]
CURRENT = ["voltage", "current", "power", "frequency", "power_factor"]
HISTORY = ["power_lag_1", "power_lag_2", "current_lag_1", "delta_power",
           "power_rolling_mean_3", "power_rolling_std_3"]
LAG = CURRENT + HISTORY
MODELS = ["BASELINE_POWER", "RF_FULL_LAG", "RF_NO_CONDITION_LAG",
          "RF_CURRENT_ONLY_NO_CONDITION", "RF_DEVICE_SPECIFIC_LAG_NO_CONDITION"]
ROUTES = ["V7_EQUAL_SESSION", "V7_SAMPLE_WEIGHTED", "DEVICE_AWARE_NESTED"]
ALL = MODELS + ROUTES
SPECS = {MODELS[1]: (LAG, COND), MODELS[2]: (LAG, ["device_id"]),
         MODELS[3]: (CURRENT, ["device_id"])}
NS = 1_000_000_000
HORIZON = 10
MAX_GAP = 15


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build_data(path):
    raw = pd.read_csv(path)
    required = GROUP + COND + CURRENT + ["id_pembacaan", "waktu_pembacaan"]
    require(set(required).issubset(raw.columns), "Kolom wajib kurang.")
    require(not raw[required].isna().any().any(), "Data wajib kosong.")
    raw["waktu_pembacaan"] = pd.to_datetime(raw.waktu_pembacaan, utc=True)
    require(set(raw.research_day) == {1, 2, 3}, "Harus tersedia hari 1, 2, 3.")
    require(not raw.duplicated(GROUP + ["id_pembacaan"]).any(), "ID duplikat.")
    require(np.isfinite(raw[CURRENT].to_numpy(float)).all(), "Fitur tidak valid.")
    require((raw.power >= 0).all(), "Daya negatif.")
    require(raw.groupby(GROUP).operating_condition.nunique().eq(1).all(),
            "Kondisi berubah dalam satu sesi.")
    raw = raw.sort_values(GROUP + ["waktu_pembacaan"]).reset_index(drop=True)
    grouped = raw.groupby(GROUP, sort=False)
    raw["power_lag_1"] = grouped.power.shift(1)
    raw["power_lag_2"] = grouped.power.shift(2)
    raw["current_lag_1"] = grouped.current.shift(1)
    raw["delta_power"] = raw.power - raw.power_lag_1
    raw["power_rolling_mean_3"] = grouped.power.transform(
        lambda x: x.rolling(3, min_periods=3).mean())
    raw["power_rolling_std_3"] = grouped.power.transform(
        lambda x: x.rolling(3, min_periods=3).std(ddof=1))
    valid, rejected = [], []
    for _, g in raw.groupby(GROUP, sort=False):
        g = g.reset_index(drop=True)
        t = pd.DatetimeIndex(g.waktu_pembacaan).as_unit("ns").asi8
        p = g.power.to_numpy(float)
        require((np.diff(t) > 0).all(), "Timestamp sesi tidak unik.")
        for i in range(len(g)):
            end = t[i] + HORIZON * NS
            right = np.searchsorted(t, end)
            if right >= len(t):
                reason = "DATA_AKHIR_SESI_TIDAK_CUKUP"
            elif np.diff(t[i:right + 1]).max() > MAX_GAP * NS:
                reason = "GAP_INTERPOLASI_TERLALU_BESAR"
            else:
                # Include all intermediate points and linearly interpolate the endpoint.
                if t[right] == end:
                    tt, pp = t[i:right + 1], p[i:right + 1]
                else:
                    left = right - 1
                    fraction = (end - t[left]) / (t[right] - t[left])
                    pp = np.r_[p[i:right], p[left] + fraction * (p[right] - p[left])]
                    tt = np.r_[t[i:right], end]
                row = g.iloc[i].to_dict()
                row[TARGET] = np.sum((pp[:-1] + pp[1:]) / 2 *
                                     (np.diff(tt) / NS)) / 3_600_000
                row["waktu_target_akhir"] = row["waktu_pembacaan"] + pd.Timedelta(seconds=HORIZON)
                row["group_id"] = f"{row['research_day']}|{row['device_id']}|{row['session_id']}"
                valid.append(row)
                continue
            row = g.iloc[i][GROUP + ["id_pembacaan"]].to_dict()
            row["alasan"] = reason
            rejected.append(row)
    exact = pd.DataFrame(valid)
    warm = exact[exact[HISTORY].isna().any(axis=1)].copy()
    ready = exact.dropna(subset=HISTORY).reset_index(drop=True)
    require(np.isfinite(ready[LAG + [TARGET]].to_numpy(float)).all(), "Fitur/target nonfinite.")
    require((ready[TARGET] >= 0).all(), "Target negatif.")
    require(ready.groupby("research_day").group_id.nunique().eq(9).all(),
            "Dataset penelitian harus mempunyai sembilan sesi per hari.")
    print(f"Data awal: {len(raw)} | Target valid: {len(exact)} | Ditolak: {len(rejected)}")
    print(f"Warm-up: {len(warm)} | Siap model: {len(ready)}")
    print(ready.groupby("research_day").size().to_string(), flush=True)
    return ready, pd.DataFrame(rejected), warm


def make_model(nums, cats, jobs):
    t = [("numerik", "passthrough", nums)]
    if cats:
        t.append(("kategori", OneHotEncoder(handle_unknown="ignore"), cats))
    return Pipeline([("preprocessor", ColumnTransformer(t)),
                     ("model", RandomForestRegressor(n_estimators=300,
                        max_features=1.0, min_samples_leaf=2, random_state=42, n_jobs=jobs))])


def train_predict(train, test, jobs):
    require(not set(train.group_id) & set(test.group_id), "Sesi overlap.")
    require(not set(train.research_day) & set(test.research_day), "Hari overlap.")
    pred = {MODELS[0]: test.power.to_numpy(float) * HORIZON / 3_600_000}
    for name, (num, cat) in SPECS.items():
        m = make_model(num, cat, jobs)
        m.fit(train[num + cat], train[TARGET])
        pred[name] = np.maximum(0, m.predict(test[num + cat]))
    local = np.full(len(test), np.nan)
    for dev in test.device_id.unique():
        mask = test.device_id.eq(dev).to_numpy()
        sub = train[train.device_id.eq(dev)]
        require(len(sub) >= 10, f"Training lokal kurang: {dev}")
        m = make_model(LAG, [], jobs)
        m.fit(sub[LAG], sub[TARGET])
        local[mask] = np.maximum(0, m.predict(test.loc[mask, LAG]))
    pred[MODELS[4]] = local
    out = test[GROUP + ["operating_condition", "group_id", "id_pembacaan",
              "waktu_pembacaan", "waktu_target_akhir", TARGET]].copy()
    for name, values in pred.items():
        require(np.isfinite(values).all(), f"Prediksi nonfinite: {name}")
        out[name] = values
    return out


def metrics(data, name):
    y = data[TARGET].to_numpy(float) * 1000
    e = data[name].to_numpy(float) * 1000 - y
    sst = np.sum((y - y.mean()) ** 2)
    denom = np.abs(y).sum()
    return {"jumlah": len(y), "jumlah_sesi": data.group_id.nunique(),
            "MAE_Wh": np.mean(np.abs(e)), "RMSE_Wh": np.sqrt(np.mean(e ** 2)),
            "R2": 1 - np.sum(e ** 2) / sst if sst > 0 and len(y) > 1 else np.nan,
            "WAPE_percent": 100*np.abs(e).sum()/denom if denom > 0 else np.nan,
            "Bias_Wh": np.mean(e)}


def scores_and_route(inner, outer, held_day):
    # Inner scores derive solely from days other than held_day.
    require(held_day not in set(inner.research_day), "Outer day leaked into inner scores.")
    scores, selections = [], []
    for keys, group in inner.groupby(COND):
        stats = []
        for m in MODELS:
            by_session = [metrics(part, m)["MAE_Wh"] for _, part in group.groupby("group_id")]
            record = dict(zip(COND, keys))
            record.update(outer_day=held_day, model=m, jumlah_sesi=len(by_session),
                          MAE_equal_session_Wh=np.mean(by_session),
                          MAE_sample_weighted_Wh=metrics(group, m)["MAE_Wh"])
            stats.append(record)
            scores.append(record.copy())
        for route, col in [(ROUTES[0], "MAE_equal_session_Wh"),
                           (ROUTES[1], "MAE_sample_weighted_Wh")]:
            # Deterministic tie-break: MODELS order (baseline first).
            chosen = min(stats, key=lambda r: (r[col], MODELS.index(r["model"])))
            if chosen["jumlah_sesi"] < 2:
                chosen = stats[0]
            selections.append(dict(zip(COND, keys), outer_day=held_day,
                route=route, model=chosen["model"], jumlah_sesi=chosen["jumlah_sesi"],
                MAE_validasi_Wh=chosen[col], MAE_baseline_Wh=stats[0][col]))
    for dev, g in inner.groupby("device_id"):
        m = min(MODELS, key=lambda model: (metrics(g, model)["MAE_Wh"], MODELS.index(model)))
        selections.append(dict(device_id=dev, operating_condition="ALL", outer_day=held_day,
            route=ROUTES[2], model=m, jumlah_sesi=g.group_id.nunique(),
            MAE_validasi_Wh=metrics(g,m)["MAE_Wh"],
            MAE_baseline_Wh=metrics(g,MODELS[0])["MAE_Wh"]))
    sel = pd.DataFrame(selections)
    outer = outer.copy()
    for route in ROUTES:
        sub = sel[sel.route.eq(route)]
        cols = ["device_id"] if route == ROUTES[2] else COND
        keys = list(outer[cols].itertuples(index=False, name=None))
        mapping = dict(zip(sub[cols].itertuples(index=False, name=None), sub.model))
        chosen = np.array([mapping.get(k, MODELS[0]) for k in keys])
        outer["selected_" + route] = chosen
        outer[route] = np.nan
        for m in MODELS:
            mask = chosen == m
            outer.loc[mask, route] = outer.loc[mask, m]
        require(outer[route].notna().all(), "Routing tidak lengkap.")
    return outer, pd.DataFrame(scores), sel


def summary(data):
    rows = []
    for m in ALL:
        result = metrics(data, m)
        result["Macro_MAE_Wh"] = np.mean([metrics(g, m)["MAE_Wh"]
                                       for _, g in data.groupby("device_id")])
        result["Equal_day_MAE_Wh"] = np.mean([metrics(g, m)["MAE_Wh"]
                                          for _, g in data.groupby("research_day")])
        result["Equal_session_MAE_Wh"] = np.mean([metrics(g, m)["MAE_Wh"]
                                              for _, g in data.groupby("group_id")])
        rows.append({"model": m, **result})
    return pd.DataFrame(rows).sort_values("MAE_Wh")


def run(dataset, output, jobs):
    ready, rejected, warm = build_data(dataset)
    # Cache single-day models' predictions on the other days. Every inner model
    # is trained on one day only; predictions for a held-out outer day are never
    # used to choose that fold's routing. Cache avoids duplicated fitting.
    cache = {}
    for a in (1, 2, 3):
        for b in (1, 2, 3):
            if a == b:
                continue
            print(f"Inner: train hari {a} -> validasi hari {b}", flush=True)
            cache[a, b] = train_predict(ready[ready.research_day.eq(a)],
                                        ready[ready.research_day.eq(b)], jobs)
    results, selections, scores, fold_rows = [], [], [], []
    for held in (1, 2, 3):
        a,b = [d for d in (1,2,3) if d != held]
        inner = pd.concat([cache[a,b], cache[b,a]], ignore_index=True)
        require(len(inner) == len(ready[ready.research_day.ne(held)]),
                "Cakupan inner OOF tidak lengkap.")
        print(f"Outer: train hari {a},{b} -> testing hari {held}", flush=True)
        outer = train_predict(ready[ready.research_day.ne(held)],
                              ready[ready.research_day.eq(held)], jobs)
        outer, score, sel = scores_and_route(inner, outer, held)
        outer["outer_day"] = held
        results.append(outer); scores.append(score); selections.append(sel)
        tab = summary(outer).assign(outer_day=held)
        fold_rows.append(tab)
        print(tab[["model","MAE_Wh","RMSE_Wh","R2"]].round(9).to_string(index=False), flush=True)
    oof = pd.concat(results, ignore_index=True)
    require(len(oof) == len(ready) and not oof.duplicated(GROUP + ["id_pembacaan"]).any(),
            "Outer OOF harus tepat satu prediksi per baris.")
    overall = summary(oof)
    per_cond, per_dev, per_session = [], [], []
    for keys, group in oof.groupby(COND):
        for m in ALL:
            per_cond.append(dict(zip(COND,keys), model=m, **metrics(group,m)))
    for dev, group in oof.groupby("device_id"):
        for m in ALL:
            per_dev.append(dict(device_id=dev,model=m,**metrics(group,m)))
    for key, group in oof.groupby("group_id"):
        for m in ALL:
            per_session.append(dict(group_id=key, research_day=group.research_day.iloc[0],
                device_id=group.device_id.iloc[0], operating_condition=group.operating_condition.iloc[0],
                model=m, **metrics(group,m)))
    output.mkdir(parents=True,exist_ok=True)
    for frame, name in [(overall,"perbandingan_oof_v7"),(pd.concat(fold_rows),"evaluasi_per_hari"),
        (pd.concat(selections),"pemilihan_model_per_fold"),(pd.concat(scores),"skor_inner_per_kondisi"),
        (pd.DataFrame(per_cond),"evaluasi_per_kondisi"),(pd.DataFrame(per_dev),"evaluasi_per_perangkat"),
        (pd.DataFrame(per_session),"evaluasi_per_sesi"),(oof,"hasil_prediksi_oof_v7"),
        (rejected,"data_ditolak"),(warm[GROUP+["id_pembacaan"]],"data_warmup")]:
        frame.to_csv(output / (name+".csv"),index=False)
    (output/"metodologi.json").write_text(json.dumps({
        "dataset": str(dataset), "sklearn":sklearn.__version__, "pandas":pd.__version__,
        "numpy":np.__version__, "horizon_detik": HORIZON, "gap_maksimum_detik": MAX_GAP,
        "model_primary": ROUTES[0], "outer": "leave-one-day-out",
        "inner": "two reciprocal held-out days of the outer training set",
        "independent_test": False, "chronological_outer_day": 3,
        "n_estimators":300, "random_state":42, "min_samples_leaf":2,
        "note": "Retrospective internal validation; all days previously explored; no model deployed."
    },indent=2),encoding="utf-8")
    print("\n===== OUTER OOF POOLED (3 HARI) =====")
    print(overall.round(9).to_string(index=False))
    print("\n===== PILIHAN MODEL UTAMA =====")
    print(pd.concat(selections).query("route == 'V7_EQUAL_SESSION'").to_string(index=False))
    print("Hasil:",output)
    print("CATATAN: validasi internal retrospektif, bukan pengujian independen. Hari 3 adalah satu-satunya outer fold kronologis.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset",type=Path,default=BASE/"energy_prediction_dataset.csv")
    parser.add_argument("--output",type=Path,default=BASE/"hasil_v7_nested_day_validation")
    parser.add_argument("--jobs",type=int,default=-1)
    args=parser.parse_args()
    run(args.dataset,args.output,args.jobs)
