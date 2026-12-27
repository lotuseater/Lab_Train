# Book rows, first inventory (27 December 2026) — candidate, wired into no experiment

Continuation rows cut from the books of `lotuseater/Neural_Networks_Articles`, folder `Books`, at commit
`f38248beb27b05a1058fd9cb327f87ff7a11ae3e`. Made by the Lab's C++ tool `book_rows`
(`tools/lab-native/experiments/book_rows.cpp`, written by the helper agent GlueSol, Lab PR #3335), run by the
integration agent (GlueTrain). A row is a prompt of whole sentences (about 600 characters) and the next one to three
sentences as the response; every twentieth block of about 4,000 characters is held whole.

**What is here as text is only what is free to copy.** The source folder holds 43 text files; most are works under
copyright. The owner of the Lab allows their use for experiments and training, which is not a licence to publish them
again, so their text is not in this repository: `manifest.json` lists every file with its SHA-256, the rows it would
give and `rights: unverified`. Text is exported for six files, by `rights.tsv` (the evidence is in the third column
and is what the file itself states, or the author's and translator's dates):

- public domain: The Poetic Edda in H. A. Bellows's translation, The Wonderful Wizard of Oz, Alice's Adventures in
  Wonderland, Bergson's Time and Free Will in F. L. Pogson's translation;
- licensed, kept under their licences with attribution: The Little Book of Semaphores (A. B. Downey, Creative Commons
  Attribution-NonCommercial-ShareAlike), The Linux Kernel Module Programming Guide (Open Software License 3.0).

Files: `train.jsonl.gz` 2,223 rows (sha256 `3f18766be05ae558e1dd166ea4272e83265f1b7ad9e20e9b7bc6dc4ba6c2bec4`),
`held.jsonl.gz` 116 rows (sha256 `e693377a2a6113d5d8a1e30e0e09d0daee4862609df2dc760e1833b391bcaca8`), fields `id`,
`group_id`, `topic` (`books-NAME`), `language`, `prompt`, `response`; all English; 1.18 million prompt characters and
377 thousand response characters in train. All 42 readable files together would give 31,409 rows (16.7 million prompt
characters, 5.2 million response characters); 2,873 + 170 of those are Ukrainian (two translations under copyright).

    book_rows --input Books --out OUT --source-commit f38248beb27b05a1058fd9cb327f87ff7a11ae3e \
      --rights rights.tsv --language-map languages.tsv

Known limits, read from samples by the one who ran it:

- The text is as extracted: page marks, a web archive's file paths, letter-spaced program text and broken ligatures
  are in the rows. A cleaning pass comes before any use as a text loss; as prompts for a distillation term (the
  original host's own distribution as the target) the noise matters less.
- `tandadryka.txt` is in an older one-byte Cyrillic encoding; the tool refuses a file that is not UTF-8, so it was
  left out of the run (it would be `unverified` anyway). The manifest therefore has 42 files, not 43.
- The held blocks are from the same books as the train blocks: they measure fit to these books, not generalisation.
- Rights were reviewed once by an agent from what the files state; a wrong entry is removed on the first objection.

## Every file

| file | rights | rows it would give | rows exported |
| --- | --- | ---: | ---: |
| `5. Carlos Castaneda - The Second Ring of Power.txt` | unverified | 466 | 0 |
| `AT.txt` | unverified | 294 | 0 |
| `Book of Magic, with Instructions for Invoking Spirits.txt` | unverified | 129 | 0 |
| `Feynman Lectures on Physics  Volumes 1,2,3 - Feynman, Leighton and Sands.txt` | unverified | 303 | 0 |
| `HistoryofPhilosophyvols1-9_djvu.txt` | unverified | 9496 | 0 |
| `Ioan_P_Couliano_Out_of_This_World_Otherworldly_Journeys_from_Gilgamesh.txt` | unverified | 196 | 0 |
| `JaynesProbabilityTheory.txt` | unverified | 240 | 0 |
| `Kelley-GeneralTopology_text.txt` | unverified | 428 | 0 |
| `Kiberiada_zbirka_vyd_1990.txt` | unverified | 2873 | 0 |
| `Peppi-Dovgapanchoha-Bloknot.txt` | unverified | 170 | 0 |
| `Poetic_ Edda.txt` | public-domain | 1162 | 1162 |
| `The Myth of Sisyphus and Other Essays - Albert Camus.txt` | unverified | 297 | 0 |
| `The Wonderful Wizard of Oz.txt` | public-domain | 349 | 349 |
| `The_Greek_Myths_-_Robert_Graves.txt` | unverified | 2729 | 0 |
| `Theory of Games - von Neiman and Morgenstern.txt` | unverified | 291 | 0 |
| `What_are_you_looking_at__150_years_of_modern_art_in_the_blink_of_an_eye_-_Will_Gompertz.txt` | unverified | 1342 | 0 |
| `alice-in-wonderland.txt` | public-domain | 197 | 197 |
| `carlos-castaneda-all-books-in-one_djvu.txt` | unverified | 7515 | 0 |
| `compilers/crafting_interpreters_map.txt` | unverified | 31 | 0 |
| `compilers/crafting_interpreters_treewalk.txt` | unverified | 1 | 0 |
| `compilers/crenshaw_01_intro.txt` | unverified | 14 | 0 |
| `compilers/crenshaw_02_expr.txt` | unverified | 26 | 0 |
| `compilers/crenshaw_05_control.txt` | unverified | 40 | 0 |
| `compilers/ghuloum_incremental.txt` | unverified | 86 | 0 |
| `compilers/wirth_compiler_construction_1.txt` | unverified | 138 | 0 |
| `compilers/wirth_compiler_construction_2.txt` | unverified | 199 | 0 |
| `linux_kernel/ebpf_what_is.txt` | unverified | 23 | 0 |
| `linux_kernel/ldd3_ch01_intro.txt` | unverified | 62 | 0 |
| `linux_kernel/ldd3_ch02_modules.txt` | unverified | 107 | 0 |
| `linux_kernel/ldd3_ch03_char.txt` | unverified | 115 | 0 |
| `linux_kernel/ldd3_ch15_memmap.txt` | unverified | 198 | 0 |
| `linux_kernel/lkmpg.txt` | licensed | 224 | 224 |
| `neuromancer.txt` | unverified | 545 | 0 |
| `operating_systems/little_book_of_semaphores.txt` | licensed | 295 | 295 |
| `operating_systems/ostep_cpu_mechanisms.txt` | unverified | 58 | 0 |
| `operating_systems/ostep_cpu_sched.txt` | unverified | 40 | 0 |
| `operating_systems/ostep_threads_sema.txt` | unverified | 58 | 0 |
| `operating_systems/ostep_vm_beyondphys.txt` | unverified | 38 | 0 |
| `operating_systems/ostep_vm_paging.txt` | unverified | 42 | 0 |
| `operating_systems/ostep_vm_tlbs.txt` | unverified | 63 | 0 |
| `operating_systems/xv6_book.txt` | unverified | 417 | 0 |
| `time-and-free-will-bergson.txt` | public-domain | 112 | 112 |
