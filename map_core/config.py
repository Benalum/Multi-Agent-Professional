"""Validated run settings; upper ceilings require reviewed code changes."""
import json
from pathlib import Path
DEFAULTS = {"max_calls":7,"max_tokens":256,"timeout_seconds":60,"max_context_chars":12000,"literature_results":10,"curriculum_assignments":10,"document_bytes":20971520,"response_bytes":1048576,"metadata_bytes":2000000,"metadata_timeout_seconds":20,"hybrid_candidates":1,"checkpoint_bytes":104857600}
CEILINGS = {'max_calls':128,'max_tokens':32768,'timeout_seconds':3600,'max_context_chars':2000000,'literature_results':50,'curriculum_assignments':50,'document_bytes':104857600,'response_bytes':16777216,'metadata_bytes':16777216,'metadata_timeout_seconds':300,'hybrid_candidates':50,'checkpoint_bytes':2147483648}

def load_limits(path=None, overrides=None):
    values=dict(DEFAULTS)
    for source in (json.loads(Path(path).read_text()) if path is not None else {},overrides or {}):
        if not isinstance(source,dict): raise ValueError('settings must be an object')
        for key,value in source.items():
            if key not in CEILINGS or type(value) is not int or not 1<=value<=CEILINGS[key]:
                raise ValueError('invalid limit: '+str(key))
            values[key]=value
    return values
