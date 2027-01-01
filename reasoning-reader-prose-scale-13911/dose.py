"""Summarize exact tokenizer/readback receipts and the 48,000-draw dose."""
from argparse import ArgumentParser
from collections import Counter
import gzip
import json
from pathlib import Path

from tokenizers import Tokenizer


def summarize(args):
    rows = [json.loads(x) for x in gzip.decompress(args.member.read_bytes()).splitlines()]
    manifests = json.loads(args.manifest.read_text())
    joined, member2 = map(json.loads,args.native_2b.read_text().splitlines())
    _, member9, en, uk = map(json.loads,args.native_9b.read_text().splitlines())
    token_audit = json.loads(args.token_audit.read_text())
    assert member2 == member9
    assert joined["valid_rows"] == manifests["candidate"]["rows"] == 42226
    assert member2["valid_rows"] == member2["formal_oracle_rows"] == len(rows) == 768
    assert all(not r["skipped"] and r["incorrect_hint_fields"]==0 for r in (joined,member2,en,uk))
    assert member2["prompt_tokens"] == token_audit["prompt_tokens"]
    token = Tokenizer.from_file(str(args.tokenizer))
    lengths = [len(token.encode(r["prompt"],add_special_tokens=False).ids) for r in rows]
    assert len(lengths)==len(rows) and sum(lengths)==member2["prompt_tokens"]
    n,s,w,k = joined["valid_rows"],len(rows),len({r["world_id"] for r in rows}),1500*32
    draws = {
        "assumption": "independent uniform row draws with replacement; attempts, not applied updates",
        "draws": k,
        "expected_member_draws": k*s/n,
        "expected_distinct_member_rows": s*(1-(1-1/n)**k),
        "expected_distinct_member_worlds": w*(1-(1-3/n)**k),
        "expected_complete_triplets": w*(1-3*(1-1/n)**k+3*(1-2/n)**k-(1-3/n)**k),
        "previous_531_authored_72_expected_draws_at_its_previous_bank": k*72/41458,
    }
    return dict(native_pin="84c204225d897e115559536d3064b33d8a6ca003",
                candidate=joined, member=member2, languages={"en":en,"uk":uk},
                exact_oracles={"independent_sat":manifests["independent_sat_oracle_rows"],
                               "native":member2["formal_oracle_rows"]},
                tokenizer=token_audit, prompt_length_histogram=Counter(map(str,lengths)),
                prompt_rows_exceeding_512=sum(x>512 for x in lengths),
                prompt_rows_exceeding_640=sum(x>640 for x in lengths),
                prompt_rows_exceeding_512_by_language=Counter(r["language"] for r,v in zip(rows,lengths,strict=True) if v>512),
                row_fraction=s/n,prompt_token_fraction=member2["prompt_tokens"]/joined["prompt_tokens"],
                base_answer_token_fraction=member2["answer_tokens"]/joined["answer_tokens"],uniform_dose=draws)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("member","manifest","native-2b","native-9b","token-audit","tokenizer"):
        cli.add_argument(f"--{name}",type=Path,required=True)
    print(json.dumps(summarize(cli.parse_args()),indent=2,sort_keys=True))
