"""Train the frozen V7 routing policy for deployment, using all 3 days.
This is not another test experiment. Requires the existing V7 script/results.
The final RF is global, not trained only on WASH, matching the validated model.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import platform
import joblib
import numpy as np
import pandas as pd
import sklearn
from experiment_v7_nested_day_validation import build_data, make_model, TARGET, GROUP
from predict_energy_v8 import (EnergyPredictorV8, FEATURES, CURRENT, HISTORY, ROUTES,
                              VERSION, MODEL_NAME, HORIZON_SECONDS,
                              MAX_HISTORY_GAP_SECONDS, sha256, build_features)

BASE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_v7(v7, data):
    select = pd.read_csv(v7/"pemilihan_model_per_fold.csv")
    select = select[select.route.eq("V7_EQUAL_SESSION")]
    require(len(select)==27 and not select.duplicated(
        ["device_id","operating_condition","outer_day"]).any(), "27 pilihan V7 diperlukan.")
    require(set(select.outer_day)=={1,2,3}, "Fold V7 tidak lengkap.")
    for day, group in select.groupby("outer_day"):
        actual = {(r.device_id,r.operating_condition):r.model for r in group.itertuples()}
        require(actual==ROUTES, f"Pilihan model V7 hari {day} berbeda. Tinjau sebelum finalisasi.")
    oof = pd.read_csv(v7/"hasil_prediksi_oof_v7.csv")
    keys = GROUP + ["id_pembacaan"]
    require(len(oof)==len(data) and not oof.duplicated(keys).any(),"OOF tidak lengkap.")
    check=data[keys+[TARGET]].merge(oof[keys+[TARGET,"outer_day"]],
        on=keys,how="inner",validate="one_to_one",suffixes=("_new","_v7"))
    require(len(check)==len(data) and check.research_day.eq(check.outer_day).all()
            and np.allclose(check[TARGET+"_new"],check[TARGET+"_v7"],rtol=0,atol=1e-12),
            "Dataset tidak cocok dengan V7.")
    route_expected = [ROUTES[(d,c)] for d,c in zip(oof.device_id,oof.operating_condition)]
    require(np.array_equal(route_expected,oof.selected_V7_EQUAL_SESSION.to_numpy()),
            "Routing OOF V7 tidak cocok.")
    for method in ["BASELINE_POWER","RF_FULL_LAG"]:
        sel=oof.selected_V7_EQUAL_SESSION.eq(method)
        require(np.allclose(oof.loc[sel,"V7_EQUAL_SESSION"],oof.loc[sel,method],rtol=0,atol=1e-12),
                "Prediksi gabungan V7 tidak cocok.")
    y=oof[TARGET].to_numpy(float)*1000
    pred=oof["V7_EQUAL_SESSION"].to_numpy(float)*1000
    require(np.isfinite(y).all() and np.isfinite(pred).all(),"OOF nonfinite.")
    error=pred-y
    return {"MAE_Wh":float(np.mean(abs(error))),"RMSE_Wh":float(np.sqrt(np.mean(error**2))),
            "R2":float(1-np.sum(error**2)/np.sum((y-y.mean())**2)),
            "WAPE_percent":float(100*np.sum(abs(error))/np.sum(abs(y))),
            "note":"V7 retrospective internal outer OOF; not a score of the final refitted model."}


def smoke_and_replay(stage, dataset, ready, model):
    predictor=EnergyPredictorV8(stage)
    raw=pd.read_csv(dataset)
    raw["waktu_pembacaan"]=pd.to_datetime(raw.waktu_pembacaan,utc=True)
    raw=raw.sort_values(GROUP+["waktu_pembacaan"])
    ready_index=ready.set_index(GROUP+["id_pembacaan"],verify_integrity=True)
    records=[]
    case=None
    for key, group in raw.groupby(GROUP,sort=False):
        history=[]
        for reading in group.to_dict("records"):
            result=predictor.predict(reading,history)
            index=(*key, reading["id_pembacaan"])
            has_label=index in ready_index.index
            result.update(research_day=reading["research_day"],id_pembacaan=reading["id_pembacaan"],
                          eligible_v7=has_label)
            if has_label:
                result[TARGET]=float(ready_index.loc[index,TARGET])
            if result["prediction_method"]=="RF_FULL_LAG":
                if case is None:
                    case=(reading.copy(),[r.copy() for r in history])
            records.append(result)
            history=(history+[reading])[-2:]
    require(case is not None,"Tidak menemukan sampel RF untuk smoke test.")
    current,hist=case
    tests=[]
    def test(name, actual, expected):
        ok=actual==expected
        tests.append({"test":name,"actual":actual,"expected":expected,"passed":ok})
        require(ok,f"Smoke test gagal: {name} ({actual})")
    test("RF valid",predictor.predict(current,hist)["prediction_method"],"RF_FULL_LAG")
    test("warm-up",predictor.predict(current,[])["routing_reason"],"WARMUP_HISTORY")
    test("session mismatch",predictor.predict(current,[hist[0],dict(hist[1],session_id="OTHER")])["routing_reason"],
         "SESSION_OR_CONDITION_CHANGED")
    test("future or duplicate timestamp",predictor.predict(current,[hist[0],dict(hist[1],waktu_pembacaan=current["waktu_pembacaan"])])["routing_reason"],
         "HISTORY_NOT_STRICTLY_IN_PAST")
    test("history gap",predictor.predict(current,[dict(hist[0],waktu_pembacaan=current["waktu_pembacaan"]-pd.Timedelta(seconds=40)),
        dict(hist[1],waktu_pembacaan=current["waktu_pembacaan"]-pd.Timedelta(seconds=20))])["routing_reason"],
        "HISTORY_GAP_TOO_LARGE")
    test("known baseline",predictor.predict(dict(current,operating_condition="SPIN"),hist)["routing_reason"],
         "KNOWN_BASELINE_ROUTE")
    test("unknown condition",predictor.predict(dict(current,operating_condition="UNKNOWN"),hist)["routing_reason"],
         "UNKNOWN_DEVICE_OR_CONDITION")
    test("missing current RF feature",predictor.predict(dict(current,current=None),hist)["routing_reason"],
         "INVALID_RF_FEATURES")
    try:
        predictor.predict(dict(current,power=-1),hist)
    except ValueError:
        bad_power=True
    else:
        bad_power=False
    test("negative power rejected",bad_power,True)
    features=build_features(current,hist)
    expected=float(model.predict(pd.DataFrame([features],columns=FEATURES))[0])
    got=predictor.predict(current,hist)["predicted_energy_kwh"]
    test("reload prediction parity",bool(np.isclose(expected,got,rtol=0,atol=1e-12)),True)
    out=pd.DataFrame(records)
    out.to_csv(stage/"replay_sensor_v8.csv",index=False)
    pd.DataFrame(tests).to_csv(stage/"smoke_tests_v8.csv",index=False)
    print("\n===== REPLAY ROUTING (BUKAN UJI AKURASI) =====")
    print(out.groupby(["prediction_method","routing_reason"]).size().to_string())
    print(f"Smoke tests: {len(tests)}/{len(tests)} lulus")
    print("Contoh respons:",json.dumps(predictor.predict(current,hist),default=str,indent=2))
    return out


def train(dataset,v7,output,jobs):
    require(not output.exists(), f"Folder sudah ada: {output}. Gunakan --output folder baru.")
    ready,_,_=build_data(dataset)
    require(len(ready)==2531 and ready.group_id.nunique()==27,"Cakupan dataset berbeda dari V7.")
    validation=validate_v7(v7,ready)
    print("===== VALIDASI INTERNAL V7 (LOKAL) =====")
    print(json.dumps(validation,indent=2))
    print("\n===== TRAIN MODEL FINAL =====")
    print(f"Training: {len(ready)} sampel, {ready.group_id.nunique()} sesi, hari 1-3")
    model=make_model(CURRENT+HISTORY,["device_id","operating_condition"],jobs)
    model.fit(ready[FEATURES],ready[TARGET])
    require(list(model.feature_names_in_)==FEATURES,"Kontrak fitur model salah.")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v8_",dir=output.parent) as tmp:
        stage=Path(tmp)/"artifact"
        stage.mkdir()
        joblib.dump(model,stage/MODEL_NAME,compress=3)
        metadata={
            "version":VERSION,"model_name":"RF_FULL_LAG","training_days":[1,2,3],
            "training_rows":len(ready),"training_sessions":ready.group_id.nunique(),
            "training_rows_by_day":{str(k):int(v) for k,v in ready.research_day.value_counts().items()},
            "target":TARGET,"unit":"kWh","horizon_seconds":HORIZON_SECONDS,
            "features":FEATURES,"history_length":2,"max_history_gap_seconds":MAX_HISTORY_GAP_SECONDS,
            "history_gap_policy":"Runtime conservative fallback; not separately validated in V7.",
            "routes":[{"device_id":d,"operating_condition":c,"model":m} for (d,c),m in ROUTES.items()],
            "unknown_route":"BASELINE_POWER","validation_v7":validation,
            "model_sha256":sha256(stage/MODEL_NAME),"dataset_sha256":sha256(dataset),
            "v7_selection_sha256":sha256(v7/"pemilihan_model_per_fold.csv"),
            "v7_oof_sha256":sha256(v7/"hasil_prediksi_oof_v7.csv"),
            "sklearn_version":sklearn.__version__,"numpy_version":np.__version__,
            "pandas_version":pd.__version__,"joblib_version":joblib.__version__,
            "python_version":platform.python_version(),
            "parameters":{"n_estimators":300,"max_features":1.0,"min_samples_leaf":2,"random_state":42},
            "status":"trained on all three days; no independent final test; not integrated into FastAPI"
        }
        (stage/"metadata_v8.json").write_text(json.dumps(metadata,indent=2,ensure_ascii=False),
                                              encoding="utf-8")
        smoke_and_replay(stage,dataset,ready,model)
        shutil.move(str(stage),str(output))
    print("\nV8 tersimpan:",output)
    print("Model lama tidak diubah. Replay menguji routing, bukan akurasi out-of-sample.")
    print("FastAPI belum diubah.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,default=BASE/"energy_prediction_dataset.csv")
    p.add_argument("--v7",type=Path,default=BASE/"hasil_v7_nested_day_validation")
    p.add_argument("--output",type=Path,default=BASE/"model_v8_final")
    p.add_argument("--jobs",type=int,default=-1)
    a=p.parse_args()
    train(a.dataset,a.v7,a.output,a.jobs)
