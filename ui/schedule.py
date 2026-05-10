import uuid
from typing import Callable, Optional

import customtkinter as ctk

DAYS_MAP = {
    "todos": "Todos os dias",
    "seg": "Segunda-feira",
    "ter": "Terça-feira",
    "qua": "Quarta-feira",
    "qui": "Quinta-feira",
    "sex": "Sexta-feira",
    "sab": "Sábado",
    "dom": "Domingo",
}
DAYS_REVERSE = {v: k for k, v in DAYS_MAP.items()}


class ScheduleFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.app = app
        self._build_ui()

    def _build_ui(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=25, pady=(22, 10))

        ctk.CTkLabel(hdr, text="Agenda de Lives", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")

        ctk.CTkButton(
            hdr, text="+ Nova Live", width=130, height=34,
            command=self._open_add,
        ).pack(side="right")

        self._list_frame = ctk.CTkScrollableFrame(self, label_text="")
        self._list_frame.pack(fill="both", expand=True, padx=25, pady=(0, 22))

        self._render_list()

    def _render_list(self):
        for w in self._list_frame.winfo_children():
            w.destroy()

        schedule = self.app.config.get_schedule()
        if not schedule:
            ctk.CTkLabel(
                self._list_frame,
                text="Nenhuma live agendada ainda.\nClique em '+ Nova Live' para começar.",
                text_color="gray50",
                font=ctk.CTkFont(size=13),
                justify="center",
            ).pack(pady=40)
            return

        for live in schedule:
            self._render_card(live)

    def _render_card(self, live: dict):
        enabled = live.get("enabled", True)
        border = "#4fc3f7" if enabled else "gray30"

        card = ctk.CTkFrame(self._list_frame, corner_radius=12, border_width=1, border_color=border)
        card.pack(fill="x", padx=4, pady=7)

        # Top row — name + time
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(14, 4))

        dot = "🟢" if enabled else "⚫"
        ctk.CTkLabel(
            top, text=f"{dot}  {live.get('name', 'Sem nome')}",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            top,
            text=f"🕐  {live.get('start_time', '--:--')}  →  {live.get('end_time', '--:--')}",
            font=ctk.CTkFont(size=13),
            text_color="gray50",
        ).pack(side="right")

        # Mid row — scene + days
        mid = ctk.CTkFrame(card, fg_color="transparent")
        mid.pack(fill="x", padx=16, pady=(0, 4))

        scene = live.get("scene") or "—"
        ctk.CTkLabel(mid, text=f"Cena OBS:  {scene}", font=ctk.CTkFont(size=12), text_color="gray50").pack(side="left")

        day_label = DAYS_MAP.get(live.get("days", "todos"), "Todos os dias")
        ctk.CTkLabel(mid, text=f"📅  {day_label}", font=ctk.CTkFont(size=12), text_color="gray50").pack(
            side="left", padx=22
        )

        # Source URL
        url = live.get("source_url", "")
        if url:
            short = url[:70] + "…" if len(url) > 70 else url
            ctk.CTkLabel(
                card, text=f"🔗  {short}", font=ctk.CTkFont(size=11), text_color="#4fc3f7"
            ).pack(anchor="w", padx=16, pady=(0, 4))

        # Action buttons
        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(fill="x", padx=16, pady=(4, 14))

        ctk.CTkButton(
            actions, text="Editar", width=82, height=28,
            fg_color="transparent", border_width=1,
            command=lambda l=live: self._open_edit(l),
        ).pack(side="left", padx=(0, 8))

        toggle_txt = "Desativar" if enabled else "Ativar"
        ctk.CTkButton(
            actions, text=toggle_txt, width=90, height=28,
            fg_color="transparent", border_width=1,
            command=lambda lid=live["id"]: self._toggle(lid),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions, text="Excluir", width=82, height=28,
            fg_color="transparent", border_width=1,
            border_color="#c62828", text_color="#ef5350", hover_color="#7f0000",
            command=lambda lid=live["id"]: self._delete(lid),
        ).pack(side="left")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _toggle(self, live_id: str):
        self.app.config.toggle_live(live_id)
        self.app.reload_schedule()
        self._render_list()

    def _delete(self, live_id: str):
        self.app.config.delete_live(live_id)
        self.app.scheduler.remove_live(live_id)
        self._render_list()

    def _open_add(self):
        LiveEditDialog(self, self.app, live=None, on_save=self._on_save_new)

    def _open_edit(self, live: dict):
        LiveEditDialog(self, self.app, live=live, on_save=self._on_save_edit)

    def _on_save_new(self, data: dict):
        self.app.config.add_live(data)
        self.app.reload_schedule()
        self._render_list()

    def _on_save_edit(self, data: dict):
        self.app.config.update_live(data["id"], data)
        self.app.reload_schedule()
        self._render_list()

    def refresh(self):
        self._render_list()


