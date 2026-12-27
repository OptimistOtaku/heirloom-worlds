# Heirloom Worlds

**Test the handover before the expert leaves.**

Heirloom Worlds learns a next-stop preference from recorded Amazon delivery sequences and tests whether a fresh planner can use it on different routes. The illustrated city is schematic. All scored decisions come from the [2021 Amazon Last Mile Routing Research Challenge Dataset](https://registry.opendata.aws/amazon-last-mile-challenges/).

This noncommercial research prototype uses a 13-route subset under CC BY-NC 4.0. Read [data attribution, changes and reproduction](outputs/heirloom/DATA.md) before reuse. See [the project](outputs/heirloom) and [Future AGI setup](outputs/heirloom/FUTURE_AGI.md).

Run the offline checks with Python 3.11 or newer.

```sh
cd outputs/heirloom
python -B -m unittest discover -s tests -v
```

No credentials or external services are required for local tests.
