from mcp.server.fastmcp import FastMCP
from datetime import datetime, timezone
from typing import Optional, List
from . import auth

mcp = FastMCP("Google Calendar Manager", host="0.0.0.0", port=8000)

@mcp.tool()
async def list_events(max_results: int = 10) -> str:
    """List upcoming events on the user's primary calendar starting from now."""
    try:
        service = auth.get_calendar_service()
        # Timezone aware UTC generation
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        
        events_result = service.events().list(
            calendarId='primary', 
            timeMin=now,
            maxResults=max_results, 
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        if not events:
            return "No upcoming events found."
            
        result = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            result.append(f"- {event['summary']} ({start}) [ID: {event['id']}]")
        return "\n".join(result)
    except Exception as e:
        return f"Failed to list calendar events: {str(e)}"

@mcp.tool()
async def create_event(
    summary: str, 
    start_time: str, 
    end_time: str, 
    description: Optional[str] = None, 
    timezone_str: str = "UTC", 
    attendees: Optional[List[str]] = None
) -> str:
    """
    Create a new event on the primary calendar.
    - start_time and end_time must be ISO 8601 strings (e.g. '2026-07-15T14:00:00')
    """
    try:
        service = auth.get_calendar_service()
        
        event_body = {
            'summary': summary,
            'description': description,
            'start': {
                'dateTime': start_time,
                'timeZone': timezone_str,
            },
            'end': {
                'dateTime': end_time,
                'timeZone': timezone_str,
            },
        }
        
        if attendees:
            event_body['attendees'] = [{'email': email} for email in attendees]
            
        created_event = service.events().insert(calendarId='primary', body=event_body).execute()
        return f"Event created successfully! Link: {created_event.get('htmlLink')}"
    except Exception as e:
        return f"Failed to create event: {str(e)}"

@mcp.tool()
async def find_free_slots(start_search: str, end_search: str, timezone_str: str = "UTC") -> str:
    """Check the calendar for busy periods and output alternative open time slots."""
    try:
        service = auth.get_calendar_service()
        
        # Ensure timestamps are RFC3339 compliant for the freebusy API
        def ensure_rfc3339(ts: str) -> str:
            """Convert a timestamp to RFC3339 format with Z suffix."""
            if ts.endswith('Z'):
                return ts
            # If it contains a timezone offset, parse and convert to UTC
            try:
                dt = datetime.fromisoformat(ts)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            except ValueError:
                # Fallback: assume UTC if we can't parse
                return ts + 'Z'
        
        body = {
            "timeMin": ensure_rfc3339(start_search),
            "timeMax": ensure_rfc3339(end_search),
            "items": [{"id": "primary"}]
        }
        
        free_busy_result = service.freebusy().query(body=body).execute()
        busy_slots = free_busy_result['calendars']['primary']['busy']
        
        if not busy_slots:
            return f"The entire window from {start_search} to {end_search} is entirely free."
            
        formatted_busy = []
        for slot in busy_slots:
            formatted_busy.append(f"Busy: {slot['start']} to {slot['end']}")
            
        return "Found conflicts during your requested search window:\n" + "\n".join(formatted_busy)
    except Exception as e:
        return f"Failed to check free/busy status: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport='sse')