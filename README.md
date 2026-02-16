# waterkeys

A full-screen terminal app that reminds you to drink water by periodically intercepting your keystrokes and replacing them with "drink water".

## How it works

1. The script starts a full-screen TUI with a countdown timer and animated wave.
2. When the timer reaches zero, **reminder mode** activates.
3. You type 11 characters in any app (they appear normally), then all 11 are deleted and replaced with "drink water".
4. The timer resets and the cycle repeats.

## Prerequisites

- Python 3.10 or later
- macOS (tested on macOS Ventura and later)
- **Accessibility permission** for the terminal app that runs the script (see below)

## Installation

```bash
cd ~/Downloads/waterkeys
pip install -r requirements.txt
```

## Usage

Run with the default 60-minute interval:

```bash
python main.py
```

Set a custom interval (in minutes):

```bash
python main.py --interval 45
```

## Keyboard Controls

While the app is running, type a command and press Enter:

| Command       | Action                           |
|---------------|----------------------------------|
| `p` + Enter   | Pause the countdown timer        |
| `c` + Enter   | Continue (resume) the timer      |
| `s` + Enter   | Stop the session and exit        |
| Ctrl+C        | Stop the session and exit        |

## Terminal Screens

The app takes over the entire terminal window with a single full-screen panel that updates in place -- no scrolling.

### Waiting (countdown active)

An animated wave scrolls across the screen while the timer counts down to the next reminder.

```
╭────────────────────────────────  waterkeys  ─────────────────────────────────╮
│                                                                              │
│                                     .   .   .   .                            │
│                                      .   .   .                               │
│                                    +───────────+                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    +─────┬─────+                             │
│                                        ━━┻━━                                 │
│                                                                              │
│                         w a t e r k e y s                                    │
│                         Hydration Keystroke Reminder                         │
│                                                                              │
│                        Interval 60 min    Reminders 2                        │
│                                                                              │
│         . ~ . ~ . ~ . ~ . ~ . ~ . ~ . ~    59:59 until next reminder         │
│                                                                              │
╰──────────────────── p + Enter: pause    s + Enter: stop ─────────────────────╯
```

### Paused

The timer freezes and the border turns yellow. Resume with `c + Enter`.

```
╭────────────────────────────────  waterkeys  ─────────────────────────────────╮
│                                                                              │
│                                     .   .   .   .                            │
│                                      .   .   .                               │
│                                    +───────────+                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    +─────┬─────+                             │
│                                        ━━┻━━                                 │
│                                                                              │
│                         w a t e r k e y s                                    │
│                         Hydration Keystroke Reminder                         │
│                                                                              │
│                        Interval 60 min    Reminders 2                        │
│                                                                              │
│                                    PAUSED                                    │
│                                                                              │
│                           59:59 remaining (paused)                           │
│                                                                              │
╰─────────────────── c + Enter: continue    s + Enter: stop ───────────────────╯
```

### Reminder active

A progress bar fills as you type. Once it reaches 100%, your last 11 characters are replaced with "drink water".

```
╭────────────────────────────────  waterkeys  ─────────────────────────────────╮
│                                                                              │
│                                     .   .   .   .                            │
│                                      .   .   .                               │
│                                    +───────────+                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    +─────┬─────+                             │
│                                        ━━┻━━                                 │
│                                                                              │
│                         w a t e r k e y s                                    │
│                         Hydration Keystroke Reminder                         │
│                                                                              │
│                        Interval 60 min    Reminders 2                        │
│                                                                              │
│                                 REMINDER #3                                  │
│                                                                              │
│           Type 11 characters anywhere -- they become "drink water"           │
│                                                                              │
│                              ━━━━━━━━━━━━━━━━━━                              │
│                                45%  5/11 keys                                │
│                                                                              │
╰────────────────────────── type 11 keys anywhere... ──────────────────────────╯
```

### Session over

Shown briefly when you stop the app with `s + Enter` or Ctrl+C.

```
╭────────────────────────────────  waterkeys  ─────────────────────────────────╮
│                                                                              │
│                                     .   .   .   .                            │
│                                      .   .   .                               │
│                                    +───────────+                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    | ≋≋≋≋≋≋≋≋≋ |                             │
│                                    +─────┬─────+                             │
│                                        ━━┻━━                                 │
│                                                                              │
│                         w a t e r k e y s                                    │
│                         Hydration Keystroke Reminder                         │
│                                                                              │
│                        Interval 60 min    Reminders 3                        │
│                                                                              │
│                          Session ended at 16:43:24                           │
│                            Reminders delivered  3                            │
│                                                                              │
│                                Stay hydrated!                                │
│                                                                              │
╰──────────────────────────────────────────────────────────────────────────────╯
```

## Granting Accessibility permissions on macOS

The script needs Accessibility access to intercept and replace keystrokes. Without this permission it will not work.

1. Open **System Settings**.
2. Go to **Privacy & Security** > **Accessibility**.
3. Click the lock icon to make changes (you may need to enter your password).
4. Click the **+** button and add your terminal application (e.g. Terminal, iTerm2, or Cursor's integrated terminal).
5. Make sure the toggle next to the app is **enabled**.
6. Restart the terminal app, then run the script again.

## Project structure

```
waterkeys/
  .cursor/rules/        -- Cursor AI rules
  main.py               -- Entry point and all logic
  requirements.txt      -- Python dependencies
  README.md             -- This file
```

## Dependencies

| Package | Purpose |
|---------|---------|
| pynput  | Cross-platform keyboard monitoring and control |
| rich    | Full-screen terminal UI with in-place updates  |

## License

This project is for personal use.
