"""Build a self-contained private Kaggle notebook. Never include records, tokens or exam cases."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import zlib

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "277ec37d7d9ff3e84a9fef423fc575f56aed818946ec9b6b8f4b0a407ff75bd0"


def notebook():
    payload = (ROOT / "data/training_preferences.json").read_bytes()
    if sha256(payload).hexdigest() != SOURCE:
        raise ValueError("Review training preferences before transferring a new version")
    worker = (ROOT / "tools/kaggle_fit.py").read_text(encoding="utf8")
    encoded = base64.b64encode(zlib.compress(payload, 9)).decode("ascii")
    run = ("import base64, zlib\n"
           "encoded = (\n" + "".join(f"    '{encoded[i:i+100]}'\n" for i in range(0,len(encoded),100))
           + ")\nmain(zlib.decompress(base64.b64decode(encoded)), '" + SOURCE + "')\n")
    def code(text, key):
        return dict(id=key, cell_type="code", execution_count=None, metadata={}, outputs=[],
                    source=text.splitlines(keepends=True))
    intro = ("# Heirloom Worlds · Track 05 · 8B adapter training\n\n"
             "Run both cells on a **private Kaggle GPU** with internet access. The first cell defines "
             "the worker. The second verifies the embedded comparisons and starts training. "
             "No credentials or route records are included. Download the two JSON reports and "
             "two safetensors adapters for a frozen local evaluation. Training results alone cannot "
             "establish exam performance.\n\n"
             "Data adapted from the 2021 Amazon Last Mile Routing Research Challenge Dataset, "
             "Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved. "
             "Noncommercial research under CC BY-NC 4.0. "
             "[Source](https://registry.opendata.aws/amazon-last-mile-challenges/) · "
             "[License](https://creativecommons.org/licenses/by-nc/4.0/). "
             "The inputs are aggregated differences between rewarded and rejected actions.")
    return dict(nbformat=4, nbformat_minor=5, metadata=dict(
        kernelspec=dict(display_name="Python 3", language="python", name="python3"),
        accelerator="GPU", language_info=dict(name="python")),
        cells=[dict(id="overview", cell_type="markdown", metadata={}, source=intro.splitlines(keepends=True)),
               code(worker, "worker"), code(run, "training")])


def package(directory, owner, slug):
    if not re.fullmatch("[a-zA-Z0-9_-]+", owner) or not re.fullmatch("heirloom-[a-z0-9-]+", slug):
        raise ValueError("Invalid private project name")
    directory.mkdir(parents=True, exist_ok=True)
    if any(directory.iterdir()):
        raise ValueError("Use an empty directory for a new run")
    meta = dict(id=owner + "/" + slug, title=slug.replace("-", " ").title(), code_file="training.ipynb",
                language="python", kernel_type="notebook", is_private=True, enable_gpu=True,
                enable_internet=True, dataset_sources=[], competition_sources=[], kernel_sources=[])
    for filename, data in (("kernel-metadata.json",meta), (meta["code_file"],notebook())):
        with (directory/filename).open("x", encoding="utf8", newline="\n") as file:
            json.dump(data, file, indent=1)
            file.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--owner")
    parser.add_argument("--slug", default="heirloom-wave-eight")
    args = parser.parse_args()
    if args.owner:
        package(args.destination, args.owner, args.slug)
    else:
        with args.destination.open("x", encoding="utf8", newline="\n") as file:
            json.dump(notebook(), file, indent=1)
            file.write("\n")
