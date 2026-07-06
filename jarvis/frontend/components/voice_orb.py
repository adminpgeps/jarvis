"""Animated voice orb: pulses while JARVIS is listening or speaking."""

from __future__ import annotations

import math
import tkinter as tk

from jarvis.frontend import theme


class VoiceOrb(tk.Canvas):
    """A glowing, softly pulsing orb rendered on a Tk canvas."""

    def __init__(self, parent, size: int = 100) -> None:  # noqa: ANN001
        super().__init__(parent, width=size, height=size, bg=theme.PANEL, highlightthickness=0)
        self._size = size
        self._phase = 0.0
        self._active = False
        self._animate()

    def set_active(self, active: bool) -> None:
        self._active = active

    def _animate(self) -> None:
        self.delete("all")
        center = self._size / 2
        speed = 0.25 if self._active else 0.06
        self._phase += speed
        pulse = (math.sin(self._phase) + 1) / 2  # 0..1
        base = self._size * (0.28 + 0.08 * pulse)
        rings = 4
        for i in range(rings, 0, -1):
            radius = base + i * self._size * 0.055
            intensity = max(0, 90 - i * 18 + int(40 * pulse))
            color = f"#{0:02x}{intensity + 80:02x}{intensity + 110:02x}"
            self.create_oval(
                center - radius,
                center - radius,
                center + radius,
                center + radius,
                outline=color,
                width=2,
            )
        self.create_oval(
            center - base,
            center - base,
            center + base,
            center + base,
            fill=theme.ACCENT if self._active else theme.ACCENT_DIM,
            outline="",
        )
        self.after(50, self._animate)
