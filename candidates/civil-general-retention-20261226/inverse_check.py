"""Independent template-aware answer extraction/calculation on actual rendered prompts.
Not an independent human judgment or a general natural-language parser.
"""
import re
from build import norm
def answer(row):
    g,l=row["group_id"],row["language"];u=l=="uk";s=row["prompt"].split("\n")[0]
    n=list(map(int,re.findall(r"\d+",s)))
    if g=="seed-packets":return str(n[0]*n[1]-9)
    if g=="market-baskets":return str(n[0]*n[1]+n[2] if u else 5*n[0]+n[1])
    if g=="ribbon-pieces":return str((n[0]-n[1])//n[2])
    if g=="paint-jars":return str(3*n[0]-n[1] if u else n[0]*n[1]-n[2])
    if g=="notebook-sheets":return str((n[0]-n[1])//n[2])
    if g=="fruit-trays":return str(n[0]*n[1]-n[2])
    if g in ("tea-break","walk-library","parcel-collection","cake-cooling"):
        h,m,*minutes=n
        # Only the two duration numerals; no distractor contains a number.
        t=h*60+m+sum(minutes);return f"{t//60:02}:{t%60:02}"
    if g=="class-calendar":
        match=re.search(r"на (два|три) дні пізніше" if u else r"moved (two|three) days later",s)
        two=match[1] in ("два","two");return ("п'ятниця" if two else "субота") if u else ("Friday" if two else "Saturday")
    if g=="choir-interval":
        match=re.search(r"через (два|три) дні" if u else r"scheduled (two|three) days later",s)
        two=match[1] in ("два","two");return ("четвер" if two else "п'ятниця") if u else ("Thursday" if two else "Friday")
    if g=="soil-balance":return str(n[0]-n[1])
    if g=="paper-absorption":return ("Б" if n[1]>n[0] else "А") if u else ("B" if n[1]>n[0] else "A")
    if g=="thermometer-room":return ("зросла" if n[1]>n[0] else "знизилася") if u else ("increased" if n[1]>n[0] else "decreased")
    if g=="plant-light":return ("світло" if n[0]>n[1] else "затінок") if u else ("light" if n[0]>n[1] else "shade")
    if g=="dissolved-salt":return ("М" if n[2]>n[1] else "Л") if u else ("M" if n[2]>n[1] else "L")
    if g=="pendulum-count":return ("Р" if n[1]>n[0] else "К") if u else ("P" if n[1]>n[0] else "K")
    # These branches extract the requested entity from the relevant syntactic relation
    # or exception, rather than using world metadata or the annotated alias.
    patterns={
        "drawer-key":(r"а (\w+) — великий",r"large one to (\w+)"),
        "route-map":(r"карту — (\w+)",r"map to (\w+)"),
        "green-folder":(r"у синю — ([^.]+)",r"and (.*?) in the blue one"),
        "borrowed-book":(r"атлас (\w+),",r"own atlas to (\w+)"),
        "shelf-label":(r"на другій — ([^.]+)",r"and (.*?) was on the second"),
        "ticket-exchange":(r"музею призначила (\w+),",r"museum ticket was for (\w+),"),
        "quiet-request":(r"Не могли б ви (.*?)\?",r"Could you (.*?)\?"),
        "meeting-exception":(r"крім (\w+)",r"except (\w+)"),
        "borrow-not":(r"а позичила (\w+)",r"; I borrowed (the \w+)"),
        "shipment-passive":(r"передано (\w+) реставраторці",r"conservator by the (\w+)"),
        "all-but-one":(r"окрім (\w+)",r"except the (\w+) one")
    }
    if g=="cupboard-quantifier":
        notall="Не всі чашки" in s if u else "Not all of the cups" in s
        return ("так" if notall else "ні") if u else ("yes" if notall else "no")
    a=re.search(patterns[g][0 if u else 1],s)[1]
    # Cases whose question asks for a nominative/colour rather than the quoted form.
    return {"зеленої":"зелена","червоної":"червона"}.get(a,a)
def check(rows):
    for r in rows:
        a=answer(r)
        if norm(a) not in {norm(v) for v in r["accepted"]}:raise ValueError((r["id"],a,r["accepted"]))
    return len(rows)
