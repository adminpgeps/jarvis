"""JARVIS AI entry point.

- ``jarvis``            launch the desktop GUI
- ``jarvis --cli``      interactive terminal chat
- ``jarvis --goal ...`` run one multi-agent goal and exit
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from jarvis.backend.kernel import Kernel
from jarvis.security.permissions import ActionCategory


async def _cli_approver(category: ActionCategory, description: str) -> bool:
    answer = await asyncio.to_thread(
        input, f"\n[permission] {category.value}: {description}\nAllow? [y/N] "
    )
    return answer.strip().lower() in ("y", "yes")


async def _run_cli() -> None:
    kernel = Kernel()
    kernel.permissions.set_approver(_cli_approver)
    await kernel.start()
    print("JARVIS ready. Type 'exit' to quit, '!goal <text>' for multi-agent mode.")
    try:
        while True:
            prompt = await asyncio.to_thread(input, "\nyou> ")
            if prompt.strip().lower() in ("exit", "quit"):
                break
            if prompt.startswith("!goal "):
                result = await kernel.run_goal(prompt[len("!goal ") :])
                print(f"\njarvis> {result.output or result.error}")
                continue
            print("\njarvis> ", end="", flush=True)
            async for token in kernel.chat_stream(prompt):
                print(token, end="", flush=True)
            print()
    finally:
        await kernel.stop()


async def _run_goal(goal: str) -> None:
    kernel = Kernel()
    kernel.permissions.set_approver(_cli_approver)
    await kernel.start()
    try:
        result = await kernel.run_goal(goal)
        print(result.output or result.error)
    finally:
        await kernel.stop()


def main() -> None:
    parser = argparse.ArgumentParser(prog="jarvis", description="JARVIS AI assistant")
    parser.add_argument("--cli", action="store_true", help="run in terminal chat mode")
    parser.add_argument("--goal", type=str, help="run one multi-agent goal and exit")
    args = parser.parse_args()

    if args.goal:
        asyncio.run(_run_goal(args.goal))
    elif args.cli:
        asyncio.run(_run_cli())
    else:
        try:
            from jarvis.frontend.app import run
        except ImportError:
            print("GUI dependencies missing. Install with: pip install jarvis-ai[gui]")
            print("Falling back to CLI mode.")
            asyncio.run(_run_cli())
            return
        run()


if __name__ == "__main__":
    sys.exit(main())
