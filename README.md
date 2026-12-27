# Heirloom Worlds

**Test the handover before the expert leaves.**

Heirloom Worlds is a local simulation of operational decisions. A dispatcher takes a slower route for a reason the handbook misses. Can a successor learn when to check for a receiving clerk, then make the right call on a different shift?

This repository starts with a deliberately small, synthetic company. The first checkpoint covers a validated world compiler, an isometric city renderer and an opt-in trace exporter. See [the project](outputs/heirloom) and [Future AGI setup](outputs/heirloom/FUTURE_AGI.md).

Run the offline checks with Python 3.11 or newer.

```sh
cd outputs/heirloom
python -B -m unittest discover -s tests -v
```

No credentials or external services are required for local tests.
