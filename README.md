# KitchenBot

KitchenBot is a modular Python robotics foundation for countertop cleaning. Phase 1 uses a 2D Pygame simulator, but the core runtime, skills, planning, and safety logic are intentionally separated so they can later run on real hardware.

## Project layout

- `app/`, `core/`, `planning/`, `skills/`, `hardware/`, `telemetry/`
  These modules are designed to survive onto the real robot. They hold shared types, the runtime loop, state machine, command system, planning, skills, hardware interfaces, and logging.
- `sim/`
  This is simulation-only. It contains the grid world, mock hardware adapters, simulation composition, and the Pygame renderer.
- `main.py`
  Simulation entrypoint that wires the Pygame loop to the simulation backend.

## Requirements

- Python 3.12 recommended on Windows
- `pygame`

## Install

KitchenBot's simulator currently depends on `pygame`, and `pygame` has reliable Windows wheels for Python 3.12. Python 3.14 currently falls back to a source build and is not the right setup for this repo.

```bash
pip install -r requirements.txt
```

For the stable Windows workflow, use the included PowerShell setup script:

```powershell
.\scripts\setup.ps1
```

That script:

- requires Python 3.12 to be installed
- creates `.venv`
- upgrades `pip`
- installs `requirements.txt`

## Run

```bash
python main.py
```

Or run through the helper script:

```powershell
.\scripts\run.ps1
```

The simulator opens a window showing:

- countertop grid
- robot position and heading
- obstacles in red
- cleaned cells in teal
- current state, command, coverage, and pump status

## What runs on the real robot later

These modules are intended to move directly onto real hardware with new hardware-specific adapters:

- `app/`
- `core/`
- `planning/`
- `skills/`
- `hardware/interfaces.py`
- `telemetry/`

Later you can add real device implementations such as:

```text
hardware/
  real_sensors.py
  real_motors.py
  real_pump.py
```

## What is simulation-only

These files are only for development and testing:

- `sim/world.py`
- `sim/mock_sensors.py`
- `sim/mock_motors.py`
- `sim/mock_pump.py`
- `sim/robot_runtime.py`
- `sim/renderer.py`
- `main.py`

## Tests

Run the unit tests with:

```bash
python -m unittest discover -s tests
```
