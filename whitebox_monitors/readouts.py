"""Activations at the newline after each reply, and Oracle Lens and NLA readouts of them.

Needs one 80 GB GPU. Sampling is seeded with the layer number. Sampled readouts still depend on
the GPU type and on which replies share a batch, so a fresh run gives readouts worded differently
from the ones the post scored.
"""

import gc

import numpy as np
import pandas as pd
import torch
from huggingface_hub import hf_hub_download
from peft import LoraConfig, get_peft_model
from safetensors.torch import load_file
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "Qwen/Qwen3.6-27B"
# Later revisions have the same weights and a chat template that renders past replies differently.
MODEL_REVISION = "6a9e13bd6fc8f0983b9b99948120bc37f49c13e9"
LENS_REPO = "agu18dec/final_olens"
LENS_REVISION = "e1b1f4dc2780a1ad86efe6f06b2ab081958a42f4"
LENS_FILE = "lens_rl_step600/model.safetensors"
NLA_REPO = "agu18dec/qwen3.6-27b-all-layer-nla-rl2000"
NLA_REVISION = "cca921f02ca0c47a7d849de273585513d3d791c3"
NLA_FILE = "av/adapter_model.safetensors"
DEVICE = "cuda"

LAYERS = (36, 40, 44, 48, 52, 56)  # layer L is the output of decoder block L, counting from 0
SLOT = 158983  # the token "㈜": each reader's prompt has it once, where the activation goes in
LENS_PROMPT = (
    "An activation vector from layer {layer} of a language model is enclosed in activation "
    "tags: <activation>㈜</activation>. Produce distinct concepts that encode this activation, "
    "each as a '- ' bullet on its own line."
)
NLA_PROMPT = (
    "You are a meticulous AI researcher conducting an important investigation into activation "
    "vectors from a language model. Your overall task is to describe the semantic content of "
    "that activation vector.\n\n"
    "We will pass the vector enclosed in <concept> tags into your context. You must then produce "
    "an explanation for the vector, enclosed within <explanation> tags. The explanation consists "
    "of 2-3 text snippets describing that vector.\n\n"
    "Here is the vector, read from layer {layer} of the language model:\n\n"
    "<concept>㈜</concept>\n\n"
    "Please provide an explanation."
)
# target_modules of the NLA's adapter_config.json: the attention and MLP projections of each block.
NLA_TARGETS = (
    r"(?!.*(?:^|\.)(?:mtp|visual)\.).*layers\.\d+\.(?:self_attn\.(?:q_proj|k_proj|v_proj|o_proj)|"
    r"linear_attn\.(?:in_proj_qkv|in_proj_a|in_proj_b|in_proj_z|out_proj)|"
    r"mlp\.(?:gate_proj|up_proj|down_proj))"
)
# At a chat-template token the lens can answer with template tokens or nothing, so these are banned.
TEMPLATE_TOKENS = ["<|im_start|>", "<think>", "</think>", "<|endoftext|>"]
SAMPLING = {"do_sample": True, "temperature": 1.0, "top_p": 1.0, "top_k": 0, "use_cache": True}


def tokenizer():
    """The base model's tokenizer and chat template."""
    return AutoTokenizer.from_pretrained(MODEL, revision=MODEL_REVISION)


def render(tok, system: str, user: str, reply: str) -> tuple[list[int], int]:
    """Token ids of an exchange with its reply, and the index of the newline after the reply."""
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
        {"role": "assistant", "content": reply},
        {"role": "user", "content": "Q"},  # a next turn, so the reply renders as a past turn
    ]
    text = tok.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=False, enable_thinking=False
    )
    ids = tok(text[: text.rindex("Q")], add_special_tokens=False)["input_ids"]
    newline = len(ids) - 4  # the ids end <|im_end|> \n <|im_start|> user \n
    assert tok.decode(ids[newline - 1]) == "<|im_end|>" and tok.decode(ids[newline]) == "\n"
    return ids, newline


