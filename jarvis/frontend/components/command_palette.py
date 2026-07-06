"""Command palette (Ctrl+K): fuzzy-filterable list of app and plugin commands."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from jarvis.frontend import theme


class CommandPalette(ctk.CTkToplevel):
    """Modal fuzzy command launcher."""

    def __init__(self, parent, commands: dict[str, Callable[[], None]]) -> None:  # noqa: ANN001
        super().__init__(parent)
        self._commands = commands
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=theme.PANEL)
        width, height = 520, 320
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + 100
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text="Type a command...",
            fg_color=theme.GLASS,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS,
            height=40,
            font=(theme.FONT_FAMILY, 14),
        )
        self.entry.pack(fill="x", padx=12, pady=(12, 6))
        self.entry.bind("<KeyRelease>", lambda _e: self._refresh())
        self.entry.bind("<Return>", lambda _e: self._run_first())
        self.entry.bind("<Escape>", lambda _e: self.destroy())

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color=theme.PANEL)
        self.list_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._refresh()
        self.entry.focus_set()
        self.bind("<FocusOut>", lambda _e: self.after(150, self._maybe_close))

    def _maybe_close(self) -> None:
        if self.winfo_exists() and self.focus_get() is None:
            self.destroy()

    def _matches(self) -> list[str]:
        query = self.entry.get().lower().strip()
        names = list(self._commands)
        if not query:
            return names
        return [n for n in names if all(part in n.lower() for part in query.split())]

    def _refresh(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        for name in self._matches()[:20]:
            ctk.CTkButton(
                self.list_frame,
                text=name,
                anchor="w",
                fg_color="transparent",
                hover_color=theme.PANEL_LIGHT,
                text_color=theme.TEXT,
                command=lambda n=name: self._run(n),
            ).pack(fill="x", pady=1)

    def _run_first(self) -> None:
        matches = self._matches()
        if matches:
            self._run(matches[0])

    def _run(self, name: str) -> None:
        callback = self._commands[name]
        self.destroy()
        callback()
