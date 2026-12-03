# final3m (3 Dec 2026): colour expansion retrained with Sprite Tagger data

Same pipeline, held-out split and Abdul-frame split as final3l (see ../training_final3l/README.md). New: a 63-d per-pixel block from the Sprite Tagger at main 6e3a2852 (`tagfeat.py`): sub-zone part one-hot (parts incl. stick_shaft/stick_blade), part confidence, skeleton reprojection error, distance to each part, and Abdul's direction and orientation tags. Abdul's newly merged tags (PR #268) are in the training data and the features.
- Stripe/yoke/waist parts are NOT used as features: the Genesis stripe parts were learned from PC-linked frames, so using them would leak held-out PC labels.
- Joint positions are not used. The skeleton error of stick parts is zeroed (stick joints are being fixed in GEO-45).
- 93G exclusive frames use the 93G sub-zone file (no PC labels involved).
Results: see ../samples_round2 and the PR description.
