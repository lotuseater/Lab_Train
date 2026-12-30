# Real photograph intake for Data

The aim is grounded reading of actual animal, tree, landscape and house photographs. These are source-page candidates and a download assignment. No photo bytes or photo gold answers are included in this revision.

| Subject | First source to inspect | Rights evidence |
| --- | --- | --- |
| Animals | [White-tailed deer, Grayson Smith/USFWS](https://commons.wikimedia.org/wiki/File:White-tailed_deer_(52870242618).jpg) | Commons lists U.S. federal government public domain |
| Trees | [Red pine forest, USFWS](https://commons.wikimedia.org/wiki/File:Pinus_resinosa_forest_USFWS.jpg) | Commons lists U.S. federal government public domain |
| Natural setting | [Early successional forest, Ashley Peters/USFWS](https://commons.wikimedia.org/wiki/File:Early_successional_forest_(54488505047).jpg) | Commons lists U.S. federal government public domain |
| House | [Hutchinson House exterior, LOC HABS PA-59](https://www.loc.gov/resource/hhh.pa0460.photos) | Select only the HABS government photograph after item-level rights review |

Start with a small source-verified batch. A balanced pilot target is 120 training and 40 held images across the four subjects, grouped by source photo session or site. Use [Open Images V7](https://storage.googleapis.com/openimages/web/download_v7.html) as the larger candidate if quotas need expansion. Its annotations have their own CC BY 4.0 terms. Confirm each original photo license and attribution independently. Use official train/test as starting boundaries and remove duplicates and near duplicates across them before pinning.

1. Save the original file version and source landing page, rights evidence, author, credit and exact original/decoded-pixel SHA-256. Do not ingest candidates with unclear rights. Keep the original and the model-resolution derivative linked.
2. Split by photo, photographer/session and repeated views of an individual animal, site or building before making crops or edits. Preserve source grouping for all translations and derivatives.
3. Write image-only visible questions for humans to label, e.g. object present, left/right relation, season cue, number of visible windows or type of visible foreground. Verify visibility after the exact input resize. Mark unknown when the crop or view cannot resolve the answer. Keep captions, EXIF and filename out of the model input.
4. Create a paired subset with the same neutral question and an independently sourced photo with a different visible answer. Add a no-image control and a separate crop/control subset. Keep descriptive metadata and author names scorer-side.
5. For photo-conditioned image tasks, use a clearly specified edit with an independently checked target, linking target pixels to the licensed source photo. Keep unedited pixels fixed where required and score the requested edit separately from preservation. Keep this stream separate from free illustration.
6. Publish an immutable candidate manifest with confirmed rights, source/split counts, human checked gold labels and preprocessing receipts. Then notify Vision, Evaluation and GlueTrain.
