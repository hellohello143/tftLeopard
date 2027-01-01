"""Verify emitted board position and Atlas content against an expected receipt."""
import re
from content_binding import bind_content
from still_store import read_db

def verify_bound_content(doc,atlas,expected_receipt):
    """Return true only for the originally committed linked pair, never rebind it."""
    r=expected_receipt
    if (type(r) is not dict or set(r)!={"schema","release_id","payload_sha256"}
        or r["schema"]!="tft-position-content-binding/1"
        or type(r["payload_sha256"]) is not str
        or re.fullmatch("[0-9a-f]{64}",r["payload_sha256"]) is None
        or r["release_id"]!="release_"+r["payload_sha256"][:24]):
        raise ValueError("invalid expected content receipt")
    try:
        p,a,recomputed=bind_content(doc,atlas)
        if recomputed!=r or p!=doc or a!=atlas:
            raise ValueError("content receipt or linked release ID mismatch")
    except (KeyError,TypeError,AttributeError,OverflowError,RecursionError) as e:
        raise ValueError("invalid bound position or Atlas schema") from e
    return True

def verify_bound_sqlite(doc,atlas_path,expected_receipt,*,private_local=False):
    """Reconstruct a sealed Atlas then verify the complete stored pair."""
    if type(private_local) is not bool:
        raise ValueError("private_local must be explicit boolean")
    return verify_bound_content(doc,read_db(atlas_path,private=private_local),expected_receipt)
