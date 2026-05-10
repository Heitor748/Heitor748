import threading

import customtkinter as ctk


class SettingsFrame(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.app = app
        self._build_ui()

    def _build_ui(self):
        ctk.CTkLabel(
            self, text="Configurações", font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w", padx=25, pady=(22, 10))

        scroll = ctk.CTkScrollableFrame(self, label_text="")
        scroll.pack(fill="both", expand=True, padx=25, pady=(0, 22))

        self._build_obs_section(scroll)
        self._build_youtube_section(scroll)
        self._build_general_section(scroll)

    # ------------------------------------------------------------------
    # OBS
    # ------------------------------------------------------------------
    def _build_obs_section(self, parent):
        self._section_header(parent, "🎬  Conexão OBS WebSocket")

        obs_cfg = self.app.config.get_obs()

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(6, 0))
        row.columnconfigure((0, 1, 2), weight=1, uniform="obs")

        ctk.CTkLabel(row, text="Host", anchor="w").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(row, text="Porta", anchor="w").grid(row=0, column=1, sticky="w", padx=(10, 0))
        ctk.CTkLabel(row, text="Senha", anchor="w").grid(row=0, column=2, sticky="w", padx=(10, 0))

        self._obs_host = ctk.CTkEntry(row, placeholder_text="localhost")
        self._obs_host.grid(row=1, column=0, sticky="ew")
        self._obs_host.insert(0, obs_cfg.get("host", "localhost"))

        self._obs_port = ctk.CTkEntry(row, placeholder_text="4455")
        self._obs_port.grid(row=1, column=1, sticky="ew", padx=(10, 0))
        self._obs_port.insert(0, str(obs_cfg.get("port", 4455)))

        self._obs_password = ctk.CTkEntry(row, placeholder_text="(opcional)", show="*")
        self._obs_password.grid(row=1, column=2, sticky="ew", padx=(10, 0))
        self._obs_password.insert(0, obs_cfg.get("password", ""))

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(fill="x", pady=(10, 0))

        ctk.CTkButton(btn_row, text="Salvar", width=110, command=self._save_obs).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            btn_row, text="Testar Conexão", width=140, fg_color="gray30", hover_color="gray20",
            command=self._test_obs,
        ).pack(side="left")

        self._obs_feedback = ctk.CTkLabel(btn_row, text="", font=ctk.CTkFont(size=12))
        self._obs_feedback.pack(side="left", padx=12)

    def _save_obs(self):
        try:
            port = int(self._obs_port.get())
        except ValueError:
            port = 4455
        self.app.config.set_obs(
            host=self._obs_host.get().strip() or "localhost",
            port=port,
            password=self._obs_password.get(),
        )
        self._feedback(self._obs_feedback, "✓ Salvo!", "#66bb6a")

    def _test_obs(self):
        self._obs_feedback.configure(text="Testando…", text_color="gray50")

        def run():
            try:
                port = int(self._obs_port.get())
            except ValueError:
                port = 4455
            ok = self.app.obs.connect(
                self._obs_host.get().strip() or "localhost",
                port,
                self._obs_password.get(),
            )
            self.app.update_obs_status(ok)
            msg, color = ("✓ Conectado!", "#66bb6a") if ok else ("✗ Falhou", "#ef5350")
            self.after(0, lambda: self._feedback(self._obs_feedback, msg, color))

        threading.Thread(target=run, daemon=True).start()

    # ------------------------------------------------------------------
    # YouTube
    # ------------------------------------------------------------------
    def _build_youtube_section(self, parent):
        self._section_header(parent, "📺  YouTube API")

        yt_cfg = self.app.config.get_youtube()

        ctk.CTkLabel(parent, text="Arquivo de Credenciais (client_secrets.json)", anchor="w").pack(
            fill="x", pady=(6, 2)
        )

        cred_row = ctk.CTkFrame(parent, fg_color="transparent")
        cred_row.pack(fill="x")
        cred_row.columnconfigure(0, weight=1)

        self._yt_cred = ctk.CTkEntry(cred_row, placeholder_text="Caminho para client_secrets.json…")
        self._yt_cred.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        if yt_cfg.get("credentials_file"):
            self._yt_cred.insert(0, yt_cfg["credentials_file"])

        ctk.CTkButton(cred_row, text="Procurar", width=90, command=self._browse_credentials).grid(
            row=0, column=1
        )

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(fill="x", pady=(10, 0))

        ctk.CTkButton(btn_row, text="Salvar", width=100, command=self._save_youtube).pack(
            side="left", padx=(0, 10)
        )
        ctk.CTkButton(
            btn_row, text="Autenticar Google", width=150, fg_color="gray30", hover_color="gray20",
            command=self._authenticate_youtube,
        ).pack(side="left")

        self._yt_feedback = ctk.CTkLabel(btn_row, text="", font=ctk.CTkFont(size=12))
        self._yt_feedback.pack(side="left", padx=12)

    def _browse_credentials(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title="Selecionar client_secrets.json",
            filetypes=[("JSON", "*.json"), ("Todos", "*.*")],
        )
        if path:
            self._yt_cred.delete(0, "end")
            self._yt_cred.insert(0, path)

    def _save_youtube(self):
        path = self._yt_cred.get().strip()
        if path:
            self.app.config.set_youtube_credentials(path)
            self.app.youtube.set_credentials_file(path)
            self._feedback(self._yt_feedback, "✓ Salvo!", "#66bb6a")

    def _authenticate_youtube(self):
        self._yt_feedback.configure(text="Abrindo navegador…", text_color="gray50")

        def run():
            ok = self.app.youtube.authenticate()
            msg, color = ("✓ Autenticado!", "#66bb6a") if ok else ("✗ Falhou — verifique o arquivo", "#ef5350")
            self.after(0, lambda: self._feedback(self._yt_feedback, msg, color))

        threading.Thread(target=run, daemon=True).start()

    # ------------------------------------------------------------------
    # General
    # ------------------------------------------------------------------
    def _build_general_section(self, parent):
        self._section_header(parent, "⚙️  Geral")

        from utils.startup import is_startup_enabled

        self._startup_var = ctk.BooleanVar(value=is_startup_enabled())
        ctk.CTkSwitch(
            parent, text="Iniciar automaticamente com o Windows",
            variable=self._startup_var, command=self._toggle_startup,
        ).pack(anchor="w", pady=6)

        general = self.app.config.get_general()
        self._auto_sched_var = ctk.BooleanVar(value=general.get("auto_start_scheduler", True))
        ctk.CTkSwitch(
            parent, text="Carregar agenda ao iniciar o aplicativo",
            variable=self._auto_sched_var,
            command=lambda: self.app.config.set_general("auto_start_scheduler", self._auto_sched_var.get()),
        ).pack(anchor="w", pady=6)

    def _toggle_startup(self):
        from utils.startup import enable_startup, disable_startup
        if self._startup_var.get():
            enable_startup()
        else:
            disable_startup()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _section_header(self, parent, title: str):
        ctk.CTkLabel(parent, text=title, font=ctk.CTkFont(size=14, weight="bold")).pack(
            anchor="w", pady=(20, 5)
        )
        ctk.CTkFrame(parent, height=1, fg_color="gray25").pack(fill="x", pady=(0, 6))

    def _feedback(self, label: ctk.CTkLabel, text: str, color: str):
        label.configure(text=text, text_color=color)
        self.after(3000, lambda: label.configure(text=""))
