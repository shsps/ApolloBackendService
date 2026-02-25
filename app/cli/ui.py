from __future__ import annotations

import os
import getpass


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def prompt(text: str, default: str | None = None) -> str:
    if default is None:
        return input(f"{text}: ").strip()
    s = input(f"{text} [{default}]: ").strip()
    return s if s else default


def prompt_password(text: str = "Password") -> str:
    return getpass.getpass(f"{text}: ")


def pause(msg: str = "Press Enter to continue...") -> None:
    input(msg)


def print_header(title: str) -> None:
    print("=" * 60)
    print(title)
    print("=" * 60)