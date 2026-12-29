"""Prepare a private Colab fallback offline or check its downloaded ZIP without installing it."""
import argparse
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from zipfile import ZipFile

if __package__:
    from . import pack_training
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools import pack_training


WORKER = '03f861f988f96c1f4d5b417b8b20eed70feba2bc27950d7bbc2b400ad86d2e53'
PREFERENCES = '277ec37d7d9ff3e84a9fef423fc575f56aed818946ec9b6b8f4b0a407ff75bd0'
TRAINING = '0bd14a247335c01d441e23c283d1d74f962d95bec20d6b876dcc248ce4f86cf8'
KAGGLE = '''    if not Path("/kaggle/working").is_dir():
        raise SystemExit("This worker is restricted to Kaggle")'''
COLAB = '''    if not os.environ.get("COLAB_RELEASE_TAG") or not Path("/content").is_dir():
        raise RuntimeError("Use a hosted Google Colab GPU runtime")
    from google.colab import files
    import torch
    if not torch.cuda.is_available() or torch.version.cuda is None or torch.cuda.device_count() != 1:
        raise RuntimeError("Select a single Colab CUDA GPU before running")
    output = Path("/content/heirloom-wave-eight")
    output.mkdir(exist_ok=False)'''


def export(binding):
    """This function is copied into the notebook and runs after both fits succeed."""
    from google.colab import files
    from zipfile import ZipFile
    output = Path('/content/heirloom-wave-eight')
    bundle = output / 'heirloom-wave-eight.zip'
    artifacts = {}
    for key in ('llama', 'qwen'):
        weights = (output / (key + '.safetensors')).read_bytes()
        info = json.loads((output / (key + '.json')).read_bytes())
        if (info['weights'] != sha256(weights).hexdigest() or info['evidence'] != binding['preferences']
                or (info['model'], info['revision']) != MODELS[key] or info['seed'] != 8127):
            raise ValueError('Inconsistent fit output')
        info['colab'] = binding
        artifacts[key + '.json'] = (json.dumps(info, indent=2, allow_nan=False) + '\n').encode()
        artifacts[key + '.safetensors'] = weights
    with ZipFile(bundle, 'x') as archive:
        for name, data in artifacts.items():
            archive.writestr(name, data)
    print('Download SHA-256:', sha256(bundle.read_bytes()).hexdigest())
    files.download(str(bundle))


def notebook():
    """Use the Kaggle packager's exact aggregate payload, initialization and attribution."""
    doc = pack_training.notebook()
    intro, worker, training = doc['cells']
    original = ''.join(worker['source'])
    if sha256(original.encode()).hexdigest() != WORKER or pack_training.SOURCE != PREFERENCES:
        raise ValueError('Review changed Wave 8 worker or preferences')
    adjusted = original.replace(KAGGLE, COLAB).replace('Path("/kaggle/working")', 'output')
    if COLAB not in adjusted or '/kaggle/' in adjusted:
        raise ValueError('Unexpected worker layout')
    run = ''.join(training['source'])
    if sha256(run.encode()).hexdigest() != TRAINING:
        raise ValueError('Review changed Wave 8 training cell')
    binding = dict(worker=WORKER, preferences=PREFERENCES,
                   colab_worker=sha256(adjusted.encode()).hexdigest(),
                   training=TRAINING)
    doc['metadata']['colab'] = dict(private_outputs=True)
    doc['metadata']['heirloom'] = binding
    instructions = (
        '# Wave 8 · Private Colab fallback\n\n'
        'Confirm sharing is **Restricted** and only you have access. Use a fresh hosted '
        'free GPU runtime with internet for the pinned public weights and packages. '
        'Keep Drive unmounted and secrets disabled. Run once. Download the ZIP with two '
        'reports and two adapters. Compare its printed SHA-256 before offline validation. '
        'Disconnect and delete the runtime. Fit scores are training results only.\n\n'
    )
    attribution = ''.join(intro['source']).split('Data adapted from ', 1)[1]
    intro['source'] = (instructions + 'Data adapted from ' + attribution).splitlines(True)
    # One cell prevents accidentally reusing definitions from an earlier execution.
    worker['source'] = (adjusted + '\n' + run + '\n' + inspect.getsource(export)
                        + f'\nexport({binding!r})\n').splitlines(True)
    doc['cells'] = [intro, worker]
    return doc


def verify(path, digest):
    """Check integrity and replay training margins. Self-reported hashes cannot attest a VM."""
    from tools.adapter_artifacts import validate
    binding = notebook()['metadata']['heirloom']
    if not 0 < path.stat().st_size < 410000 or sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError('Unexpected download size or digest')
    expected = sorted(k + ext for k in ('llama', 'qwen') for ext in ('.json', '.safetensors'))
    pairs = json.loads((pack_training.ROOT / 'data/training_preferences.json').read_bytes())['pairs']
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != expected or any(
                not 0 < item.file_size < 100000 for item in archive.infolist()):
            raise ValueError('Expected exactly four small artifacts')
        for key in ('llama', 'qwen'):
            info = json.loads(archive.read(key + '.json'))
            if info.get('colab') != binding:
                raise ValueError('Changed Colab run metadata')
            validate(info, archive.read(key + '.safetensors'), key, pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--verify', metavar='SHA256', help='Check a downloaded ZIP against its printed hash')
    args = parser.parse_args()
    if args.verify is not None:
        verify(args.path, args.verify)
        print('Both adapters and training reports verified locally.')
    else:
        if args.path.suffix != '.ipynb':
            parser.error('Specify a new private .ipynb file')
        data = json.dumps(notebook(), indent=1) + '\n'
        with args.path.open('x', encoding='utf8', newline='\n') as target:
            target.write(data)
