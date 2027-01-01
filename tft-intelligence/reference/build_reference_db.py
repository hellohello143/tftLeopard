#!/usr/bin/env python3
"""Build a small indexed analytical SQLite reference database, separate from the timeline DB."""
import argparse, json, pathlib, sqlite3, tempfile, os
ROOT=pathlib.Path(__file__).resolve().parent
SCHEMA="""
PRAGMA foreign_keys=ON;
CREATE TABLE image_reference(image_id TEXT PRIMARY KEY,source_split TEXT NOT NULL,source_image_path TEXT NOT NULL,source_label_path TEXT NOT NULL,image_url TEXT NOT NULL,image_sha256_from_lfs TEXT NOT NULL,image_bytes_from_lfs INTEGER NOT NULL,label_sha256 TEXT NOT NULL,annotation_count INTEGER NOT NULL,source_revision TEXT NOT NULL,source_license TEXT NOT NULL,game_patch TEXT,match_id TEXT,asset_downloaded INTEGER NOT NULL CHECK(asset_downloaded=0));
CREATE TABLE detection_reference(label_id TEXT PRIMARY KEY,image_id TEXT NOT NULL REFERENCES image_reference,source_split TEXT NOT NULL,class_id INTEGER NOT NULL,class_name TEXT NOT NULL,cx REAL NOT NULL,cy REAL NOT NULL,width REAL NOT NULL,height REAL NOT NULL,source_line INTEGER NOT NULL,annotation_type TEXT NOT NULL,patch TEXT);
CREATE INDEX detection_class_idx ON detection_reference(class_name,source_split);
CREATE INDEX detection_image_idx ON detection_reference(image_id);
CREATE TABLE legacy_match_group(match_group TEXT PRIMARY KEY,source_match_rows INTEGER NOT NULL,observed_participants INTEGER NOT NULL,source_api_data_version TEXT,patch TEXT,"set" TEXT,source_status TEXT NOT NULL,scope TEXT NOT NULL CHECK(scope='terminal_only'));
CREATE TABLE legacy_participant(participant_id TEXT PRIMARY KEY,match_group TEXT NOT NULL REFERENCES legacy_match_group,placement INTEGER CHECK(placement BETWEEN 1 AND 8 OR placement IS NULL),source_placement INTEGER,placement_quality TEXT NOT NULL,source_participant_data_version TEXT,scope TEXT NOT NULL CHECK(scope='terminal_only'),"set" TEXT,patch TEXT);
CREATE INDEX legacy_group_placement_idx ON legacy_participant(match_group,placement);
CREATE TABLE legacy_trait(participant_id TEXT NOT NULL REFERENCES legacy_participant,match_group TEXT NOT NULL REFERENCES legacy_match_group,source_slot INTEGER NOT NULL,source_trait_name TEXT NOT NULL,source_trait_n_raw,source_trait_n_integer INTEGER,trait_semantics TEXT NOT NULL,scope TEXT NOT NULL CHECK(scope='terminal_only'),PRIMARY KEY(participant_id,source_slot));
CREATE INDEX legacy_trait_name_idx ON legacy_trait(source_trait_name,source_trait_n_integer);
CREATE TABLE corpus_metadata(corpus_name TEXT PRIMARY KEY,metadata_json TEXT NOT NULL CHECK(json_valid(metadata_json)));
CREATE VIEW complete_terminal_trait_summary AS SELECT t.source_trait_name,COUNT(*) AS value_rows,COUNT(DISTINCT t.participant_id) AS observed_participants,AVG(p.placement) AS mean_placement_descriptive_only FROM legacy_trait AS t JOIN legacy_participant p USING(participant_id) JOIN legacy_match_group m ON m.match_group=p.match_group WHERE m.source_status='complete_8_distinct_valid_placements' GROUP BY t.source_trait_name;
"""
CASEFOLD_INDEXES="""
CREATE INDEX detection_class_folded ON detection_reference(lower(class_name),label_id);
CREATE INDEX detection_class_split_folded ON detection_reference(lower(class_name),source_split,label_id);
CREATE INDEX legacy_trait_folded ON legacy_trait(lower(source_trait_name),source_trait_name,participant_id);
"""
def load(db,table,file):
 # The builder holds a fixed schema during import; prepare one statement per table.
 columns=tuple(r[1] for r in db.execute("pragma table_info("+table+")"))
 actual=set(columns)
 cols=",".join('"'+k+'"' for k in columns);q=",".join("?" for _ in columns)
 def rows():
  with file.open() as f:
   for n,line in enumerate(f,1):
    rec=json.loads(line)
    if type(rec) is not dict or rec.keys()!=actual: raise ValueError(f"{file}:{n}: column mismatch")
    yield tuple(rec[k] for k in columns)
 # sqlite3 consumes this iterator in file order, without collecting the JSONL.
 db.executemany(f"INSERT INTO {table}({cols}) VALUES({q})",rows())
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--out",type=pathlib.Path,default=ROOT/"reference.sqlite");ap.add_argument("--casefold-indexes",action="store_true",help="Opt in to extra case-folded query indexes on a new output database");a=ap.parse_args()
 if a.casefold_indexes and os.path.lexists(a.out):ap.error("choose a new output for --casefold-indexes")
 a.out.parent.mkdir(parents=True,exist_ok=True)
 fd,p=tempfile.mkstemp(suffix=".sqlite",dir=a.out.parent);os.close(fd)
 try:
  with sqlite3.connect(p) as db:
   db.executescript(SCHEMA+(CASEFOLD_INDEXES if a.casefold_indexes else ""))
   sources={"image_reference":"rf100/images.jsonl","detection_reference":"rf100/boxes.jsonl","legacy_match_group":"legacy_matches/match_groups.jsonl","legacy_participant":"legacy_matches/participant_outcomes.jsonl","legacy_trait":"legacy_matches/trait_values.jsonl"}
   for table,f in sources.items():load(db,table,ROOT/f)
   for corpus in ("rf100","legacy_matches"):
    db.execute("insert into corpus_metadata values(?,?)",(corpus,(ROOT/corpus/"stats.json").read_text()))
   assert db.execute("pragma integrity_check").fetchone()==("ok",)
   assert db.execute("pragma foreign_key_check").fetchall()==[]
   assert db.execute("select count(*) from detection_reference d join image_reference i using(image_id) where d.source_split!=i.source_split").fetchone()==(0,)
   assert db.execute("select count(*) from image_reference i where i.annotation_count!=(select count(*) from detection_reference d where d.image_id=i.image_id)").fetchone()==(0,)
   assert db.execute("select count(*) from legacy_trait t join legacy_participant p using(participant_id) where t.match_group!=p.match_group").fetchone()==(0,)
   assert db.execute("select count(*) from legacy_match_group m where m.observed_participants!=(select count(*) from legacy_participant p where p.match_group=m.match_group)").fetchone()==(0,)
   print(json.dumps({t:db.execute(f"select count(*) from {t}").fetchone()[0] for t in sources},indent=2))
  if a.casefold_indexes:os.link(p,a.out)
  else:os.replace(p,a.out)
 finally:
  if os.path.exists(p):os.unlink(p)
if __name__=="__main__":main()