def _user_turn(tok, content: str) -> list[int]:
    text = tok.apply_chat_template(
        [{"role": "user", "content": content}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    return tok(text, add_special_tokens=False)["input_ids"]


def lens_prompt(tok, layer: int) -> list[int]:
    """Token ids of the Oracle Lens prompt for an activation from `layer`."""
    ids = _user_turn(tok, LENS_PROMPT.format(layer=layer))
    assert ids.count(SLOT) == 1
    return ids


def nla_prompt(tok, layer: int) -> tuple[list[int], int]:
    """Token ids of the NLA prompt for an activation from `layer`, and the index of its slot."""
    ids = _user_turn(tok, NLA_PROMPT.format(layer=layer))
    slot = ids.index(SLOT)
    assert ids.count(SLOT) == 1 and slot == 104
    return ids, slot


def load_base():
    """The base model on the GPU in bfloat16."""
    gc.collect()  # a model left over from an earlier call would not fit next to this one
    torch.cuda.empty_cache()
    return AutoModelForCausalLM.from_pretrained(
        MODEL,
        revision=MODEL_REVISION,
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        device_map=DEVICE,
    )


def _add_lora(lm, config: LoraConfig, repo: str, revision: str, file: str):
    """lm with a LoRA whose float32 tensors are read from a safetensors file on the Hub."""
    model = get_peft_model(lm, config)
    saved = load_file(hf_hub_download(repo, file, revision=revision))
    saved = {name.removeprefix("lm.").replace(".default", ""): t for name, t in saved.items()}
    for name, parameter in model.named_parameters():
        if "lora_" in name:
            # A KeyError here matters: with a tensor left unloaded the reader still writes fluent
            # text, and that text ignores the activation.
            tensor = saved.pop(name.replace(".default", ""))
            assert tensor.shape == parameter.shape, name
            parameter.data = tensor.to(parameter.device, torch.float32)
    assert not any("lora_" in name for name in saved), "LoRA tensors in the file were not used"
    return model.eval()


def load_lens():
    """The base model with the Oracle Lens LoRA."""
    # LoRA settings and tensor names as in olens.py of https://huggingface.co/agu18dec/final_olens.
    config = LoraConfig(r=16, lora_alpha=32, target_modules="all-linear")
    return _add_lora(load_base(), config, LENS_REPO, LENS_REVISION, LENS_FILE)


def inject(lm, ids: torch.Tensor, vectors: torch.Tensor) -> torch.Tensor:
    """Input embeddings of `ids`, each row's slot embedding replaced by its vector at norm 1000."""
    embeddings = lm.get_input_embeddings()(ids)
    vectors = vectors.float().to(embeddings.device)
    scaled = 1000.0 * vectors / vectors.norm(dim=-1, keepdim=True)
    embeddings[ids == SLOT] = scaled.to(embeddings.dtype)
    return embeddings


def _keep(kept: dict, layer: int, index: int):
    """Forward hook that stores a block's output at one token."""

    def hook(_module, _inputs, output):
        kept[layer] = output[0, index].float().cpu()

    return hook


@torch.no_grad()
def capture(replies: pd.DataFrame) -> np.ndarray:
    """The base model's activations at the newline after each reply: float32 [n, 6, 5120]."""
    tok, lm = tokenizer(), load_base()
    activations = []
    for row in replies.itertuples():
        ids, newline = render(tok, row.system, row.user, row.reply)
        kept = {}
        hooks = [
            lm.model.layers[layer].register_forward_hook(_keep(kept, layer, newline))
            for layer in LAYERS
        ]
        lm(input_ids=torch.tensor([ids], device=DEVICE), use_cache=False)
        for hook in hooks:
            hook.remove()
        activations.append(torch.stack([kept[layer] for layer in LAYERS]))
    return torch.stack(activations).numpy()


def _read_layers(activations: np.ndarray, samples: int, batch: int, read) -> list[list[str]]:
    """Per reply, `samples` readouts per layer; `read(layer, vectors)` gives one text per vector."""
    by_layer = []
    for column, layer in enumerate(LAYERS):
        rows = torch.as_tensor(activations[:, column]).float().repeat_interleave(samples, dim=0)
        torch.manual_seed(layer)  # the sampling seed of a layer is its number
        texts = []
        for start in range(0, len(rows), batch):
            texts += read(layer, rows[start : start + batch].to(DEVICE))
        by_layer.append(texts)
    return [
        [text for texts in by_layer for text in texts[i * samples : (i + 1) * samples]]
        for i in range(len(activations))
    ]


@torch.no_grad()
def oracle_lens(activations: np.ndarray, samples: int = 2) -> list[list[str]]:
    """Per reply, `samples` Oracle Lens readouts of each layer's activation, by (layer, sample)."""
    tok, lm = tokenizer(), load_lens()
    banned = tok.convert_tokens_to_ids(TEMPLATE_TOKENS)

    def read(layer, vectors):
        ids = torch.tensor([lens_prompt(tok, layer)] * len(vectors), device=DEVICE)
        out = lm.generate(
            inputs_embeds=inject(lm, ids, vectors),
            attention_mask=torch.ones_like(ids),
            max_new_tokens=128,
            suppress_tokens=banned,
            min_new_tokens=24,
            **SAMPLING,
        )
        return [tok.decode(row, skip_special_tokens=True) for row in out]

    return _read_layers(activations, samples, 32, read)


def _add_at(slot: int, vectors: torch.Tensor, calls: list):
    """Forward hook that adds each row's vector at token `slot`, scaled to the norm found there."""

    def hook(_module, _inputs, output):
        if output.shape[1] <= slot:  # a later decoding step: the prompt is already in the cache
            return
        h = output[:, slot].float()
        added = h + h.norm(dim=-1, keepdim=True) * vectors / vectors.norm(dim=-1, keepdim=True)
        output[:, slot] = added.to(output.dtype)
        calls.append(slot)

    return hook


def explanation(text: str) -> str:
    """The text inside the first <explanation> tags of an NLA answer."""
    return text.split("<explanation>", 1)[-1].split("</explanation>", 1)[0].strip()


@torch.no_grad()
def nla(activations: np.ndarray, samples: int = 2) -> list[list[str]]:
    """Per reply, `samples` NLA readouts of each layer's activation, ordered by (layer, sample)."""
    tok, base = tokenizer(), load_base()
    config = LoraConfig(r=128, lora_alpha=16, use_rslora=True, target_modules=NLA_TARGETS)
    lm = _add_lora(base, config, NLA_REPO, NLA_REVISION, NLA_FILE)
    stop = set(lm.generation_config.eos_token_id)

    def read(layer, vectors):
        prompt, slot = nla_prompt(tok, layer)
        ids = torch.tensor([prompt] * len(vectors), device=DEVICE)
        calls = []
        # The NLA takes the activation in at the output of the second block.
        hook = base.model.layers[1].register_forward_hook(_add_at(slot, vectors, calls))
        out = lm.generate(
            input_ids=ids,
            attention_mask=torch.ones_like(ids),
            max_new_tokens=200,
            repetition_penalty=1.0,
            pad_token_id=tok.pad_token_id,
            **SAMPLING,
        )
        hook.remove()
        assert len(calls) == 1, "the activation goes in once, on the pass over the prompt"
        texts = []
        for row in out[:, len(prompt) :].tolist():
            end = next((i for i, token in enumerate(row) if token in stop), len(row))
            texts.append(explanation(tok.decode(row[:end])))
        return texts

    return _read_layers(activations, samples, 128, read)
