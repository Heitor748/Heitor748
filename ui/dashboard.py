import threading
import time
from datetime import datetime

import customtkinter as ctk


class DashboardFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.app = app
        self._ticker_running = True
        self._build_ui()
        self.app.scheduler.on_live_change = self.refresh
        threading.Thread(target=self._ticker, daemon=True).start()

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------
    def _build_ui(self):
        # Header row
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=25, pady=(22, 8))
        ctk.CTkLabel(hdr, text="Dashboard", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        self._clock_lbl = ctk.CTkLabel(hdr, text="", font=ctk.CTkFont(size=13), text_color="gray50")
        self._clock_lbl.pack(side="right")

        # Status cards
        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.pack(fill="x", padx=25, pady=(0, 14))
        cards.columnconfigure((0, 1, 2), weight=1, uniform="card")

        self._card_live = self._make_status_card(cards, "🔴  Ao Vivo Agora", "—", "#b71c1c", 0)
        self._card_next = self._make_status_card(cards, "⏭  Próxima Live", "—", "#0d47a1", 1)
        self._card_countdown = self._make_status_card(cards, "⏱  Início Em", "—", "#1b5e20", 2)

        # Quick controls
        ctrl = ctk.CTkFrame(self, corner_radius=12)
        ctrl.pack(fill="x", padx=25, pady=(0, 14))

        ctk.CTkLabel(ctrl, text="Controles Rápidos", font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=18, pady=(14, 10)
        )

        btn_row = ctk.CTkFrame(ctrl, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=(0, 14))

        ctk.CTkButton(
            btn_row, text="▶  Iniciar Stream", width=155, height=36,
            fg_color="#2e7d32", hover_color="#1b5e20",
            command=self._start_stream,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text="⏹  Parar Stream", width=155, height=36,
            fg_color="#c62828", hover_color="#7f0000",
            command=self._stop_stream,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text="🔗  Reconectar OBS", width=165, height=36,
            fg_color="#1565c0", hover_color="#0d47a1",
            command=self._reconnect_obs,
        ).pack(side="left")

        self._stream_status_lbl = ctk.CTkLabel(
            btn_row, text="", font=ctk.CTkFont(size=12), text_color="gray"
        )
        self._stream_status_lbl.pack(side="left", padx=14)

        # Activity log
        log_frame = ctk.CTkFrame(self, corner_radius=12)
        log_frame.pack(fill="both", expand=True, padx=25, pady=(0, 22))

        ctk.CTkLabel(
            log_frame, text="Log de Atividades", font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", padx=18, pady=(14, 6))

        self._log_box = ctk.CTkTextbox(
            log_frame, state="disabled", font=ctk.CTkFont(size=12, family="Consolas"), wrap="word"
        )
        self._log_box.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        self.append_log("LivePilot iniciado com sucesso.")

    def _make_status_card(self, parent, title: str, value: str, border_color: str, col: int):
        card = ctk.CTkFrame(parent, corner_radius=12, border_width=1, border_color=border_color)
        card.grid(row=0, column=col, padx=(0 if col == 0 else 8, 0), pady=4, sticky="nsew")
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12), text_color="gray50").pack(
            anchor="w", padx=16, pady=(14, 3)
        )
        val_lbl = ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=16, weight="bold"))
        val_lbl.pack(anchor="w", padx=16, pady=(0, 14))
        card._val_lbl = val_lbl
        return card

    # ------------------------------------------------------------------
    # Log
    # ------------------------------------------------------------------
    def append_log(self, message: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self._log_box.configure(state="normal")
        self._log_box.insert("end", f"[{ts}]  {message}\n")
        self._log_box.see("end")
        self._log_box.configure(state="disabled")

    # ------------------------------------------------------------------
    # Refresh
    # ------------------------------------------------------------------
    def refresh(self):
        schedule = self.app.config.get_schedule()
        current = self.app.scheduler.get_current_live(schedule)
        nxt = self.app.scheduler.get_next_live(schedule)

        self._card_live._val_lbl.configure(text=current["name"] if current else "—")
        self._card_next._val_lbl.configure(text=nxt["name"] if nxt else "—")

        secs = self.app.scheduler.seconds_until_next(schedule)
        if secs is not None:
            h, rem = divmod(secs, 3600)
            m = rem // 60
            self._card_countdown._val_lbl.configure(text=f"{h:02d}h {m:02d}m")
        else:
            self._card_countdown._val_lbl.configure(text="—")

        # Stream status
        if self.app.obs.connected:
            status = self.app.obs.get_stream_status()
            if status.get("active"):
                tc = status.get("timecode", "00:00:00")
                self._stream_status_lbl.configure(
                    text=f"● Ao vivo  {tc}", text_color="#66bb6a"
                )
            else:
                self._stream_status_lbl.configure(text="● Offline", text_color="gray50")
        else:
            self._stream_status_lbl.configure(text="OBS desconectado", text_color="#ef5350")

    # ------------------------------------------------------------------
    # Ticker (updates clock + cards every 10 s)
    # ------------------------------------------------------------------
    def _ticker(self):
        while self._ticker_running:
            try:
                self._clock_lbl.configure(text=datetime.now().strftime("%d/%m/%Y  %H:%M:%S"))
                self.refresh()
            except Exception:
                pass
            time.sleep(10)

    # ------------------------------------------------------------------
    # Button handlers
    # ------------------------------------------------------------------
    def _start_stream(self):
        if self.app.obs.connected:
            self.app.obs.start_stream()
            self.append_log("Stream iniciado manualmente.")
        else:
            self.append_log("OBS não conectado — verifique Configurações.")

    def _stop_stream(self):
        if self.app.obs.connected:
            self.app.obs.stop_stream()
            self.append_log("Stream parado manualmente.")
        else:
            self.append_log("OBS não conectado — verifique Configurações.")

    def _reconnect_obs(self):
        self.append_log("Reconectando ao OBS...")

        def do_connect():
            cfg = self.app.config.get_obs()
            ok = self.app.obs.connect(cfg["host"], int(cfg.get("port", 4455)), cfg.get("password", ""))
            self.app.update_obs_status(ok)
            msg = "OBS conectado!" if ok else "Falha ao conectar ao OBS."
            self.after(0, lambda: self.append_log(msg))

        threading.Thread(target=do_connect, daemon=True).start()
