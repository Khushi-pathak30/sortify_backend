from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey, BigInteger, JSON
from sqlalchemy.orm import relationship

from app.models.base import Base


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(64), unique=True, index=True, nullable=False)
    camera_id = Column(String(64), unique=True, index=True, nullable=False)
    timestamp = Column(BigInteger, nullable=False)
    distance_cm = Column(Integer, nullable=False)
    metal_detected = Column(Boolean, nullable=False)
    ir_active = Column(Boolean, nullable=False)
    servo_angle = Column(Integer, nullable=False)
    wifi_dbm = Column(Integer, nullable=False)
    cloud_connected = Column(Boolean, nullable=False)
    objects_in_frame = Column(Integer, nullable=False)
    avg_processing_ms = Column(Integer, nullable=False)

    components = relationship("Component", back_populates="device", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="device", cascade="all, delete-orphan")


class Component(Base):
    __tablename__ = "components"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(64), nullable=False)
    type = Column(String(64), nullable=False)
    online = Column(Boolean, nullable=False)
    detail = Column(String(128), nullable=False)
    value = Column(String(128), nullable=True)

    device = relationship("Device", back_populates="components")


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(64), unique=True, index=True, nullable=False)
    timestamp = Column(BigInteger, nullable=False)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    bin = Column(String(64), nullable=False)
    area = Column(String(128), nullable=False)
    waste = Column(String(64), nullable=False)
    confidence = Column(Float, nullable=False)
    weight_kg = Column(Float, nullable=False)
    inference_ms = Column(Integer, nullable=False)
    frame_id = Column(Integer, nullable=False)

    device = relationship("Device", back_populates="events")


class CameraFeed(Base):
    __tablename__ = "camera_feeds"

    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(String(64), unique=True, index=True, nullable=False)
    resolution = Column(String(64), nullable=False)
    fps = Column(Integer, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    frame_id = Column(Integer, nullable=False)
    timestamp = Column(String(64), nullable=False)
    stream_url = Column(String(256), nullable=False)
    model = Column(String(128), nullable=False)
    detections = Column(JSON, nullable=False)
