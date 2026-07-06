"""System monitor agent: CPU, RAM, disk, battery, network, and processes."""

from __future__ import annotations

import json

import psutil

from jarvis.agents.base import LLMAgent, Task, TaskResult, TaskStatus, Tool


def system_snapshot() -> dict:
    """Collect a snapshot of current system metrics."""
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    battery = None
    if hasattr(psutil, "sensors_battery"):
        b = psutil.sensors_battery()
        if b:
            battery = {"percent": b.percent, "plugged": b.power_plugged}
    temps: dict[str, float] = {}
    if hasattr(psutil, "sensors_temperatures"):
        for name, entries in (psutil.sensors_temperatures() or {}).items():
            if entries:
                temps[name] = entries[0].current
    net = psutil.net_io_counters()
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "cpu_count": psutil.cpu_count(),
        "ram_percent": vm.percent,
        "ram_used_gb": round(vm.used / 1e9, 2),
        "ram_total_gb": round(vm.total / 1e9, 2),
        "disk_percent": disk.percent,
        "disk_free_gb": round(disk.free / 1e9, 2),
        "battery": battery,
        "temperatures": temps,
        "net_sent_mb": round(net.bytes_sent / 1e6, 1),
        "net_recv_mb": round(net.bytes_recv / 1e6, 1),
    }


def top_processes(limit: int = 10) -> list[dict]:
    """Return the top processes by CPU usage."""
    procs = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            procs.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda p: p.get("cpu_percent") or 0.0, reverse=True)
    return procs[:limit]


class SystemMonitorAgent(LLMAgent):
    name = "system_monitor"
    description = "Reports CPU, GPU, RAM, disk, temperature, battery, network, and processes."
    system_prompt = (
        "You are the System Monitor agent of JARVIS AI. Interpret system "
        "metrics and explain resource usage in plain language."
    )

    def _register_tools(self) -> None:
        self.add_tool(Tool("snapshot", "Get current system metrics.", self.snapshot))
        self.add_tool(Tool("processes", "List top processes.", self.processes))

    async def snapshot(self) -> dict:
        return system_snapshot()

    async def processes(self, limit: int = 10) -> list[dict]:
        return top_processes(limit)

    async def execute(self, task: Task) -> TaskResult:
        snapshot = system_snapshot()
        analysis = await self.think(
            f"{task.goal}\n\nCurrent system metrics:\n{json.dumps(snapshot, indent=2)}"
        )
        return TaskResult(
            task_id=task.id,
            agent=self.name,
            status=TaskStatus.DONE,
            output=analysis,
            data={"snapshot": snapshot},
        )
