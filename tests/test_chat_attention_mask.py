from types import SimpleNamespace

import pytest
import torch

from marksec.attack.llmp.llmp import LLMParaphraseAttack
from marksec.attack.sira.sira import SIRAAttack


class ChatTokenizer:
    eos_token_id = 2
    pad_token_id = 2

    def apply_chat_template(self, messages, **kwargs):
        # The middle EOS token is part of the prompt, not padding.
        return torch.tensor([[1, 2, 3]])

    def decode(self, token_ids, skip_special_tokens=True):
        return 'rewritten'


class RecordingModel:
    device = torch.device('cpu')

    def to(self, device):
        return self

    def eval(self):
        return self

    def generate(self, input_ids, attention_mask=None, **kwargs):
        self.input_ids = input_ids
        self.attention_mask = attention_mask
        return torch.cat((input_ids, torch.tensor([[4]])), dim=1)


@pytest.mark.parametrize('method', ['LLMP', 'SIRA'])
def test_chat_rewrites_preserve_prompt_tokens_in_attention_mask(method):
    tokenizer = ChatTokenizer()
    model = RecordingModel()
    if method == 'LLMP':
        config = SimpleNamespace(device='cpu', generation_config={'max_new_tokens': 1})
        attack = LLMParaphraseAttack(config, base_model=model, tokenizer=tokenizer)
    else:
        config = SimpleNamespace(self_information_threshold=30,
                                 generation_config={'max_new_tokens': 1})
        attack = SIRAAttack(config, 'cpu', None, model, tokenizer)

    assert attack._generate('rewrite this') == 'rewritten'
    assert torch.equal(model.attention_mask, torch.ones_like(model.input_ids))
