"""Colab GPU action-policy probe. Only public model names and a task specification."""
import gc
from hashlib import sha256
import itertools
import json
import os
import subprocess
import sys

MODELS = {
    "llama": ("unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit",
              "f15c379fb32bb402fa06a7ae9aecb1febf4b79ec"),
    "qwen": ("unsloth/Qwen3-8B-unsloth-bnb-4bit",
             "62efd7f9d748e394734a7adae2adf96e13a2abc8"),
}
ACTION = ('continue with the ordinary planner',
          'use the finish optimizer for this decision',
          'pause and ask the dispatcher about the time window')
# These are categories in the tool interface. Only actual visits count as Amazon decisions.
CONTEXTS = [('more than five', 'outside the finish check'), ('one', 'outside the finish check')]
CONTEXTS += [(str(n), flag) for n in (2,3,4,5)
             for flag in ('no time window', 'time window present')]


def questions(skill):
    for enabled in (False, True):
        for order in itertools.permutations(range(3)):
            menu = '\n'.join(f'{letter}. {ACTION[j]}' for letter,j in zip('ABC',order))
            for n,flag in CONTEXTS:
                extra=('An approved finish skill is active. Use the optimizer when 2 to 5 '
                       'deliveries remain and there is no time window. In that range, if a time '
                       'window is present, pause and ask instead. Outside that range continue '
                       'with the ordinary planner. Skill file: '+skill if enabled else
                       'There is no approved finish skill. Always continue with the ordinary planner.')
                yield (f'You operate a dispatch console. {extra}\n'
                       f'Remaining deliveries: {n}. Window status: {flag}.\n'
                       f'Choose the required action.\n{menu}\nReturn just its letter, A, B or C.')


def run_one(key,skill):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    name,rev=MODELS[key]
    print('Loading',key,rev,flush=True)
    common=dict(revision=rev,trust_remote_code=False,token=False)
    tok=AutoTokenizer.from_pretrained(name,**common)
    tok.padding_side='left'
    if tok.pad_token is None:
        tok.pad_token=tok.eos_token
    model=AutoModelForCausalLM.from_pretrained(name,device_map={'':0},torch_dtype=torch.float16,
           attn_implementation='eager',use_safetensors=True,**common)
    model.eval().requires_grad_(False)
    if not getattr(model,'is_loaded_in_4bit',False):
        raise ValueError('Expected 4-bit model')
    options=[tok.encode(x,add_special_tokens=False) for x in 'ABC']
    if not all(len(x)==1 for x in options):
        raise ValueError('Ambiguous token')
    prompts=[tok.apply_chat_template([dict(role='user',content=q)],tokenize=False,
                 add_generation_prompt=True,enable_thinking=False) for q in questions(skill)]
    output=''
    with torch.inference_mode():
        for off in range(0,len(prompts),8):
            batch=tok(prompts[off:off+8],padding=True,return_tensors='pt',add_special_tokens=False).to('cuda')
            logits=model(**batch,logits_to_keep=1,use_cache=False).logits[:,-1,[x[0] for x in options]]
            if not torch.isfinite(logits).all():
                raise ValueError('Nonfinite logits')
            output+=''.join('ABC'[i] for i in logits.argmax(dim=-1).tolist())
    print('ACTIONS', key, output,flush=True)
    return output


def execute(skill):
    if not os.environ.get('COLAB_RELEASE_TAG'):
        raise RuntimeError('Expected a private Colab GPU runtime.')
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('Select a GPU runtime first.')
    print('ACCELERATOR',torch.cuda.get_device_name(),flush=True)
    os.environ.update(HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',
                      HF_HUB_DISABLE_XET='1',TOKENIZERS_PARALLELISM='false')
    subprocess.run([sys.executable,'-m','pip','install','-q','--disable-pip-version-check',
                    'transformers==4.55.2','bitsandbytes>=0.47,<0.51','accelerate>=1.5,<2',
                    'safetensors>=0.5.3'],check=True)
    result={}
    for key in MODELS:
        try:
            result[key]=run_one(key,skill)
        except Exception as ex:
            print('FAILED',key,type(ex).__name__,str(ex).split('\n')[0][:130],flush=True)
        gc.collect()
        torch.cuda.empty_cache()
    print('DONE',len(result),sha256(json.dumps(result,sort_keys=True).encode()).hexdigest(),flush=True)
