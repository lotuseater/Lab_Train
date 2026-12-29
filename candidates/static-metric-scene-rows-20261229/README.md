# Static metric scene rows

Board 9184. Geometry is generated from the Lab's rotation, midpoint and circumcircle task families. Every pair has identical questions and x/y order of all three labels, with opposite Euclidean-distance answers. The grouping key is pair_id. Use scene files with the oracle reader, words files with the reader disabled, and scene files with the reader disabled for the no-evidence control. For a matched counterfactual use the other variant from the same pair. Keep both variants together for inference summaries, splits and bootstrap units.

These rows test reading supplied static layouts. They share a wording template and do not evaluate learning to construct the layout. The held set uses a different probe and the unseen geometry generator mode. The generator, exact input pin, hashes, and validation results are in manifest.json. Synthetic Lab material; no external assets.
