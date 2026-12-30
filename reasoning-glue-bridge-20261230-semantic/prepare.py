"""Paired source questions. The word pairs are controlled senses in this task."""
import random
from pathlib import Path

words = "doctor:physician writer:author lawyer:attorney singer:vocalist teacher:educator farmer:grower barber:hairdresser janitor:caretaker".split()
unseen = "merchant:trader cook:chef driver:motorist actor:thespian".split()
traits = "calm kind brave quiet shy proud smart happy sad eager bold tired".split()
people = "Alan Beth Cara Dave Erin Fred Glen Hana Inez June Karl Liam Mona Neil Opal Paul".split()
fresh = "Alexander Beatrice Cassandra Dominic Emilia Frances Gabriel Helena Isabella Jacob Katherine Lucia Monica Nathan Olivia Peter".split()
sources = "Ada Leo Tom Eve Ivy Max".split()
held = "Mia Roy Ava Jan Gil Zoe".split()
panels = "train name alias synonym reverse novel pronoun chain swap bare".split()

def build(seed, size, panel):
    rng = random.Random(seed)
    train = panel == "train"
    for _ in range(size):
        mode = rng.choice(["name","name","alias","synonym","pronoun","chain"]) if train else panel
        names = rng.sample(people if train else fresh,2)
        speakers = rng.sample(sources if train else held,2)
        tuples = [x.split(":") for x in rng.sample(words,2)]
        if mode=="novel":
            tuples=[x.split(":") for x in rng.sample(unseen,2)]
        titles, equivalents = map(list,zip(*tuples))
        if mode=="reverse":
            titles,equivalents=equivalents,titles
        pronouns = rng.sample(["she","he","they"],2)
        qualities = rng.sample(traits,2)
        order = rng.sample(range(2),2)
        desc = [rng.randrange(2) for i in range(2)]
        tail = [rng.randrange(2) for i in range(2)]
        mark = rng.choice([".", "and", ";"])
        query = speakers if mode in ("name","pronoun") else titles if mode=="alias" else equivalents
        report = speakers
        doc=[]
        for i in order:
            if mode=="pronoun":
                doc += [speakers[i],"uses",pronouns[i],"."]
                report=pronouns
            elif mode in ("chain","swap","bare"):
                doc += ["the",titles[1-i if mode=="swap" else i],"uses",pronouns[i],"."]
                report=pronouns
            else:
                doc += [speakers[i],"is","the",titles[i],"."]
        labels=[]
        for i in range(2):
            body = ([qualities[i],"describes",names[i]] if desc[i] else [names[i],"looks",qualities[i]])
            verb="say" if report[i]=="they" else "says"
            clause = (body + [",",verb,report[i]] if tail[i] else [report[i],verb] + body)
            labels.append((len(doc)+clause.index(names[i]),len(doc)+clause.index(qualities[i])))
            doc += clause
            if i or mode!="bare": doc.append("." if i else mark)
        for i in range(2):
            k=1-i if mode=="swap" else i
            yield "\t".join(map(str,[query[i],*labels[k],*labels[1-k]," ".join(doc)]))

def datasets():
    for panel in panels:
        yield panel, list(build(7510 if panel=="train" else 7511,1536 if panel=="train" else 128,panel))
        if panel!="train":
            yield "confirm_"+panel,list(build(7570,128,panel))

if __name__=="__main__":
    for panel,rows in datasets():
        assert len(rows)==len(set(rows))
        Path(__file__).with_name(panel+".tsv").write_text("\n".join(rows)+"\n")