# ----------------------------------------------------------------------
# Edit dialog
# ----------------------------------------------------------------------
class LiveEditDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, live: Optional[dict], on_save: Callable):
        super().__init__(parent)
        self.app = app
        self.live = live or {}
        self.on_save = on_save

        title = "Editar Live" if live else "Nova Live"
        self.title(title)
        self.geometry("580x640")
        self.resizable(False, False)
        self.grab_set()
        self.focus_force()

        self._build()

    def _build(self):
        ctk.CTkLabel(
            self, text=self.title(), font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(20, 12))

        form = ctk.CTkScrollableFrame(self)
        form.pack(fill="both", expand=True, padx=20)

        def lbl(text):
            ctk.CTkLabel(form, text=text, anchor="w", font=ctk.CTkFont(size=12)).pack(
                fill="x", pady=(10, 2)
            )

        def entry(placeholder, key):
            e = ctk.CTkEntry(form, placeholder_text=placeholder)
            e.pack(fill="x")
            val = self.live.get(key, "")
            if val:
                e.insert(0, str(val))
            return e

        lbl("Nome da Live  *")
        self._name = entry("Ex: Oração da Manhã", "name")

        lbl("Cena no OBS  *")
        self._scene = entry("Ex: Cena Oração Manhã", "scene")

        lbl("URL da Fonte (Browser Source no OBS)")
        self._source_url = entry("https://youtube.com/live/...", "source_url")

        lbl("Nome da Fonte Browser no OBS")
        self._obs_source = entry("Ex: Fonte - Sede SP", "obs_source")

        lbl("ID da Transmissão no YouTube")
        self._broadcast_id = entry("ID da live programada no YT Studio", "broadcast_id")

        lbl("URL de Monitoramento (Chrome)")
        self._monitor_url = entry("https://studio.youtube.com/...", "monitor_url")

        # Time row
        time_row = ctk.CTkFrame(form, fg_color="transparent")
        time_row.pack(fill="x", pady=(10, 0))
        time_row.columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(time_row, text="Início  *", anchor="w").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(time_row, text="Fim  *", anchor="w").grid(row=0, column=1, sticky="w", padx=(10, 0))

        self._start = ctk.CTkEntry(time_row, placeholder_text="06:00")
        self._start.grid(row=1, column=0, sticky="ew")
        if self.live.get("start_time"):
            self._start.insert(0, self.live["start_time"])

        self._end = ctk.CTkEntry(time_row, placeholder_text="07:00")
        self._end.grid(row=1, column=1, sticky="ew", padx=(10, 0))
        if self.live.get("end_time"):
            self._end.insert(0, self.live["end_time"])

        # Days
        lbl("Dias da Semana")
        self._days_var = ctk.StringVar(value=DAYS_MAP.get(self.live.get("days", "todos"), "Todos os dias"))
        ctk.CTkOptionMenu(form, variable=self._days_var, values=list(DAYS_MAP.values())).pack(fill="x")

        # Auto stream
        self._auto_stream = ctk.BooleanVar(value=self.live.get("auto_stream", True))
        ctk.CTkSwitch(
            form, text="Iniciar/Parar stream automaticamente", variable=self._auto_stream
        ).pack(anchor="w", pady=(14, 4))

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=16)

        ctk.CTkButton(
            btn_frame, text="Cancelar", fg_color="gray30", hover_color="gray20",
            command=self.destroy,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(btn_frame, text="Salvar", command=self._save).pack(side="left")

        self._err_lbl = ctk.CTkLabel(btn_frame, text="", text_color="#ef5350", font=ctk.CTkFont(size=12))
        self._err_lbl.pack(side="left", padx=12)

    def _save(self):
        name = self._name.get().strip()
        scene = self._scene.get().strip()
        if not name or not scene:
            self._err_lbl.configure(text="Nome e Cena OBS são obrigatórios.")
            return

        data = {
            "id": self.live.get("id") or str(uuid.uuid4())[:8],
            "name": name,
            "scene": scene,
            "source_url": self._source_url.get().strip(),
            "obs_source": self._obs_source.get().strip(),
            "broadcast_id": self._broadcast_id.get().strip(),
            "monitor_url": self._monitor_url.get().strip(),
            "start_time": self._start.get().strip() or "00:00",
            "end_time": self._end.get().strip() or "23:59",
            "days": DAYS_REVERSE.get(self._days_var.get(), "todos"),
            "auto_stream": self._auto_stream.get(),
            "enabled": self.live.get("enabled", True),
        }
        self.on_save(data)
        self.destroy()
