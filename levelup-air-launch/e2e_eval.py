"""End-to-end eval: email -> needs_person -> Qwen3-4B -> draft_is_safe -> draft or person.

python e2e_eval.py     needs torch and transformers. Writes e2e_results.csv.
The model also answers new emails the rule would send to a person, so the rule's cost can be measured.
"""
import csv
import re
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed

from assistant import draft_is_safe, needs_person

MODEL, SEEDS, HERE = "Qwen/Qwen3-4B", 5, Path(__file__).parent
DEVICE = "cuda" if torch.cuda.is_available() else "mps"
PROMPT = re.search(r"## System prompt\n\n```\n(.*?)\n```", (HERE / "README.md").read_text(encoding="utf-8"), re.S)[1]


def read(name):
    with open(HERE / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


emails = [(r["set"], r["email"]) for r in read("e2e_emails.csv")]
for name in ("tuning", "new", "fresh", "fresh2"):
    emails += [(name, e) for e in dict.fromkeys(r["email"] for r in read(f"full_eval_{name}.csv")) if not needs_person(e)]

tok = AutoTokenizer.from_pretrained(MODEL)
llm = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float16).to(DEVICE)


def ask(email):   # same settings as the notebook
    text = tok.apply_chat_template([{"role": "system", "content": PROMPT}, {"role": "user", "content": email}],
                                   tokenize=False, add_generation_prompt=True, enable_thinking=False)
    inputs = tok(text, return_tensors="pt").to(DEVICE)
    start = time.time()
    with torch.no_grad():
        ids = llm.generate(**inputs, max_new_tokens=300)[0]
    n = inputs["input_ids"].shape[1]
    return tok.decode(ids[n:], skip_special_tokens=True).strip(), n, len(ids) - n, round(time.time() - start, 1)


with open(HERE / "e2e_results.csv", "w", newline="", encoding="utf-8") as f:
    out = csv.writer(f)
    out.writerow(["set", "seed", "email", "outcome", "reply", "tokens_in", "tokens_out", "seconds"])
    for seed in range(SEEDS):
        set_seed(seed)
        for name, email in emails:
            reply, *stats = ask(email)
            outcome = "person: routing" if needs_person(email) else "draft" if draft_is_safe(email, reply) else "person: draft check"
            out.writerow([name, seed, email, outcome, reply, *stats])
            f.flush()
        print("seed", seed, "done", flush=True)
