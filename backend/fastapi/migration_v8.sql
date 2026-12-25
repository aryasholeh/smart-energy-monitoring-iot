BEGIN;
CREATE TABLE IF NOT EXISTS public.v8_operating_sessions (
    session_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id varchar NOT NULL,
    operating_condition varchar NOT NULL,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    ended_at timestamptz,
    CONSTRAINT v8_valid_session_times CHECK (ended_at IS NULL OR ended_at >= started_at),
    CONSTRAINT v8_known_operation CHECK (
        (device_id = 'KIPAS-01' AND operating_condition IN ('SPEED_1','SPEED_2','SPEED_3'))
        OR (device_id = 'LAMPU-01' AND operating_condition = 'ON')
        OR (device_id = 'MAGIC-COM-02' AND operating_condition IN ('COOK','WARM'))
        OR (device_id = 'MESIN-CUCI-01' AND operating_condition IN ('WASH','JEDA_BILAS_MANUAL','SPIN'))
    )
);
CREATE UNIQUE INDEX IF NOT EXISTS v8_one_active_session_per_device
    ON public.v8_operating_sessions(device_id) WHERE ended_at IS NULL;
COMMIT;
