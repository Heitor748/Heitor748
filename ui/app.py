import logging
import threading

import customtkinter as ctk

from core.browser_controller import BrowserController
from core.obs_controller import OBSController
from core.scheduler import LiveScheduler
from core.youtube_api import YouTubeAPI
from utils.config_manager import ConfigManager

logger = logging.getLogger(__name__)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

SIDEBAR_BG = "#0f0f1a"
SIDEBAR_HOVER = "#1e1e3a"
SIDEBAR_ACTIVE = "#2d2d4e"
ACCENT = "#4fc3f7"


class LivePilotApp:
    def __init__(self):
        self.config = ConfigManager()
        self.obs = OBSController()
        self.youtube = YouTubeAPI()
        self.browser = BrowserController()
        self.scheduler = LiveScheduler()

        self.root = ctk.CTk()
        self.root.title("LivePilot")
        self.root.geometry("1150x700")
        self.root.minsize(950, 620)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        try:
            self.root.iconbitmap("assets/icon.ico")
        except Exception:
            pass

        self._build_layout()
        self._init_services()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_layout(self):
        self.sidebar = ctk.CTkFrame(self.root, width=210, corner_radius=0, fg_color=SIDEBAR_BG)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=15, pady=(28, 8))
        ctk.CTkLabel(
            logo_frame,
            text="LivePilot",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=ACCENT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            logo_frame,
            text="Automação de Lives",
            font=ctk.CTkFont(size=11),
            text_color="gray50",
        ).pack(anchor="w")

        ctk.CTkFrame(self.sidebar, height=1, fg_color="gray25").pack(fill="x", padx=15, pady=(10, 14))

        # Nav
        nav_items = [
            ("Dashboard", "dashboard", "◉"),
            ("Agenda", "schedule", "◈"),
            ("Configurações", "settings", "◎"),
        ]
        self._nav_btns: dict = {}
        for label, page_id, icon in nav_items:
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}  {label}",
                command=lambda p=page_id: self.show_page(p),
                fg_color="transparent",
                hover_color=SIDEBAR_HOVER,
                anchor="w",
                height=44,
                font=ctk.CTkFont(size=13),
                corner_radius=8,
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._nav_btns[page_id] = btn

        # OBS status at bottom
        ctk.CTkFrame(self.sidebar, height=1, fg_color="gray25").pack(
            fill="x", padx=15, pady=(10, 5), side="bottom"
        )
        self.obs_status_lbl = ctk.CTkLabel(
            self.sidebar,
            text="● OBS: Desconectado",
            font=ctk.CTkFont(size=11),
            text_color="#ef5350",
        )
        self.obs_status_lbl.pack(padx=15, pady=(0, 14), side="bottom", anchor="w")

        # Content area
        self.content = ctk.CTkFrame(self.root, corner_radius=0, fg_color=("#ececec", "#141414"))
        self.content.pack(side="right", fill="both", expand=True)

        from ui.dashboard import DashboardFrame
        from ui.schedule import ScheduleFrame
        from ui.settings import SettingsFrame

        self._pages = {
            "dashboard": DashboardFrame(self.content, self),
            "schedule": ScheduleFrame(self.content, self),
            "settings": SettingsFrame(self.content, self),
        }
        self.show_page("dashboard")

    def show_page(self, page_id: str):
        for frame in self._pages.values():
            frame.pack_forget()
        self._pages[page_id].pack(fill="both", expand=True)

        for pid, btn in self._nav_btns.items():
            btn.configure(fg_color=SIDEBAR_ACTIVE if pid == page_id else "transparent")

        if hasattr(self._pages[page_id], "refresh"):
            self._pages[page_id].refresh()

    # ------------------------------------------------------------------
    # Service init
    # ------------------------------------------------------------------
    def _init_services(self):
        obs_cfg = self.config.get_obs()
        if obs_cfg.get("host"):
            threading.Thread(target=self._try_connect_obs, daemon=True).start()

        yt_cfg = self.config.get_youtube()
        cred = yt_cfg.get("credentials_file", "")
        if cred:
            self.youtube.set_credentials_file(cred)
            threading.Thread(target=self.youtube.authenticate, daemon=True).start()

        self.reload_schedule()
        self.scheduler.start()

    def _try_connect_obs(self):
        cfg = self.config.get_obs()
        ok = self.obs.connect(cfg["host"], int(cfg.get("port", 4455)), cfg.get("password", ""))
        self.update_obs_status(ok)

    def update_obs_status(self, connected: bool):
        if connected:
            self.obs_status_lbl.configure(text="● OBS: Conectado", text_color="#66bb6a")
        else:
            self.obs_status_lbl.configure(text="● OBS: Desconectado", text_color="#ef5350")

    # ------------------------------------------------------------------
    # Schedule management
    # ------------------------------------------------------------------
    def reload_schedule(self):
        self.scheduler.clear_all()
        for live in self.config.get_schedule():
            if live.get("enabled", True):
                self._register_live(live)

    def _register_live(self, live: dict):
        def on_start():
            self._execute_live_start(live)

        def on_end():
            self._execute_live_end(live)

        self.scheduler.schedule_live(
            live_id=live["id"],
            start_time=live.get("start_time", "00:00"),
            end_time=live.get("end_time", "23:59"),
            start_callback=on_start,
            end_callback=on_end,
            days=live.get("days", "todos"),
        )

    def _execute_live_start(self, live: dict):
        name = live.get("name", live["id"])
        logger.info(f"Starting live: {name}")
        self._log(f"▶ Iniciando: {name}")

        if live.get("scene") and self.obs.connected:
            self.obs.switch_scene(live["scene"])

        if live.get("source_url") and live.get("obs_source") and self.obs.connected:
            self.obs.set_browser_source_url(live["obs_source"], live["source_url"])

        if live.get("broadcast_id") and self.youtube.is_authenticated() and self.obs.connected:
            key = self.youtube.get_broadcast_stream_key(live["broadcast_id"])
            if key:
                self.obs.set_stream_key(key)

        if live.get("auto_stream", True) and self.obs.connected:
            self.obs.start_stream()

        monitor_url = live.get("monitor_url") or live.get("source_url")
        if monitor_url:
            if self.browser._running:
                self.browser.navigate(monitor_url)
            else:
                self.browser.open_monitor(monitor_url)

        self.scheduler.active_live_id = live["id"]
        self._notify_ui_update()

    def _execute_live_end(self, live: dict):
        name = live.get("name", live["id"])
        logger.info(f"Ending live: {name}")
        self._log(f"⏹ Encerrando: {name}")

        if live.get("auto_stream", True) and self.obs.connected:
            self.obs.stop_stream()

        self.scheduler.active_live_id = None
        self._notify_ui_update()

    def _notify_ui_update(self):
        if self.scheduler.on_live_change:
            self.root.after(0, self.scheduler.on_live_change)

    def _log(self, message: str):
        dashboard = self._pages.get("dashboard")
        if dashboard and hasattr(dashboard, "append_log"):
            self.root.after(0, lambda: dashboard.append_log(message))

    # ------------------------------------------------------------------
    # Close
    # ------------------------------------------------------------------
    def _on_close(self):
        self.scheduler.stop()
        self.browser.close()
        self.obs.disconnect()
        self.root.destroy()

    def run(self):
        logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        self.root.mainloop()
