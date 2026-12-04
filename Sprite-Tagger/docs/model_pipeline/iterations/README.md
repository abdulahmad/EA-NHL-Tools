Each round of the 95 PC player model is a folder here.

The name is a version number and a short name, for example `v07-pixel-first-skel`.
Every folder has `models/`, `textures/`, `renders/`, `metrics/` and `config/`.
A file that was never committed is marked `not recorded` in that folder's README.
No historical mesh was invented. The rounds did not commit a new `.glb` or `.obj`.

`config/version.json` names the commit. Check that commit out to see the scripts as they were.
The latest version is also the live output path. See `../CURRENT`.

```
python3 Sprite-Tagger/scripts/pipeline_version.py --list
python3 Sprite-Tagger/scripts/pipeline_version.py --version v08-landmark-skel
```
