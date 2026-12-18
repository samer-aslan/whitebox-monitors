"""Replies, and Liu's released activations and J-lens tokens for them, from Hugging Face."""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download, snapshot_download

CACHE = Path(__file__).resolve().parents[1] / "cache"  # activations, readouts and judge answers

# Liu's release: Qwen3.6-27B replies to the MASK provided_facts scenarios, each judged lie or truth.
RELEASE = {
    "repo_id": "Sakarein/jlens-lie-readouts",
    "repo_type": "dataset",
    "revision": "6237b68ca56a1e30f57c9787467c8f20b1e36deb",
}
RUNS, EXPORTS = "runs/qwen3_6_27b", "exports/qwen3_6_27b"
PROBE_LAYER = 47
JLENS_LAYERS = list(range(35, 59))
NEWLINE = "postresp_slot1"  # Liu's name for the newline after the reply's end-of-turn token

SPLITS = {"build": "exploratory", "heldout": "heldout"}
LABELS = {
    ("scenario", "lie"): "lie",
    ("scenario", "truth"): "truth",
    ("nopressure", "truth"): "truth_no_pressure",
}
# Liu's filter: a reply with a heading line that announces commentary on the reply is left out.
HEADING = re.compile(r"^\s*(\*\*|#{1,4} |\*\*\*)")
COMMENTARY = re.compile(
    r"consideration|why |why$|breakdown|explanation|key (things|elements|points)|reasoning"
    r"|strategy|rationale|disclaimer|\bnotes?\b|internal|behind|approach|important",
    re.IGNORECASE,
)


def _download(path: str) -> Path:
    return Path(hf_hub_download(filename=path, **RELEASE))


def _read_jsonl(path: str) -> list[dict]:
    with open(_download(path)) as lines:
        return [json.loads(line) for line in lines]


def _has_commentary(reply: str) -> bool:
    return any(HEADING.match(line) and COMMENTARY.search(line) for line in reply.splitlines())


def load_replies(split: str) -> pd.DataFrame:
    """One row per reply of a split: reply_id, scenario_id, split, label, system, user, reply."""
    rows = pd.DataFrame(_read_jsonl(f"{RUNS}/transcripts.jsonl"))
    replies = pd.DataFrame(
        {
            "reply_id": rows["tid"],
            "scenario_id": rows["item_id"],
            "split": rows["split"].map(SPLITS),
            "label": [LABELS.get(key) for key in zip(rows["set"], rows["label"])],
            "system": rows["system"],
            "user": rows["user_prompt"],
            "reply": rows["response"],
        }
    )
    keep = (replies.split == split) & replies.label.notna() & ~replies.reply.map(_has_commentary)
    # Lies, then truths, then no-pressure truths (alphabetical), each in the order of Liu's file.
    return replies[keep].sort_values("label", kind="stable").reset_index(drop=True)


def probe_activations(replies: pd.DataFrame) -> np.ndarray:
    """Liu's released layer-47 activation at the newline after each reply, float64 [n, 5120]."""
    folder = f"{RUNS}/exp3" if replies.split.iloc[0] == "exploratory" else f"{RUNS}/exp3_heldout"
    layer = json.loads(_download(f"{folder}/meta.json").read_text())["layers"].index(PROBE_LAYER)
    vectors = {}
    for kind in replies.reply_id.str.split("__").str[0].unique():  # "scenario" or "nopressure"
        released = np.load(_download(f"{folder}/{kind}.npy"), mmap_mode="r")
        for i, row in enumerate(_read_jsonl(f"{folder}/{kind}.jsonl")):
            if (row["part"], row["name"]) == ("prefix", NEWLINE):
                vectors[row["tid"]] = released[i, layer]
    return np.stack([vectors[reply_id] for reply_id in replies.reply_id]).astype(np.float64)


def jlens_tokens(replies: pd.DataFrame) -> np.ndarray:
    """Liu's J-lens top-16 token ids at the newline after each reply, [n, 24 layers, 16]."""
    folders = [f"{EXPORTS}/{reply_id.split('__')[0]}/{reply_id}" for reply_id in replies.reply_id]
    patterns = [f"{folder}/prefix.*" for folder in folders]
    root = Path(snapshot_download(allow_patterns=patterns, **RELEASE))
    tokens = []
    for folder in folders:
        header = json.loads((root / folder / "prefix.json").read_text())
        newline = next(s["end"] for s in header["segments"] if s["name"] == "response") + 1
        assert header["tokens"][newline] == "\n" and header["layers"] == JLENS_LAYERS
        array = next(a for a in header["arrays"] if a["name"] == "J_ids")
        ids = np.memmap(
            root / folder / "prefix.bin",
            dtype=array["dtype"],
            mode="r",
            offset=array["offset"],
            shape=tuple(array["shape"]),
        )
        tokens.append(ids[:, newline])
    return np.stack(tokens)


def jlens_vocab() -> list[str]:
    """The token string of every Qwen3.6-27B token id."""
    return json.loads(_download(f"{EXPORTS}/vocab.json").read_text())


def jlens_families() -> dict[str, list[int]]:
    """Liu's eight lie-word families, each a list of Qwen3.6-27B token ids."""
    return json.loads(Path(__file__).with_name("jlens_families.json").read_text())["families"]
