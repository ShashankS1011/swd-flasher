#!/usr/bin/env python3
"""Safe, standalone setup and identification checks for an SWD workstation."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def command_output(command: list[str], timeout: float = 15.0) -> tuple[int, str]:
    try:
        result = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError:
        return 127, "not installed"
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    except OSError as exc:
        return 126, str(exc)
    return result.returncode, result.stdout.strip()


def print_check(label: str, value: str, ok: bool | None = None) -> None:
    marker = "OK" if ok is True else "WARN" if ok is False else "INFO"
    print(f"[{marker}] {label}: {value}")


def usb_summary() -> None:
    lsusb = shutil.which("lsusb")
    if not lsusb:
        print_check("USB probe visibility", "lsusb is not installed", False)
        return
    code, output = command_output([lsusb])
    print_check("USB probe visibility", output or f"lsusb exited with {code}", code == 0)


def gpio_summary() -> None:
    gpio = Path("/dev/gpiochip0")
    print_check("GPIO character device", str(gpio) if gpio.exists() else "not present", gpio.exists())
    if gpio.exists():
        print_check("GPIO access", "readable" if os.access(gpio, os.R_OK | os.W_OK) else "permission denied", os.access(gpio, os.R_OK | os.W_OK))


def check() -> int:
    print_check("Operating system", f"{platform.system()} {platform.release()}", platform.system() == "Linux")
    print_check("Architecture", platform.machine())
    print_check("Python", platform.python_version())

    found = False
    for name in ("openocd", "pyocd", "JLinkExe", "st-info", "st-util"):
        path = shutil.which(name)
        print_check(name, path or "not installed", bool(path))
        found = found or bool(path)

    usb_summary()
    gpio_summary()
    print("\nNo target is probed by 'check'. Use 'probe' only after selecting the correct MCU configuration.")
    return 0 if found else 1


def probe(args: argparse.Namespace) -> int:
    if args.tool == "openocd":
        if not args.interface or not args.target:
            print("openocd probe requires --interface and --target", file=sys.stderr)
            return 2
        command = ["openocd", "-f", args.interface, "-f", args.target, "-c", "init", "-c", "reset halt", "-c", "shutdown"]
    elif args.tool == "pyocd":
        if not args.target:
            print("pyocd probe requires --target", file=sys.stderr)
            return 2
        command = ["pyocd", "list", "--target", args.target]
    else:
        print(f"Unsupported tool: {args.tool}", file=sys.stderr)
        return 2

    print("Running non-destructive target identification:")
    print("  " + " ".join(command))
    code, output = command_output(command, timeout=args.timeout)
    if output:
        print(output)
    return code


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare and safely probe an SWD workstation")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("check", help="Check Linux, tools, USB, and GPIO access")
    probe_parser = subparsers.add_parser("probe", help="Identify a target without flashing")
    probe_parser.add_argument("--tool", choices=("openocd", "pyocd"), required=True)
    probe_parser.add_argument("--interface", help="OpenOCD interface configuration file")
    probe_parser.add_argument("--target", help="OpenOCD target config or pyOCD target name")
    probe_parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()
    return check() if args.command == "check" else probe(args)


if __name__ == "__main__":
    raise SystemExit(main())
