"""JARVIS desktop application (CustomTkinter).

Features: dark glassmorphism theme, sidebar navigation, chat with streaming
responses, animated voice orb, command palette (Ctrl+K), system dashboard,
conversation history, permission prompts, and a floating mini-overlay mode.

The GUI runs the asyncio kernel on a background thread and marshals results
back onto the Tk main loop.
"""

from __future__ import annotations

import asyncio
import threading
import tkinter as tk
from collections.abc import Coroutine
from typing import Any

import customtkinter as ctk

from jarvis.agents.system_monitor import system_snapshot
from jarvis.backend.kernel import Kernel
from jarvis.frontend import theme
from jarvis.frontend.components.command_palette import CommandPalette
from jarvis.frontend.components.voice_orb import VoiceOrb
from jarvis.security.permissions import ActionCategory


class JarvisApp(ctk.CTk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("JARVIS AI")
        self.geometry("1200x760")
        self.minsize(900, 600)
        self.configure(fg_color=theme.BG)

        self.kernel = Kernel()
        self.kernel.permissions.set_approver(self._ask_permission)
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._run_loop, daemon=True, name="kernel-loop").start()
        self._submit(self.kernel.start())

        self._overlay: MiniOverlay | None = None
        self._build_layout()
        self.bind("<Control-k>", lambda _e: self._open_palette())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- async plumbing -----------------------------------------------------------

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _submit(self, coro: Coroutine[Any, Any, Any]) -> None:
        asyncio.run_coroutine_threadsafe(coro, self._loop)

    async def _ask_permission(self, category: ActionCategory, description: str) -> bool:
        result: dict[str, bool] = {}
        event = threading.Event()

        def ask() -> None:
            from tkinter import messagebox

            result["ok"] = messagebox.askyesno(
                "JARVIS - Permission required",
                f"Allow this action?\n\nCategory: {category.value}\n{description}",
            )
            event.set()

        self.after(0, ask)
        await asyncio.get_running_loop().run_in_executor(None, event.wait)
        return result.get("ok", False)

    # -- layout -----------------------------------------------------------------------

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color=theme.PANEL)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text="J A R V I S",
            text_color=theme.ACCENT,
            font=(theme.FONT_FAMILY, 22, "bold"),
        ).pack(pady=(24, 4))
        self.orb = VoiceOrb(sidebar, size=110)
        self.orb.pack(pady=12)

        self._views: dict[str, ctk.CTkFrame] = {}
        for name in ("Chat", "Dashboard", "History", "Agents"):
            ctk.CTkButton(
                sidebar,
                text=name,
                corner_radius=theme.RADIUS,
                fg_color="transparent",
                hover_color=theme.PANEL_LIGHT,
                text_color=theme.TEXT,
                anchor="w",
                command=lambda n=name: self._show_view(n),
            ).pack(fill="x", padx=16, pady=4)

        ctk.CTkButton(
            sidebar,
            text="Mini overlay",
            corner_radius=theme.RADIUS,
            fg_color=theme.ACCENT_DIM,
            hover_color=theme.ACCENT,
            command=self._toggle_overlay,
        ).pack(side="bottom", fill="x", padx=16, pady=16)

        container = ctk.CTkFrame(self, fg_color=theme.BG)
        container.grid(row=0, column=1, sticky="nsew", padx=12, pady=12)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self._views["Chat"] = self._build_chat(container)
        self._views["Dashboard"] = self._build_dashboard(container)
        self._views["History"] = self._build_history(container)
        self._views["Agents"] = self._build_agents(container)
        self._show_view("Chat")

    def _show_view(self, name: str) -> None:
        for view in self._views.values():
            view.grid_forget()
        self._views[name].grid(row=0, column=0, sticky="nsew")
        if name == "Dashboard":
            self._refresh_dashboard()
        if name == "History":
            self._refresh_history()

    # -- chat -----------------------------------------------------------------------------

    def _build_chat(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color=theme.GLASS, corner_radius=theme.RADIUS)
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        self.chat_log = ctk.CTkTextbox(
            frame,
            fg_color=theme.PANEL,
            text_color=theme.TEXT,
            font=(theme.FONT_FAMILY, 14),
            corner_radius=theme.RADIUS,
            wrap="word",
        )
        self.chat_log.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=12, pady=12)
        self.chat_log.configure(state="disabled")

        self.chat_entry = ctk.CTkEntry(
            frame,
            placeholder_text="Ask JARVIS anything...  (Ctrl+K for commands)",
            fg_color=theme.PANEL,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS,
            font=(theme.FONT_FAMILY, 14),
            height=44,
        )
        self.chat_entry.grid(row=1, column=0, sticky="ew", padx=(12, 6), pady=(0, 12))
        self.chat_entry.bind("<Return>", lambda _e: self._send_chat())
        ctk.CTkButton(
            frame,
            text="Send",
            width=90,
            height=44,
            corner_radius=theme.RADIUS,
            fg_color=theme.ACCENT_DIM,
            hover_color=theme.ACCENT,
            command=self._send_chat,
        ).grid(row=1, column=1, padx=(0, 12), pady=(0, 12))
        return frame

    def _append_chat(self, text: str) -> None:
        self.chat_log.configure(state="normal")
        self.chat_log.insert("end", text)
        self.chat_log.see("end")
        self.chat_log.configure(state="disabled")

    def _send_chat(self) -> None:
        prompt = self.chat_entry.get().strip()
        if not prompt:
            return
        self.chat_entry.delete(0, "end")
        self._append_chat(f"\nYou: {prompt}\n\nJARVIS: ")
        self.orb.set_active(True)
        self._submit(self._stream_reply(prompt))

    async def _stream_reply(self, prompt: str) -> None:
        try:
            async for token in self.kernel.chat_stream(prompt):
                self.after(0, self._append_chat, token)
        except Exception as exc:
            self.after(0, self._append_chat, f"[error] {exc}")
        finally:
            self.after(0, self._append_chat, "\n")
            self.after(0, self.orb.set_active, False)

    # -- dashboard ---------------------------------------------------------------------------

    def _build_dashboard(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color=theme.GLASS, corner_radius=theme.RADIUS)
        self.dash_label = ctk.CTkLabel(
            frame,
            text="",
            justify="left",
            text_color=theme.TEXT,
            font=("Consolas", 14),
            anchor="nw",
        )
        self.dash_label.pack(fill="both", expand=True, padx=20, pady=20)
        return frame

    def _refresh_dashboard(self) -> None:
        try:
            snap = system_snapshot()
            lines = [f"{key:>16}: {value}" for key, value in snap.items()]
            self.dash_label.configure(text="\n".join(lines))
        except Exception as exc:
            self.dash_label.configure(text=f"Error: {exc}")
        if self._views.get("Dashboard") and self._views["Dashboard"].winfo_ismapped():
            self.after(2000, self._refresh_dashboard)

    # -- history -----------------------------------------------------------------------------

    def _build_history(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color=theme.GLASS, corner_radius=theme.RADIUS)
        self.history_box = ctk.CTkTextbox(
            frame,
            fg_color=theme.PANEL,
            text_color=theme.TEXT_DIM,
            font=(theme.FONT_FAMILY, 13),
            corner_radius=theme.RADIUS,
            wrap="word",
        )
        self.history_box.pack(fill="both", expand=True, padx=12, pady=12)
        return frame

    def _refresh_history(self) -> None:
        self.history_box.delete("1.0", "end")
        for conv in self.kernel.memory.conversations():
            self.history_box.insert(
                "end", f"[{conv['created_at'][:19]}] {conv['title'] or conv['id'][:8]}\n"
            )

    # -- agents ------------------------------------------------------------------------------

    def _build_agents(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color=theme.GLASS, corner_radius=theme.RADIUS)
        box = ctk.CTkTextbox(
            frame,
            fg_color=theme.PANEL,
            text_color=theme.TEXT,
            font=(theme.FONT_FAMILY, 13),
            corner_radius=theme.RADIUS,
            wrap="word",
        )
        box.pack(fill="both", expand=True, padx=12, pady=12)
        for name, desc in sorted(self.kernel.agents.describe().items()):
            box.insert("end", f"• {name}: {desc}\n\n")
        box.configure(state="disabled")
        return frame

    # -- command palette / overlay ------------------------------------------------------------

    def _open_palette(self) -> None:
        commands = {
            "chat: focus input": lambda: self.chat_entry.focus_set(),
            "view: dashboard": lambda: self._show_view("Dashboard"),
            "view: chat": lambda: self._show_view("Chat"),
            "view: history": lambda: self._show_view("History"),
            "view: agents": lambda: self._show_view("Agents"),
            "overlay: toggle": self._toggle_overlay,
        }
        for name, desc in self.kernel.plugins.commands().items():
            commands[f"plugin: {name} — {desc}"] = lambda: None
        CommandPalette(self, commands)

    def _toggle_overlay(self) -> None:
        if self._overlay is not None and self._overlay.winfo_exists():
            self._overlay.destroy()
            self._overlay = None
            self.deiconify()
        else:
            self._overlay = MiniOverlay(self)
            self.withdraw()

    def _on_close(self) -> None:
        self._submit(self.kernel.stop())
        self.after(300, self.destroy)


