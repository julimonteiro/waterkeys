"""waterkeys -- Hydration keystroke reminder.

A full-screen TUI that periodically intercepts your keystrokes
and replaces them with "drink water" as a hydration reminder.

Controls (while the app is running):
    p + Enter   Pause the countdown timer
    c + Enter   Continue (resume) the countdown timer
    s + Enter   Stop the session and exit
    Ctrl+C      Stop the session and exit
"""

import argparse
import enum
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime

from pynput.keyboard import Listener

from rich.align import Align
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.progress_bar import ProgressBar
from rich.text import Text

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PHRASE = " drink water "

# ---------------------------------------------------------------------------
# Threading events
# ---------------------------------------------------------------------------

_stop_event = threading.Event()
_pause_event = threading.Event()
_resume_event = threading.Event()
_resume_event.set()  # initially unblocked

# ---------------------------------------------------------------------------
# Rich console
# ---------------------------------------------------------------------------

console = Console()

# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------


class State(enum.Enum):
    WAITING = "waiting"
    PAUSED = "paused"
    REMINDER = "reminder"
    STOPPED = "stopped"


# ---------------------------------------------------------------------------
# ASCII art (plain strings -- coloured when rendered)
# ---------------------------------------------------------------------------

GLASS_ART = [
    "         .   .   .   .",
    "          .   .   .",
    "        +───────────+",
    "        | ≋≋≋≋≋≋≋≋≋ |",
    "        | ≋≋≋≋≋≋≋≋≋ |",
    "        | ≋≋≋≋≋≋≋≋≋ |",
    "        +─────┬─────+",
    "            ━━┻━━",
]

# ---------------------------------------------------------------------------
# Wave animation
# ---------------------------------------------------------------------------

_WAVE_UNIT = ". ~ . ~ "
_WAVE_LEN = 32


