import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

try:
    import obsws_python as obs
    OBS_AVAILABLE = True
except ImportError:
    OBS_AVAILABLE = False


class OBSController:
    def __init__(self):
        self.client = None
        self.connected = False

    def connect(self, host: str, port: int, password: str) -> bool:
        if not OBS_AVAILABLE:
            logger.error("obsws-python not installed")
            return False
        try:
            self.client = obs.ReqClient(host=host, port=port, password=password, timeout=5)
            self.connected = True
            logger.info(f"Connected to OBS at {host}:{port}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to OBS: {e}")
            self.connected = False
            return False

    def disconnect(self):
        if self.client:
            try:
                self.client.disconnect()
            except Exception:
                pass
        self.connected = False

    def switch_scene(self, scene_name: str) -> bool:
        if not self.connected:
            return False
        try:
            self.client.set_current_program_scene(scene_name)
            return True
        except Exception as e:
            logger.error(f"Failed to switch scene to '{scene_name}': {e}")
            return False

    def get_scenes(self) -> List[str]:
        if not self.connected:
            return []
        try:
            response = self.client.get_scene_list()
            return [scene["sceneName"] for scene in response.scenes]
        except Exception as e:
            logger.error(f"Failed to get scenes: {e}")
            return []

    def get_inputs(self) -> List[str]:
        if not self.connected:
            return []
        try:
            response = self.client.get_input_list()
            return [inp["inputName"] for inp in response.inputs]
        except Exception as e:
            logger.error(f"Failed to get inputs: {e}")
            return []

    def start_stream(self) -> bool:
        if not self.connected:
            return False
        try:
            self.client.start_stream()
            return True
        except Exception as e:
            logger.error(f"Failed to start stream: {e}")
            return False

    def stop_stream(self) -> bool:
        if not self.connected:
            return False
        try:
            self.client.stop_stream()
            return True
        except Exception as e:
            logger.error(f"Failed to stop stream: {e}")
            return False

    def get_stream_status(self) -> dict:
        if not self.connected:
            return {"active": False, "reconnecting": False, "timecode": "00:00:00"}
        try:
            r = self.client.get_stream_status()
            return {
                "active": r.output_active,
                "reconnecting": r.output_reconnecting,
                "timecode": getattr(r, "output_timecode", "00:00:00"),
            }
        except Exception as e:
            logger.error(f"Failed to get stream status: {e}")
            return {"active": False, "reconnecting": False, "timecode": "00:00:00"}

    def set_stream_key(self, stream_key: str, server: str = "rtmp://a.rtmp.youtube.com/live2") -> bool:
        if not self.connected:
            return False
        try:
            self.client.set_stream_service_settings(
                stream_service_type="rtmp_common",
                stream_service_settings={"server": server, "key": stream_key},
            )
            return True
        except Exception as e:
            logger.error(f"Failed to set stream key: {e}")
            return False

    def set_browser_source_url(self, source_name: str, url: str) -> bool:
        if not self.connected:
            return False
        try:
            self.client.set_input_settings(
                name=source_name,
                settings={"url": url},
                overlay=True,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to set browser source URL for '{source_name}': {e}")
            return False