class MiniOverlay(ctk.CTkToplevel):
    """Floating always-on-top assistant bar."""

    def __init__(self, app: JarvisApp) -> None:
        super().__init__(app)
        self.app = app
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.geometry("420x64+40+40")
        self.configure(fg_color=theme.PANEL)

        self.orb = VoiceOrb(self, size=44)
        self.orb.pack(side="left", padx=10, pady=10)
        self.entry = ctk.CTkEntry(
            self,
            placeholder_text="Ask JARVIS...",
            fg_color=theme.GLASS,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS,
            width=280,
        )
        self.entry.pack(side="left", fill="x", expand=True, padx=6, pady=12)
        self.entry.bind("<Return>", self._on_submit)
        ctk.CTkButton(
            self,
            text="✕",
            width=28,
            fg_color="transparent",
            hover_color=theme.PANEL_LIGHT,
            command=app._toggle_overlay,
        ).pack(side="right", padx=6)
        self._drag_origin = (0, 0)
        self.bind("<Button-1>", self._start_drag)
        self.bind("<B1-Motion>", self._drag)

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_origin = (event.x, event.y)

    def _drag(self, event: tk.Event) -> None:
        x = self.winfo_x() + event.x - self._drag_origin[0]
        y = self.winfo_y() + event.y - self._drag_origin[1]
        self.geometry(f"+{x}+{y}")

    def _on_submit(self, _event: tk.Event) -> None:
        prompt = self.entry.get().strip()
        if prompt:
            self.entry.delete(0, "end")
            self.app._append_chat(f"\nYou: {prompt}\n\nJARVIS: ")
            self.app._submit(self.app._stream_reply(prompt))


def run() -> None:
    """Launch the JARVIS desktop app."""
    app = JarvisApp()
    app.mainloop()
