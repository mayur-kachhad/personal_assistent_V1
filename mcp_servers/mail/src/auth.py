import os
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build, Resource
from dotenv import load_dotenv

load_dotenv()

# CRITICAL FIX: Added gmail.send so your agent can actually dispatch emails
SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.send'
]

CLIENT_SECRETS_FILE = os.getenv("GOOGLE_CLIENT_SECRETS_FILE", "client_secret.json")
TOKEN_FILE = os.getenv("GOOGLE_TOKEN_FILE", "token.json")

def get_gmail_service() -> Resource:
    """Authenticates the user and returns an initialized Gmail API service instance."""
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
            
            # Docker headless safety check
            if os.path.exists('/.dockerenv'):
                print("\n[ERROR] Authentication required but running inside headless Docker container!", file=sys.stderr)
                print(f"Please run this authentication step locally on your host machine first to generate {TOKEN_FILE}.\n", file=sys.stderr)
                raise PermissionError("Authentication required. Run script locally to generate token.json first.")
            
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
            
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())

    return build('gmail', 'v1', credentials=creds) # Note: Gmail API is v1, not v3 like Calendar