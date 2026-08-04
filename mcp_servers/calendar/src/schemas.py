from pydantic import BaseModel, Field
from typing import Optional, List

class EventCreate(BaseModel):
    summary: str = Field(..., description="The title of the calendar event")
    description: Optional[str] = Field(None, description="Detailed description or notes for the event")
    start_time: str = Field(..., description="Start date and time of the event (ISO 8601 string, e.g., '2026-07-15T10:00:00')")
    end_time: str = Field(..., description="End date and time of the event (ISO 8601 string, e.g., '2026-07-15T11:00:00')")
    timezone: str = Field("UTC", description="The timezone of the event, e.g., 'America/New_York', 'Asia/Kolkata'")
    attendees: Optional[List[str]] = Field(None, description="List of email addresses for attendees")

class FreeSlotSearch(BaseModel):
    start_search: str = Field(..., description="The beginning of the time range to scan for free slots (ISO 8601 string)")
    end_search: str = Field(..., description="The end of the time range to scan for free slots (ISO 8601 string)")
    timezone: str = Field("UTC", description="The timezone for the search range")