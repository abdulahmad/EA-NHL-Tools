"""Loads Sprite-Tagger/scripts/tags_final.py by file path as TF. A plain sys.path insert would shadow this pipeline's own `common` module
(Sprite-Tagger/scripts/common.py has the same name). Search order: $TAGS_FINAL_SCRIPTS, the repo next to this folder, the box clone."""
import os,importlib.util
def _find():
  here=os.path.dirname(os.path.abspath(__file__))
  for p in (os.environ.get('TAGS_FINAL_SCRIPTS'), os.path.join(here,'..','..','Sprite-Tagger','scripts'), '/workspace/pc-sprite-gaps/tools/Sprite-Tagger/scripts'):
    if p and os.path.exists(os.path.join(p,'tags_final.py')): return os.path.join(p,'tags_final.py')
  raise ImportError('tags_final.py not found; set TAGS_FINAL_SCRIPTS')
_spec=importlib.util.spec_from_file_location('tags_final',_find()); TF=importlib.util.module_from_spec(_spec); _spec.loader.exec_module(TF)
