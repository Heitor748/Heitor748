import os
import pickle
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

try:
    from googleapiclient.discovery import build
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    YOUTUBE_AVAILABLE = True
except ImportError:
    YOUTUBE_AVAILABLE = False

SCOPES = ["https://www.googleapis.com/auth/youtube"]


class YouTubeAPI:
    def __init__(self):
        self.service = None
        self.credentials_file: Optional[str] = None
        self._token_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt_token.pickle")

    def set_credentials_file(self, path: str):
        self.credentials_file = path

    def authenticate(self) -> bool:
        if not YOUTUBE_AVAILABLE:
            logger.error("Google API libraries not installed")
            return False
        if not self.credentials_file or not os.path.exists(self.credentials_file):
            logger.error("Credentials file not found: %s", self.credentials_file)
            return False

        creds = None
        if os.path.exists(self._token_file):
            with open(self._token_file, "rb") as f:
                creds = pickle.load(f)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            with open(self._token_file, "wb") as f:
                pickle.dump(creds, f)

        try:
            self.service = build("youtube", "v3", credentials=creds)
            logger.info("YouTube API authenticated successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to build YouTube service: {e}")
            return False

    def is_authenticated(self) -> bool:
        return self.service is not None

    def get_scheduled_broadcasts(self) -> List[dict]:
        if not self.service:
            return []
        try:
            response = (
                self.service.liveBroadcasts()
                .list(
                    part="id,snippet,status,contentDetails",
                    broadcastStatus="upcoming",
                    maxResults=50,
                )
                .execute()
            )
            return response.get("items", [])
        except Exception as e:
            logger.error(f"Failed to get scheduled broadcasts: {e}")
            return []

    def get_broadcast_stream_key(self, broadcast_id: str) -> Optional[str]:
        if not self.service:
            return None
        try:
            broadcast = (
                self.service.liveBroadcasts()
                .list(part="contentDetails", id=broadcast_id)
                .execute()
            )
            items = broadcast.get("items", [])
            if not items:
                return None

            stream_id = items[0]["contentDetails"]["boundStreamId"]
            stream = (
                self.service.liveStreams()
                .list(part="cdn", id=stream_id)
                .execute()
            )
            stream_items = stream.get("items", [])
            if not stream_items:
                return None

            return stream_items[0]["cdn"]["ingestionInfo"]["streamName"]
        except Exception as e:
            logger.error(f"Failed to get stream key for broadcast '{broadcast_id}': {e}")
            return None
