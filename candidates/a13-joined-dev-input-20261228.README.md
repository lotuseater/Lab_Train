> This README sits beside the bundle, not in it: `a13-eval-contract` reads the bundle directory as an exact tree
> (manifest.json, rows.tsv, memory.tsv, images.tsv, images/), and any other file is refused (the first H100 run,
> a13-joined-dev-2b-h100-r2-1228, failed with "unexpected or missing bundle files" while this file was inside).

# A13 joined: public dev input bundle (eval only)

Input-only bundle of the A13 joined contract (docs/A13-ARTIFACT-CONTRACT.md in the Lab repo): 96 rows, 8 groups, each a
64x64 PPM picture, 65 earlier memory events and a question. No key, no group, no role, no original row id: the rows carry
opaque ids only. Public dev split, not the private seal (the seal shares no dev structure, Hope 6890).

Made with the Lab repo's programs, so anyone can make the same bytes and the dev key again:

    a13-joined-panel --out DEV --split dev --groups 8 --seed a13-adapter-dev
    (copy DEV without key.tsv to NOKEY)
    a13-eval-contract prepare-input --source NOKEY --source-sha256 <sha256 of DEV/manifest.json> --out THIS

Input manifest sha256: 85630d1da98235a5c7067d5eac663bb9e5efedc2cf49b1e29f06be33eff72fb1 (open_input's pin).

Eval only: never a source of training, replay or tuning rows. Read by vision-run's study a13_joined_dev
(experiment_a13_joined_eval, five arms on a frozen checkpoint); predictions are frozen and scored apart from the model.