def _wave_frame(tick: int) -> Text:
    """Return one animated wave frame as a rich Text object."""
    source = _WAVE_UNIT * ((_WAVE_LEN // len(_WAVE_UNIT)) + 3)
    offset = tick % len(_WAVE_UNIT)
    raw = source[offset : offset + _WAVE_LEN]
    palette = [
        "grey37", "grey50", "dark_cyan", "cyan3",
        "cyan1", "cyan3", "dark_cyan", "grey50",
    ]
    txt = Text()
    for i, ch in enumerate(raw):
        txt.append(ch, style=palette[i % len(palette)])
    return txt


# ---------------------------------------------------------------------------
# Renderable builders
# ---------------------------------------------------------------------------

def _build_glass() -> Text:
    """Build the water-glass ASCII art as a rich Text block."""
    styles = [
        "grey50",       # steam row 1
        "grey50",       # steam row 2
        "grey37",       # glass top
        "cyan1",        # water row 1
        "cyan3",        # water row 2
        "dark_cyan",    # water row 3
        "grey37",       # glass bottom
        "grey37",       # base
    ]
    txt = Text()
    for i, line in enumerate(GLASS_ART):
        txt.append(line, style=styles[i])
        txt.append("\n")
    return txt


def _build_title() -> Text:
    """Build the spaced-out title line."""
    txt = Text()
    txt.append("w a t e r k e y s", style="bold bright_cyan")
    txt.append("\n")
    txt.append("Hydration Keystroke Reminder", style="dim")
    return txt


def _build_info_bar(interval_minutes: int, reminder_count: int) -> Text:
    """Build the info bar showing interval and reminder count."""
    txt = Text()
    txt.append("Interval ", style="dim")
    txt.append(f"{interval_minutes} min", style="bold")
    txt.append("    ", style="dim")
    txt.append("Reminders ", style="dim")
    txt.append(str(reminder_count), style="bold")
    return txt


def _build_waiting_content(
    remaining_secs: int,
    tick: int,
    interval_minutes: int,
    reminder_count: int,
) -> Panel:
    """Build the full-screen panel for the WAITING state."""
    mins, secs = divmod(remaining_secs, 60)
    timer_str = f"{mins:02d}:{secs:02d}"

    wave = _wave_frame(tick)
    timer_line = Text()
    timer_line.append_text(wave)
    timer_line.append("   ")
    timer_line.append(timer_str, style="bold cyan1")
    timer_line.append(" until next reminder", style="dim")

    group = Group(
        Text(""),
        Align.center(_build_glass()),
        Align.center(_build_title()),
        Text(""),
        Align.center(_build_info_bar(interval_minutes, reminder_count)),
        Text(""),
        Align.center(timer_line),
        Text(""),
    )

    return Panel(
        group,
        title="[bold] waterkeys [/]",
        subtitle="[dim]p + Enter: pause    s + Enter: stop[/]",
        border_style="cyan",
        padding=(1, 2),
        expand=True,
    )


def _build_paused_content(
    remaining_secs: int,
    interval_minutes: int,
    reminder_count: int,
) -> Panel:
    """Build the full-screen panel for the PAUSED state."""
    mins, secs = divmod(remaining_secs, 60)
    timer_str = f"{mins:02d}:{secs:02d}"

    paused_badge = Text()
    paused_badge.append("  PAUSED  ", style="bold white on dark_orange3")

    timer_line = Text()
    timer_line.append(timer_str, style="bold yellow")
    timer_line.append(" remaining (paused)", style="dim")

    group = Group(
        Text(""),
        Align.center(_build_glass()),
        Align.center(_build_title()),
        Text(""),
        Align.center(_build_info_bar(interval_minutes, reminder_count)),
        Text(""),
        Align.center(paused_badge),
        Text(""),
        Align.center(timer_line),
        Text(""),
    )

    return Panel(
        group,
        title="[bold] waterkeys [/]",
        subtitle="[dim]c + Enter: continue    s + Enter: stop[/]",
        border_style="yellow",
        padding=(1, 2),
        expand=True,
    )


def _build_reminder_content(
    phrase_index: int,
    reminder_number: int,
    interval_minutes: int,
    reminder_count: int,
) -> Panel:
    """Build the full-screen panel for the REMINDER state."""
    target = len(PHRASE)
    frac = phrase_index / target if target else 0
    pct = int(frac * 100)

    header_txt = Text()
    header_txt.append(f"REMINDER #{reminder_number}", style="bold cyan1")

    instruction = Text()
    instruction.append("Type ", style="dim")
    instruction.append(str(target), style="bold")
    instruction.append(" characters anywhere -- they become ", style="dim")
    instruction.append(f'"{PHRASE}"', style="bold cyan1")

    progress = ProgressBar(total=target, completed=phrase_index, width=40)

    counter = Text()
    counter.append(f"{pct}%", style="bold white")
    counter.append(f"  {phrase_index}/{target} keys", style="dim")

    group = Group(
        Text(""),
        Align.center(_build_glass()),
        Align.center(_build_title()),
        Text(""),
        Align.center(_build_info_bar(interval_minutes, reminder_count)),
        Text(""),
        Align.center(header_txt),
        Text(""),
        Align.center(instruction),
        Text(""),
        Align.center(progress),
        Align.center(counter),
        Text(""),
    )

    return Panel(
        group,
        title="[bold] waterkeys [/]",
        subtitle=f"[dim]type {target} keys anywhere...[/]",
        border_style="bright_cyan",
        padding=(1, 2),
        expand=True,
    )


def _build_stopped_content(
    reminder_count: int,
    interval_minutes: int,
) -> Panel:
    """Build the full-screen panel for the STOPPED state."""
    ts = datetime.now().strftime("%H:%M:%S")

    goodbye = Text()
    goodbye.append("Session ended at ", style="dim")
    goodbye.append(ts, style="bold")

    count_line = Text()
    count_line.append("Reminders delivered  ", style="dim")
    count_line.append(str(reminder_count), style="bold bright_cyan")

    message = Text()
    message.append("Stay hydrated!", style="bold medium_purple1")

    group = Group(
        Text(""),
        Align.center(_build_glass()),
        Align.center(_build_title()),
        Text(""),
        Align.center(_build_info_bar(interval_minutes, reminder_count)),
        Text(""),
        Align.center(goodbye),
        Align.center(count_line),
        Text(""),
        Align.center(message),
        Text(""),
    )

    return Panel(
        group,
        title="[bold] waterkeys [/]",
        subtitle="",
        border_style="medium_purple1",
        padding=(1, 2),
        expand=True,
    )


# ---------------------------------------------------------------------------
# AppleScript helper
# ---------------------------------------------------------------------------

def _applescript_replace(delete_count: int, text: str) -> bool:
    """Delete *delete_count* characters, then type *text* via AppleScript."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    script = (
        "tell application \"System Events\"\n"
        f"  repeat {delete_count} times\n"
        "    key code 51\n"
        "  end repeat\n"
        "  delay 0.05\n"
        f"  keystroke \"{escaped}\"\n"
        "end tell"
    )
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=10,
    )
    return result.returncode == 0


# ---------------------------------------------------------------------------
# Input listener thread
# ---------------------------------------------------------------------------

def _input_listener() -> None:
    """Daemon thread: reads stdin for p/c/s commands."""
    while not _stop_event.is_set():
        try:
            line = input()
        except (EOFError, KeyboardInterrupt, OSError):
            return
        cmd = line.strip().lower()
        if cmd == "p" and not _pause_event.is_set():
            _resume_event.clear()
            _pause_event.set()
        elif cmd == "c" and _pause_event.is_set():
            _pause_event.clear()
            _resume_event.set()
        elif cmd == "s":
            _stop_event.set()


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------

class HydrationReminder:
    """Full-screen TUI hydration reminder."""

    def __init__(self, interval_minutes: int = 60) -> None:
        self.interval_minutes = interval_minutes
        self.interval_seconds = interval_minutes * 60
        self.phrase_index = 0
        self.reminder_count = 0
        self.state = State.WAITING
        self._remaining_secs = self.interval_seconds
        self._tick = 0

    # -- public -----------------------------------------------------------

    def start(self) -> None:
        """Main entry point: clear screen and run the Live loop."""
        signal.signal(signal.SIGINT, self._handle_sigint)
        signal.signal(signal.SIGTERM, self._handle_sigint)

        # Start the input listener daemon thread.
        listener_thread = threading.Thread(target=_input_listener, daemon=True)
        listener_thread.start()

        console.clear()
        print("\033[3J", end="", flush=True)

        with Live(
            self._build_screen(),
            console=console,
            refresh_per_second=2,
            screen=True,
        ) as live:
            self._live = live
            self._run_loop()

        # After Live exits, show the stopped screen briefly.
        console.clear()
        console.print(
            _build_stopped_content(self.reminder_count, self.interval_minutes)
        )

    # -- main loop --------------------------------------------------------

    def _run_loop(self) -> None:
        """State-machine loop running inside the Live context."""
        self.state = State.WAITING
        self._remaining_secs = self.interval_seconds
        self._tick = 0

        while not _stop_event.is_set():
            if self.state == State.WAITING:
                self._do_waiting()
            elif self.state == State.PAUSED:
                self._do_paused()
            elif self.state == State.REMINDER:
                self._do_reminder()
            else:
                break

        self.state = State.STOPPED

    def _do_waiting(self) -> None:
        """Count down, updating the Live display twice per second."""
        while self._remaining_secs > 0 and not _stop_event.is_set():
            if _pause_event.is_set():
                self.state = State.PAUSED
                return

            self._live.update(self._build_screen())
            time.sleep(0.5)
            self._remaining_secs -= 0.5
            # Advance the wave animation once per second (every 2 ticks).
            self._tick += 1

        if not _stop_event.is_set():
            self.state = State.REMINDER

    def _do_paused(self) -> None:
        """Sit in PAUSED state until resumed or stopped."""
        while not _stop_event.is_set():
            if not _pause_event.is_set():
                self.state = State.WAITING
                return
            self._live.update(self._build_screen())
            time.sleep(0.5)

    def _do_reminder(self) -> None:
        """Activate reminder mode, then reset timer for next cycle."""
        self.phrase_index = 0
        self._live.update(self._build_screen())

        with Listener(on_press=self._on_press) as kb_listener:
            # Poll until the listener finishes or stop is requested.
            while kb_listener.is_alive() and not _stop_event.is_set():
                self._live.update(self._build_screen())
                kb_listener.join(timeout=0.3)

        if not _stop_event.is_set():
            time.sleep(0.15)
            _applescript_replace(len(PHRASE), PHRASE)
            self.reminder_count += 1

        # Reset for next cycle.
        self.state = State.WAITING
        self._remaining_secs = self.interval_seconds
        self._tick = 0

    # -- keyboard callback ------------------------------------------------

    def _on_press(self, key) -> bool | None:
        """pynput callback: count printable key presses."""
        if _stop_event.is_set():
            return False
        if not self._is_printable(key):
            return True
        self.phrase_index += 1
        if self.phrase_index >= len(PHRASE):
            return False
        return True

    # -- screen builder ---------------------------------------------------

    def _build_screen(self):
        """Return the renderable for the current state."""
        if self.state == State.WAITING:
            return _build_waiting_content(
                int(self._remaining_secs),
                self._tick,
                self.interval_minutes,
                self.reminder_count,
            )
        if self.state == State.PAUSED:
            return _build_paused_content(
                int(self._remaining_secs),
                self.interval_minutes,
                self.reminder_count,
            )
        if self.state == State.REMINDER:
            return _build_reminder_content(
                self.phrase_index,
                self.reminder_count + 1,
                self.interval_minutes,
                self.reminder_count,
            )
        return _build_stopped_content(
            self.reminder_count,
            self.interval_minutes,
        )

    # -- helpers ----------------------------------------------------------

    @staticmethod
    def _is_printable(key) -> bool:
        try:
            return key.char is not None
        except AttributeError:
            return False

    def _handle_sigint(self, _signum, _frame) -> None:
        _stop_event.set()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="waterkeys",
        description="Hydration keystroke reminder -- periodically replaces your "
        'keystrokes with "drink water".',
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        metavar="MINUTES",
        help="Minutes between reminders (default: 60).",
    )
    args = parser.parse_args()

    if args.interval <= 0:
        print("Error: interval must be a positive number of minutes.", file=sys.stderr)
        sys.exit(1)

    reminder = HydrationReminder(interval_minutes=args.interval)
    reminder.start()


if __name__ == "__main__":
    main()
