"""Make a fake history of 30 Lucebox profiler runs and analyse it.

Runs 0-25 decode at about 120 tok/s on an RTX 3090. Run 26 introduces a
regression to about 104 tok/s. A few runs on a 7900 XTX are mixed in; they are
slower, but they are a different environment, so they are not a regression.

    python examples/demo.py
"""
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from benchsentinel.cli import main  # noqa: E402


def doc(i, tok_s, gpu, rng):
    samples = [tok_s + rng.gauss(0, 1.5) for _ in range(5)]
    mean = sum(samples) / len(samples)
    return {
        "created": f"2026-11-{1 + i // 2:02d}T{(i % 2) * 12:02d}:00:00+00:00",
        "commit": f"{0xA000 + i:x}",
        "config": {"target": "Qwen3.6-27B-Q4_K_M.gguf", "draft": "dflash-draft-3.6-q4_k_m.gguf", "n_gen": 128,
                   "budget": 22, "gpu": gpu, "driver": "580.95", "power": "350.00 W"},
        "runs": [{"prompt": "code", "decode_tok_s": mean, "samples": {"decode_tok_s": samples}}],
        "summary": {"decode_tok_s_mean": mean, "noise": {"noisy": False}},
    }


def run():
    rng = random.Random(7)
    with tempfile.TemporaryDirectory() as d:
        for i in range(30):
            level = 120 if i < 26 else 104
            with open(os.path.join(d, f"profile-{i:02d}.json"), "w") as f:
                json.dump(doc(i, level + rng.gauss(0, 1), "NVIDIA GeForce RTX 3090", rng), f)
        for i in range(6):
            with open(os.path.join(d, f"amd-{i:02d}.json"), "w") as f:
                json.dump(doc(i * 5, 61 + rng.gauss(0, 1), "AMD Radeon RX 7900 XTX", rng), f)
        return main(["lucebox", d, "--series", "decode_tok_s_mean", "--title", "Decode speed trend (demo)"])


if __name__ == "__main__":
    sys.exit(run())
