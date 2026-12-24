"""API V8: isolated from the legacy endpoint and research tables."""
from functools import lru_cache
from pathlib import Path
import logging
import math
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from random_forest.predict_energy_v8 import EnergyPredictorV8, ROUTES

LOG = logging.getLogger(__name__)
MODEL_DIR = Path(__file__).resolve().parent / "random_forest" / "model_v8_final"


@lru_cache(maxsize=1)
def load_predictor():
    return EnergyPredictorV8(MODEL_DIR)


class StartSession(BaseModel):
    device_id: str
    operating_condition: str


def create_v8_router(get_db, sensor_limits, general_limits, predictor_loader=load_predictor):
    router = APIRouter(tags=["Prediksi V8"])
    devices = {device for device, _ in ROUTES}

    def fail_db(db, exc):
        db.rollback()
        LOG.exception("V8 database operation failed")
        raise HTTPException(503, "Database V8 tidak tersedia. Periksa migrasi dan koneksi.") from exc

    def active(db, device, lock=False):
        sql = """SELECT session_id, device_id, operating_condition, started_at, ended_at
                 FROM public.v8_operating_sessions
                 WHERE device_id=:device AND ended_at IS NULL"""
        if lock:
            sql += " FOR SHARE"
        return db.execute(text(sql), {"device": device}).mappings().first()

    def known_device(device):
        if device not in devices:
            raise HTTPException(422, "Perangkat tidak terdaftar pada V8.")

    def validate_current(row, pair):
        limits = sensor_limits.get(pair)
        if limits is None:
            raise HTTPException(422, "Batas sensor untuk kondisi ini tidak tersedia.")
        ranges = dict(general_limits)
        ranges.update({k: {"min": 0, "max": limits[k]} for k in ("power", "current")})
        result = dict(row)
        for field, bounds in ranges.items():
            try:
                value = float(row[field])
                if isinstance(row[field], bool) or not math.isfinite(value):
                    raise ValueError()
            except (KeyError, TypeError, ValueError, OverflowError):
                raise HTTPException(422, f"Pembacaan terbaru: {field} tidak valid.")
            if not bounds["min"] <= value <= bounds["max"]:
                raise HTTPException(422, f"Pembacaan terbaru: {field} di luar batas validasi.")
            result[field] = value
        return result

    def data_rows(db, session, limit=3):
        return db.execute(text("""
            SELECT id, device_id, recorded_at, voltage, current, power,
                   frequency, power_factor
            FROM public.energy_readings
            WHERE device_id=:device AND recorded_at >= :started
            ORDER BY recorded_at DESC, id DESC
            LIMIT :limit
        """), {"device": session["device_id"], "started": session["started_at"],
               "limit": limit}).mappings().all()

    def verify_fresh(db, row):
        now = db.execute(text("SELECT clock_timestamp()")).scalar_one()
        age = (now - row["recorded_at"]).total_seconds()
        if age < 0 or age >= 10:
            raise HTTPException(409, "Pembacaan belum valid atau horizon 10 detik telah berakhir. Tunggu data baru.")
        return age, now

    @router.post("/api/v8/sessions/start", status_code=201)
    def start_session(request: StartSession, db=Depends(get_db)):
        pair = (request.device_id, request.operating_condition)
        if pair not in ROUTES:
            raise HTTPException(422, "Kombinasi perangkat/kondisi tidak dikenal.")
        try:
            result = db.execute(text("""
                INSERT INTO public.v8_operating_sessions
                    (device_id, operating_condition, started_at)
                VALUES (:device, :condition, clock_timestamp())
                ON CONFLICT (device_id) WHERE ended_at IS NULL DO NOTHING
                RETURNING session_id, device_id, operating_condition, started_at, ended_at
            """), {"device": pair[0], "condition": pair[1]}).mappings().first()
            if result is None:
                db.rollback()
                raise HTTPException(409, "Tutup sesi aktif sebelum membuka sesi baru.")
            payload = dict(result)
            db.commit()
            return payload
        except SQLAlchemyError as exc:
            fail_db(db, exc)

    @router.post("/api/v8/sessions/{session_id}/close")
    def close_session(session_id: int, db=Depends(get_db)):
        try:
            result = db.execute(text("""
                UPDATE public.v8_operating_sessions SET ended_at=clock_timestamp()
                WHERE session_id=:sid AND ended_at IS NULL
                RETURNING session_id, device_id, operating_condition, started_at, ended_at
            """), {"sid": session_id}).mappings().first()
            if result is None:
                db.rollback()
                raise HTTPException(404, "Sesi aktif tidak ditemukan.")
            payload = dict(result)
            db.commit()
            return payload
        except SQLAlchemyError as exc:
            fail_db(db, exc)

    @router.get("/api/v8/sessions/active")
    def get_active(device_id: str, db=Depends(get_db)):
        known_device(device_id)
        try:
            row = active(db, device_id)
            return {"active": row is not None, "session": dict(row) if row else None}
        except SQLAlchemyError as exc:
            fail_db(db, exc)

    @router.get("/api/predict-energy-v8")
    def predict(device_id: str, db=Depends(get_db)):
        known_device(device_id)
        try:
            session = active(db, device_id, lock=True)
            if session is None:
                raise HTTPException(409, "Belum ada sesi operasi V8 aktif.")
            pair = (device_id, session["operating_condition"])
            if pair not in ROUTES:
                raise HTTPException(409, "Kondisi sesi tidak dikenal.")
            rows = data_rows(db, session)
            if not rows:
                raise HTTPException(404, "Belum ada pembacaan sejak sesi dimulai.")
            verify_fresh(db, rows[0])
            current = validate_current(rows[0], pair)
            identity = {"device_id": device_id, "operating_condition": pair[1],
                        "session_id": session["session_id"]}
            current.update(identity)
            history = []
            history_validation = "OK"
            for raw in reversed(rows[1:]):
                try:
                    previous = validate_current(raw, pair)
                except HTTPException:
                    # Never skip an invalid sample to join non-adjacent observations.
                    history = []
                    history_validation = "INVALID_PREVIOUS_SENSOR_READING"
                    break
                previous.update(identity)
                history.append(previous)
            try:
                prediction = predictor_loader().predict(current, history)
            except Exception as exc:
                LOG.exception("V8 inference failed")
                raise HTTPException(503, "Model V8 tidak tersedia atau inferensi gagal.") from exc
            # Refuse a forecast if a newer reading is already observable.
            latest = data_rows(db, session, limit=1)
            if not latest or latest[0]["id"] != current["id"]:
                raise HTTPException(409, "Pembacaan baru tersedia saat inferensi. Ulangi permintaan.")
            age, now = verify_fresh(db, rows[0])
            return {
                "status": "success", **prediction,
                "id_pembacaan": current["id"],
                "generated_at": now.isoformat(),
                "reading_age_seconds": age,
                "remaining_horizon_seconds": 10 - age,
                "timestamp_basis": "DATABASE_RECORDED_AT",
                "history_validation": history_validation,
                "sensor_data": {k: current[k] for k in
                                ("voltage", "current", "power", "frequency", "power_factor")}
            }
        except SQLAlchemyError as exc:
            fail_db(db, exc)

    return router
