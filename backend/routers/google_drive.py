
import os
from pathlib import Path
# Allow HTTP only for local development.
# Remove this setting before production deployment.
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Request
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

# Load backend environment variables
BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly"
]

TOKEN_FILE = BACKEND_DIR / ".google_drive_token.json"

router = APIRouter(
    prefix="/integrations/google-drive",
    tags=["Google Drive Integration"]
)

# Temporarily store OAuth state and PKCE verifier during local development.
pending_states = {}


def validate_configuration():
    if not CLIENT_ID or not CLIENT_SECRET or not REDIRECT_URI:
        raise HTTPException(
            status_code=500,
            detail="Google Drive OAuth configuration is incomplete."
        )


def create_oauth_flow(state=None):
    validate_configuration()

    client_config = {
        "web": {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [REDIRECT_URI]
        }
    }

    return Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        state=state,
        redirect_uri=REDIRECT_URI
    )


def save_credentials(credentials):
    TOKEN_FILE.write_text(credentials.to_json())


def get_credentials():
    if not TOKEN_FILE.exists():
        raise HTTPException(
            status_code=401,
            detail="Google Drive is not connected. Authorise Google first."
        )

    credentials = Credentials.from_authorized_user_file(
        str(TOKEN_FILE),
        SCOPES
    )

    if credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(GoogleRequest())
            save_credentials(credentials)
        except Exception:
            raise HTTPException(
                status_code=401,
                detail="Google authorisation expired. Please reconnect."
            )

    if not credentials.valid:
        raise HTTPException(
            status_code=401,
            detail="Google credentials are invalid. Please reconnect."
        )

    return credentials


def get_drive_service():
    credentials = get_credentials()

    return build(
        "drive",
        "v3",
        credentials=credentials,
        cache_discovery=False
    )


@router.get("/status")
def connection_status():
    return {
        "connected": TOKEN_FILE.exists(),
        "provider": "Google Drive"
    }


@router.get("/auth-url")
def get_authorisation_url():
    flow = create_oauth_flow()

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    pending_states[state] = flow.code_verifier

    return {
        "authorization_url": authorization_url,
        "message": "Open this URL to authorise SupplyIQ."
    }


@router.get("/callback")
def oauth_callback(
    request: Request,
    state: str = None,
    error: str = None
):
    if error:
        raise HTTPException(
            status_code=400,
            detail=f"Google authorisation failed: {error}"
        )

    if not state or state not in pending_states:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OAuth state. Start again."
        )

    # Retrieve the original PKCE verifier.
    code_verifier = pending_states.pop(state)

    try:
        flow = create_oauth_flow(state=state)

        # Restore the verifier from the original OAuth request.
        flow.code_verifier = code_verifier

        flow.fetch_token(
            authorization_response=str(request.url)
        )

        credentials = flow.credentials
        save_credentials(credentials)

        return {
            "connected": True,
            "message": "Google Drive connected successfully to SupplyIQ."
        }

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Google authorisation error: {str(exc)}"
        )


@router.get("/folders")
def list_google_drive_folders():
    service = get_drive_service()

    try:
        response = service.files().list(
            q=(
                "mimeType='application/vnd.google-apps.folder' "
                "and trashed=false"
            ),
            pageSize=1000,
            orderBy="name",
            includeItemsFromAllDrives=True,
            supportsAllDrives=True,
            fields="nextPageToken,files(id,name,mimeType,modifiedTime)"
        ).execute()

        return {
            "folders": response.get("files", [])
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve Google Drive folders: {str(exc)}"
        )


@router.get("/files")
def list_folder_files(folder_id: str):
    service = get_drive_service()

    try:
        response = service.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            pageSize=1000,
            orderBy="name",
            includeItemsFromAllDrives=True,
            supportsAllDrives=True,
            fields=(
                "nextPageToken,"
                "files(id,name,mimeType,size,modifiedTime,webViewLink)"
            )
        ).execute()

        return {
            "folder_id": folder_id,
            "files": response.get("files", [])
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve folder files: {str(exc)}"
        )
