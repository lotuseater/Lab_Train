import itertools
from select_train import select

for facts,rules in itertools.product(('plain','varied'),repeat=2):
    original = select('original',facts,rules)
    rotated = select('rotated',facts,rules)
    assert original[1]=='0' and rotated[1]=='1'
    assert original[2:]==rotated[2:]==f"{int(facts=='varied')}{int(rules=='varied')}"
    assert select('auto',facts,rules)==(rotated if rules=='plain' else original)
