"""End-to-end eval of the facts version: email -> Qwen3-4B facts -> write_reply -> draft or person.
checked_reply is the same reply after the check against bookings.csv.

python e2e_facts_eval.py OUT.csv IN.csv [IN.csv ...]     needs torch and transformers.
No random seeds: the model always takes its most likely token, so one run per email is enough.
"""
import csv
import sys
import time
from datetime import date

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from assistant import FACTS_PROMPT, find_booking, write_checked_reply, write_reply

TODAY = date(2027, 1, 1)   # fixed, so the dates in bookings.csv always mean the same thing
MODEL = "Qwen/Qwen3-4B"
DEVICE = "cuda" if torch.cuda.is_available() else "mps"

if __name__ == "__main__":
    emails = {}
    for path in sys.argv[2:]:
        with open(path, encoding="utf-8") as f:
            emails.update({r["email"]: path for r in csv.DictReader(f)})
    with open("bookings.csv", encoding="utf-8") as f:
        bookings = {b["ref"]: b for b in csv.DictReader(f)}
    tok = AutoTokenizer.from_pretrained(MODEL)
    llm = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float16).to(DEVICE)
    with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["file", "email", "facts", "reply", "checked_reply", "tokens_in", "tokens_out", "seconds"])
        for email, path in emails.items():
            text = tok.apply_chat_template([{"role": "system", "content": FACTS_PROMPT}, {"role": "user", "content": "Email: " + email}],
                                           tokenize=False, add_generation_prompt=True, enable_thinking=False)
            inputs = tok(text, return_tensors="pt").to(DEVICE)
            n, start = inputs["input_ids"].shape[1], time.time()
            with torch.no_grad():
                ids = llm.generate(**inputs, max_new_tokens=200, do_sample=False)[0]
            facts = tok.decode(ids[n:], skip_special_tokens=True).strip()
            out.writerow([path, email, facts, write_reply(email, facts) or "",
                          write_checked_reply(email, facts, find_booking(email, bookings), TODAY) or "", n, len(ids) - n, round(time.time() - start, 1)])
            f.flush()
