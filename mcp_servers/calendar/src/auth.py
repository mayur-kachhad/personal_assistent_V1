import os
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build, Resource
from dotenv import load_dotenv

load_dotenv()

SCOPES = ['https://www.googleapis.com/auth/calendar']

CLIENT_SECRETS_FILE = os.getenv("GOOGLE_CLIENT_SECRETS_FILE", "client_secret.json")
TOKEN_FILE = os.getenv("GOOGLE_TOKEN_FILE", "token.json")

def get_calendar_service() -> Resource:
    """Authenticates the user and returns an initialized Google Calendar API service instance."""
    creds = None
    
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CLIENT_SECRETS_FILE):
                raise FileNotFoundError(
                    f"Missing client secrets file: {CLIENT_SECRETS_FILE}. "
                    "Please download it from Google Cloud Console."
                )
            
            # Detect if running inside Docker to avoid indefinite hanging
            if os.path.exists('/.dockerenv'):
                print("\n[ERROR] Authentication required but running inside headless Docker container!", file=sys.stderr)
                print(f"Please run this authentication step locally on your host machine first to generate {TOKEN_FILE}.\n", file=sys.stderr)
                raise PermissionError("Authentication required. Run script locally to generate token.json first.")
            
            # Fallback for local initialization
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
            
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())

    return build('calendar', 'v3', credentials=creds)