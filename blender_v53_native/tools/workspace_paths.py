"""Resolve legacy project paths without rewriting historical provenance or native sources."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
LEGACY_ROOT = 'D:/Gitlab/po-doc/PJ_trumph_project'

def resolve_project_path(value, require_exists=True):
    value = str(value).replace('\\', '/')
    prefixes = (LEGACY_ROOT, ROOT.as_posix())
    for prefix in prefixes:
        if value.casefold() == prefix.casefold() or value.casefold().startswith(prefix.casefold() + '/'):
            value = value[len(prefix):].lstrip('/')
            break
    target = (ROOT / value).resolve()
    if not target.is_relative_to(ROOT):
        raise ValueError('Path outside project: ' + str(target))
    if require_exists and not target.exists():
        raise FileNotFoundError(target)
    return target
