"""Build the standalone private Colab test without exporting any route data."""
from pathlib import Path
import json
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[1]


def build():
    skill=(ROOT/'data/finish_skill.json').read_text(encoding='utf8').strip()
    source=(ROOT/'tools/launch_gpu.py').read_text(encoding='utf8').replace('\r','')
    source+='\nexecute('+repr(skill)+')\n'
    intro=('# Heirloom Worlds · fresh 8B tool decisions\n'
           'Use a private free GPU runtime. Paired before/after prompts. Six menu permutations. '
           'This notebook scores action tokens only. Real route rollouts and Future AGI checks happen locally. '
           'No prompts contain route records or expert answers.\n')
    return dict(nbformat=4,nbformat_minor=5,metadata=dict(accelerator='GPU',
                kernelspec=dict(display_name='Python 3',name='python3'),colab=dict(private_outputs=True)),
                cells=[dict(id='brief',cell_type='markdown',metadata={},source=intro.splitlines(True)),
                       dict(id='experiment',cell_type='code',metadata={},outputs=[],execution_count=None,
                            source=source.splitlines(True))])


if __name__=='__main__':
    import sys
    doc=build()
    payload=json.dumps(doc,ensure_ascii=True,indent=1).encode()
    with Path(sys.argv[1]).open('xb') as f:
        f.write(payload)
    print(sha256(payload).hexdigest())
