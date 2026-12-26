"""Template-aware independent finite truth-table audit on actual rendered records."""
from build import LABELS
# Explicit sets of satisfying complete assignments, independently specified.
TRUE={"and_or":{"101","110","111"},
      "or_and":{"011","100","101","110","111"},
      "exception":{"010","100","110"},
      "override":{"001","011","100","101","111"},
      "exactly_one":{"001","010","100"},
      "at_least_two":{"011","101","110","111"},
      "all_or_none":{"000","111"},
      "switch":{"001","011","110","111"}}
def independent(op,record):
    match=[f"{k:03b}" for k in range(8) if all(a=="?" or a==b for a,b in zip(record,f"{k:03b}"))]
    assert match
    n=sum(x in TRUE[op] for x in match)
    return "Y" if n==len(match) else "N" if n==0 else "U"
def inverse(row,stories):
    s=stories[row["group_id"]];lang=row["language"];v=s["texts"][lang]
    lines=row["prompt"].split("\n")
    if len(lines)!=7 or lines[0]!=v["rule"] or lines[5] not in v["decoys"]:
        raise ValueError("unexpected rendered context")
    # Map exact status phrases separately from the builder. Ignore metadata world/gold/order.
    words={"en":{"confirmed":"1","ruled out":"0","not established":"?"},
           "uk":{"підтверджено":"1","спростовано":"0","не встановлено":"?"}}[lang]
    values={}
    for line in lines[2:5]:
        if s["split"]=="dev":
            if not line.endswith("."):raise ValueError("fact punctuation")
            prop,stat=line[:-1].rsplit(" — ",1)
        else:
            if not line.endswith("."):raise ValueError("fact punctuation")
            stat,prop=line[:-1].split(": ",1)
        i=v["props"].index(prop)
        if i in values or stat.casefold() not in words:raise ValueError("duplicate or invalid fact")
        values[i]=words[stat.casefold()]
    return LABELS[lang][independent(s["operation"],"".join(values[i] for i in range(3)))]
