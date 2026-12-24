
from sqlalchemy import Column, BigInteger, String, Numeric, DateTime, func
from database import Base


class EnergyReading(Base):
    __tablename__ = "energy_readings"

    id = Column(BigInteger, primary_key=True, index=True)
    device_id = Column(String(50), nullable=False)

    voltage = Column(Numeric(10, 2), nullable=True)
    current = Column(Numeric(10, 3), nullable=True)
    power = Column(Numeric(10, 2), nullable=True)
    energy = Column(Numeric(12, 3), nullable=True)
    frequency = Column(Numeric(8, 2), nullable=True)
    power_factor = Column(Numeric(5, 3), nullable=True)

    recorded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )