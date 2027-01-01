"""Generated controls for the historical reference CLI's case-folded reads."""
import sqlite3
import unittest
from build_reference_db import SCHEMA, CASEFOLD_INDEXES

DETECTIONS = (
    "select d.*,i.image_url,i.image_sha256_from_lfs "
    "from detection_reference d join image_reference i using(image_id) "
    "where lower(class_name)=lower(?)"
)
NAMED_TRAITS = (
    "select * from complete_terminal_trait_summary "
    "where lower(source_trait_name)=lower(?) "
    "order by observed_participants desc limit ?"
)
INDEXES = ("detection_class_folded","detection_class_split_folded","legacy_trait_folded")


class ReferenceIndexes(unittest.TestCase):
    def test_filtered_plans_and_exact_rows(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript(SCHEMA+CASEFOLD_INDEXES)
        db.execute("insert into image_reference values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   ("img","train","image","label","local-reference","0"*64,1,"1"*64,3,
                    "generated","generated",None,None,0))
        for label,split,name in (("c","test","Akali"),("b","train","Other"),("a","train","AKALI")):
            db.execute("insert into detection_reference values (?,?,?,?,?,?,?,?,?,?,?,?)",
                       (label,"img",split,0,name,.5,.5,.2,.2,1,"generated",None))
        db.execute("insert into legacy_match_group values (?,?,?,?,?,?,?,?)",
                   ("g",1,8,None,None,None,"complete_8_distinct_valid_placements","terminal_only"))
        for i in range(3):
            p=f"p{i}"
            db.execute("insert into legacy_participant values (?,?,?,?,?,?,?,?,?)",
                       (p,"g",i+1,i+1,"source",None,"terminal_only",None,None))
            db.execute("insert into legacy_trait values (?,?,?,?,?,?,?,?)",
                       (p,"g",0,"Tempo" if i<2 else "TEMPO",1,1,"source","terminal_only"))
        control=[
            (DETECTIONS+" order by d.label_id limit ?",("akali",30),INDEXES[0]),
            (DETECTIONS+" and d.source_split=? order by d.label_id limit ?",("AKALI","train",30),INDEXES[1]),
            (NAMED_TRAITS,("tempo",30),INDEXES[2]),
        ]
        results=[]
        for sql,params,index in control:
            plan=db.execute("explain query plan "+sql,params).fetchall()
            self.assertTrue(any("SEARCH" in row[-1] and index in row[-1] for row in plan),plan)
            results.append(db.execute(sql,params).fetchall())
        self.assertEqual([r[0] for r in results[0]],["a","c"])
        self.assertEqual([r[0] for r in results[1]],["a"])
        self.assertEqual([r[:3] for r in results[2]],[("Tempo",2,2),("TEMPO",1,1)])
        for index in INDEXES:db.execute("drop index "+index)
        self.assertEqual(results,[db.execute(sql,args).fetchall() for sql,args,_ in control])


if __name__=="__main__":
    unittest.main()
