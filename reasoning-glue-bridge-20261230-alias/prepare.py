"""Input glue. Resolve an occupational alias before pairing person and trait."""
import random
from pathlib import Path

jobs = "poet doctor singer driver baker cook teacher pilot dancer nurse judge writer".split()
testjobs = "farmer engineer dentist lawyer painter author actor barber librarian editor tailor artist".split()
traits = "calm kind brave quiet shy proud smart happy sad eager bold tired".split()
people = "Alan Beth Cara Dave Erin Fred Glen Hana Inez June Karl Liam Mona Neil Opal Paul".split()
fresh = "Alexander Beatrice Cassandra Dominic Emilia Frances Gabriel Helena Isabella Jacob Katherine Lucia Monica Nathan Olivia Peter".split()
sources = "Ada Leo Tom Eve Ivy Max".split()
held = "Mia Roy Ava Jan Gil Zoe".split()

def build(seed, size, panel):
    rng = random.Random(seed)
    for _ in range(size):
        names = rng.sample(people if panel in ("train","known") else fresh,2)
        speakers = rng.sample(sources if panel in ("train","known") else held,2)
        titles = rng.sample(jobs if panel in ("train","known") else testjobs,2)
        qualities = rng.sample(traits,2)
        order = rng.sample(range(2),2)
        flips = [rng.randrange(2) for i in range(2)]
        desc = [rng.randrange(2) for i in range(2)]
        tail = [rng.randrange(2) for i in range(2)]
        mark = rng.choice([".", "and", ";"])
        direct = rng.random() < .25 if panel=="train" else panel=="direct"
        if panel=="period": mark="."
        if panel=="comma": mark=","
        if panel=="blank": mark=""
        if panel=="swap": titles.reverse()
        doc=[]
        for i in order:
            role = ["the",titles[i]]
            if panel=="gap": role=["the","local","community",titles[i]]
            doc.extend((role+["is",speakers[i]] if flips[i] else [speakers[i],"is"]+role)+["."])
        labels=[]
        for i in range(2):
            body = ([qualities[i],"describes",names[i]] if desc[i] else [names[i],"looks",qualities[i]])
            clause = (body + [",","says",speakers[i]] if tail[i] else [speakers[i],"says"] + body)
            labels.append((len(doc)+clause.index(names[i]),len(doc)+clause.index(qualities[i])))
            doc += clause
            if mark or i: doc.append(mark if i==0 else ".")
        for i in range(2):
            k=1-i if panel=="swap" else i
            yield "\t".join(map(str,[(speakers if direct else titles)[k],*labels[k],*labels[1-k]," ".join(doc)]))

def panels():
    for tag in "train known direct alias swap period comma blank gap".split():
        yield tag,list(build(1530 if tag=="train" else 1531,1024 if tag=="train" else 192,tag))

if __name__=="__main__":
    for tag,rows in panels():
        assert len(set(rows))==len(rows)
        Path(__file__).with_name(tag+".tsv").write_text("\n".join(rows)+"\n")
