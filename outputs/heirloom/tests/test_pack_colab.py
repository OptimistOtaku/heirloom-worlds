"""Exercise the fallback in memory. No hosted runtime, disk output or downloads."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from zipfile import ZipFile

from tools import pack_colab, pack_training
from tools.kaggle_fit import MODELS


class ColabTests(TestCase):
    def setUp(self):
        self.doc = pack_colab.notebook()
        self.code = ''.join(self.doc['cells'][1]['source'])
        self.binding = self.doc['metadata']['heirloom']

    def test_only_environment_and_output_differ(self):
        original = pack_training.notebook()
        self.assertEqual(self.doc['metadata']['accelerator'], 'GPU')
        self.assertEqual(len(self.doc['cells']), 2)
        self.assertEqual(self.doc['cells'][1]['outputs'], [])
        self.assertIn('Restricted', ''.join(self.doc['cells'][0]['source']))
        worker = ''.join(original['cells'][1]['source'])
        run = ''.join(original['cells'][2]['source'])
        adjusted = self.code.split('\nimport base64, zlib\n')[0]
        restored = adjusted.replace(pack_colab.COLAB, pack_colab.KAGGLE).replace(
            '        fit_one(torch, key, evidence, digest, output)',
            '        fit_one(torch, key, evidence, digest, Path("/kaggle/working"))')
        self.assertEqual(restored, worker)
        self.assertIn(run, self.code)
        self.assertEqual(self.binding['colab_worker'], sha256(adjusted.encode()).hexdigest())
        self.assertEqual(self.binding['training'], sha256(run.encode()).hexdigest())
        self.assertEqual(self.binding['preferences'], pack_training.SOURCE)
        self.assertEqual(self.binding['worker'], sha256(worker.encode()).hexdigest())

    def test_reject_worker_or_preference_change(self):
        doc = pack_training.notebook()
        doc['cells'][1]['source'].append('print(123)')
        with patch.object(pack_training, 'notebook', return_value=doc), self.assertRaises(ValueError):
            pack_colab.notebook()
        with patch.object(pack_training, 'SOURCE', 'changed'), self.assertRaises(ValueError):
            pack_colab.notebook()

    def test_no_host_or_no_gpu_stops_before_any_fit(self):
        torch = Mock()
        torch.cuda.is_available.return_value = False
        with patch.dict(sys.modules, {'google.colab': Mock(), 'torch': torch}), \
                patch('os.environ', {}), patch.object(Path, 'is_dir', return_value=True), \
                patch.object(Path, 'mkdir') as create, patch('subprocess.run') as process:
            with self.assertRaisesRegex(RuntimeError, 'hosted Google Colab'):
                exec(self.code, {})
            import os
            os.environ['COLAB_RELEASE_TAG'] = 'mock'
            with self.assertRaisesRegex(RuntimeError, 'single Colab CUDA'):
                exec(self.code, {})
            create.assert_not_called()
            process.assert_not_called()

    def test_bundle_and_separate_check(self):
        namespace = {}
        exec(self.code.split('\nimport base64, zlib\n')[0], namespace)
        exec(self.code[self.code.index('def export(binding):'):].split('\nexport(')[0], namespace)
        files = Mock()
        data = {}
        for key, (model, revision) in MODELS.items():
            weights = key.encode()
            data[key + '.safetensors'] = weights
            data[key + '.json'] = json.dumps(dict(model=model, revision=revision, seed=8127,
                weights=sha256(weights).hexdigest(), evidence=pack_training.SOURCE)).encode()
        archive = BytesIO()
        with patch.dict(sys.modules, {'google.colab': SimpleNamespace(files=files)}), \
                patch.object(Path, 'read_bytes', lambda p: data[p.name]), \
                patch('zipfile.ZipFile', return_value=ZipFile(archive, 'w')), \
                patch('builtins.print'):
            data['heirloom-wave-eight.zip'] = b'mock download'
            namespace['export'](self.binding)
        files.download.assert_called_once_with(str(Path('/content/heirloom-wave-eight/heirloom-wave-eight.zip')))
        with ZipFile(archive) as received:
            self.assertEqual(sorted(received.namelist()), sorted(data.keys() - {'heirloom-wave-eight.zip'}))
            for key in MODELS:
                self.assertEqual(json.loads(received.read(key + '.json'))['colab'], self.binding)
                self.assertEqual(received.read(key + '.safetensors'), key.encode())
        path = Mock()
        path.stat.return_value.st_size = len(archive.getvalue())
        path.read_bytes.return_value = archive.getvalue()
        digest = sha256(archive.getvalue()).hexdigest()
        with patch('tools.adapter_artifacts.validate') as validate, \
                patch.object(pack_colab, 'ZipFile', return_value=ZipFile(archive)):
            pack_colab.verify(path, digest)
            self.assertEqual(validate.call_count, 2)
            with self.assertRaises(ValueError):
                pack_colab.verify(path, 'changed')
            with patch.object(pack_colab, 'WORKER', 'changed'), self.assertRaises(ValueError):
                pack_colab.verify(path, digest)
