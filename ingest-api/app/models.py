""" Reading contract between sensor-simulator, ingest-apy and analyser.

Every reading POSTed to /readings is validated against this model before it is 
pushed to the Redis queue. analyzer can assume every message in the queue 
matches this shape.
"""
from typing import Literal
from pydantic import (BaseModel, AwareDatetime, ConfigDict
                      , Field, StrictFloat, model_validator)


# Physical plausibility limits, NOT alert thresholds.
# Values outside these come from a broken sensor and are rejected with 422
# Alert thresholds (e.g. CO2 > 10000) live in analyzer and are editable from the UI.
RANGES = {
    "temperature": (-30, 60),   # degrees celsius
    "co2"        : (0, 10000),  # ppm
    "occupancy"  : (0, 300),    # people in the room, whole numbers only
}

class Reading(BaseModel):
    """One measurement from one sensor in one room"""
    model_config = ConfigDict(
        extra="forbid",  # unknown fields are rejected, not silently dropped
        json_schema_extra={"examples": [
            {"room": "EC105", "type": "co2", "value": 1120, "ts": "2026-12-04T13:00:00Z"}
        ]},
    )

    room : str = Field(pattern=r"^[A-Z]{1,3}\d{1,4}$")
    type : Literal["temperature", "co2", "occupancy"]
    value: StrictFloat
    ts   : AwareDatetime

    @model_validator(mode="after")
    def check_range(self):
        """Reject values that are physically impossible for their type."""
        lo, hi = RANGES[self.type]

        if not lo <= self.value <= hi:
            raise ValueError(f"{self.type} value {self.value} outside [{lo}, {hi}]")

        if self.type == "occupancy" and not self.value.is_integer():
            raise ValueError("Occupancy must be a whole number")

        return self