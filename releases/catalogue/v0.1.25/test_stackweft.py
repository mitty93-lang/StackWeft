import json,subprocess,sys,unittest
from pathlib import Path
from stackweft import select,validate
from init_catalogue import generate,load_offerings
ROOT=Path(__file__).parent
class Tests(unittest.TestCase):
    def setUp(self):self.d=validate(json.loads((ROOT/"catalogue-v0.1.25.json").read_text()))
    def test_data_reproduction(self):
        self.assertEqual(self.d,generate((ROOT/"seed.txt").read_text(),load_offerings(ROOT)))
    def test_observed_inventory(self):
        self.assertEqual((len({x["domain"] for x in self.d["categories"]}),len(self.d["categories"]),len(self.d["offerings"])),(30,181,556))
        self.assertEqual(len({x["source_url"] for x in self.d["offerings"]}),556)
    def test_retained_initial_offer(self):
        self.assertEqual(self.d["offerings"][0]["id"],"SWO-0001")
        self.assertEqual(self.d["offerings"][0]["provider"],"NVIDIA")
    def test_model_serving_category(self):
        self.assertEqual(select(self.d,"model-serving")[0]["id"],"SW-09-07")
    def test_offering_cli(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--offerings","--search","monai","--format","json"],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)[0]["source_url"],"https://github.com/Project-MONAI/MONAI")
    def test_domain_cli(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--offerings","--domain","inference","--format","csv"],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("ONNX Runtime",r.stdout)
    def test_hybrid_offerings(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--offerings","--category","SW-11-02","--format","json"],capture_output=True,text=True,check=True)
        self.assertEqual({row["name"] for row in json.loads(r.stdout)},{"Qdrant","Elasticsearch","Vespa hybrid search","Haystack hybrid retrieval"})

    def test_unknown_exact_category(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--category","SW-11","--format","json"],capture_output=True,text=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual(r.stdout,"")

    def test_retention(self):
        baseline=json.loads((ROOT/"offerings_seed.json").read_text())
        self.assertEqual(self.d["offerings"][:len(baseline)],baseline)

    def test_retrieval_category_provenance(self):
        rows=self.d["offerings"][24:28]
        self.assertEqual({c for o in rows for c in o["capability_sources"]},{f"SW-11-{i:02d}" for i in range(1,7)})
        for o in rows:
            self.assertEqual(set(o["capability_sources"]),set(o["category_ids"]))

    def test_detect_missing_capability_source(self):
        del self.d["offerings"][24]["capability_sources"]["SW-11-02"]
        with self.assertRaisesRegex(ValueError,"capability citations"):
            validate(self.d)
    def test_accessibility_provenance(self):
        rows=self.d["offerings"][28:35]
        self.assertEqual(len(rows),7)
        self.assertEqual({c for o in rows for c in o["capability_sources"]},{f"SW-28-{i:02d}" for i in range(1,7)})

    def test_source_host_and_category_cli(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--domain","accessibility","--source-host","SUPPORT.APPLE.COM","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual({o["name"] for o in json.loads(r.stdout)},{"Apple Live Captions","Voice Control for Mac","Magnifier Detection Mode"})
        specific=subprocess.run([*cmd,"--category","SW-28-01"],capture_output=True,text=True,check=True)
        self.assertEqual([o["name"] for o in json.loads(specific.stdout)],["Apple Live Captions"])

    def test_host_matches_secondary_citation(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--source-host","news.microsoft.com","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertIn("Seeing AI",{o["name"] for o in json.loads(r.stdout)})

    def test_host_argument_rejects_urls_and_wildcards(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--source-host"]
        for arg in ("https://support.apple.com","*.apple.com","support.apple.com:443"):
            with self.subTest(arg=arg):
                r=subprocess.run([*cmd,arg],capture_output=True,text=True)
                self.assertEqual(r.returncode,2)
                self.assertFalse(r.stdout)

    def test_host_does_not_match_suffix(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--source-host","apple.com","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(r.stdout),[])

    def test_education_covers_six_categories(self):
        rows=self.d["offerings"][35:41]
        self.assertEqual(len(rows),6)
        self.assertEqual({c for o in rows for c in o["capability_sources"]},{f"SW-20-{i:02d}" for i in range(1,7)})

    def test_exact_category_rejects_unrelated_host(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--category","SW-20-01",
             "--source-host","support.khanacademy.org","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(r.stdout),[])

    def test_exact_category_accepts_its_own_host(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--category","SW-20-05",
             "--source-host","support.khanacademy.org","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual([row["name"] for row in json.loads(r.stdout)],["Khanmigo"])

    def test_legacy_offering_uses_primary_host(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--search","monai",
             "--source-host","github.com","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual([row["id"] for row in json.loads(r.stdout)],
                         [o["id"] for o in self.d["offerings"] if o["name"]in {"MONAI","MONAI Deploy App SDK"}])


    def test_malformed_citation_is_rejected(self):
        o=self.d["offerings"][35]
        o["capability_sources"]["SW-20-05"]="https://support.khanacademy.org:65536"
        with self.assertRaisesRegex(ValueError,"capability citations"):
            validate(self.d)

    def test_domain_only_retains_both_education_citations(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--domain","education",
             "--source-host","support.khanacademy.org","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual([o["name"] for o in json.loads(r.stdout)],["Khanmigo"])

    def test_industrial_category_citations(self):
        rows=self.d["offerings"][41:48]
        self.assertEqual(len(rows),7)
        self.assertEqual({c for o in rows for c in o["capability_sources"]},{f"SW-23-{i:02d}" for i in range(1,7)})

    def test_availability_filter_returns_documented_record(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--domain","industrial",
             "--availability","existing_customers_only","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual([row["name"] for row in json.loads(r.stdout)],["Amazon Monitron"])

    def test_unrecorded_is_not_general_availability(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--domain","industrial",
             "--availability","unrecorded","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        rows=json.loads(r.stdout)
        self.assertEqual(len(rows),22)
        self.assertTrue(all("availability" not in o for o in rows))

    def test_availability_rejects_bad_evidence(self):
        for change in ({"source_url":"http://aws.amazon.com"},{"effective_on":"2027-01-01"},
                       {"effective_on":"2024-02-30"},{"state":"unrecorded"},{"state":[]}):
            with self.subTest(change=change):
                d=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())
                d["offerings"][47]["availability"].update(change)
                with self.assertRaises(ValueError):
                    validate(d)

    def test_availability_requires_offering_mode(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--availability","unrecorded"],
                         capture_output=True,text=True)
        self.assertEqual((r.returncode,r.stdout),(2,""))


    def evidence(self, *args):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--format","evidence"]
        return json.loads(subprocess.run(cmd+list(args),capture_output=True,text=True,check=True).stdout)

    def test_creative_evidence(self):
        source=json.loads((ROOT/"creative-sources.json").read_text())
        self.assertEqual(source,self.d["offerings"][48:55])
        records=self.evidence("--domain","creative media")
        self.assertEqual(len(records),23)
        self.assertEqual({x["category_id"] for x in records},{f"SW-19-{i:02d}" for i in range(1,7)})
        self.assertTrue(all(x["source_scope"]=="category" for x in records))
        self.assertEqual({x["source_url"] for x in records},{x["source_url"] for x in source}|{"https://stability.ai/news/introducing-stable-diffusion-3-5","https://deepmind.google/models/veo/","https://github.com/intel/openvino-plugins-ai-audacity","https://elevenlabs.io/music","https://stableaudio.com/","https://www.udio.com/","https://helpx.adobe.com/premiere/desktop/edit-projects/edit-with-generative-ai/add-frames-using-generative-extend.html","https://ideogram.ai/","https://www.descript.com/","https://github.com/Acly/krita-ai-diffusion","https://github.com/black-forest-labs/flux","https://magenta.withgoogle.com/magenta-realtime","https://magenta.tensorflow.org/studio","https://github.com/THUDM/CogVideo","https://github.com/m-bain/whisperX","https://github.com/PixArt-alpha/PixArt-alpha"})

    def test_evidence_uses_exact_matching_category_source(self):
        records=self.evidence("--search","khanmigo","--source-host","support.khanacademy.org")
        self.assertEqual([x["category_id"] for x in records],["SW-20-05"])
        self.assertEqual(self.evidence("--category","SW-20-01","--source-host","support.khanacademy.org"),[])

    def test_evidence_labels_existing_legacy_records(self):
        records=self.evidence("--search","monai")
        self.assertTrue(records)
        self.assertEqual({x["offering"]:x["source_scope"] for x in records},{"MONAI":"offering","MONAI Deploy App SDK":"category"})

    def test_invalid_observation_date_is_rejected(self):
        for val in ("2026-02-30","20261212","2026-12-12\n"):
            with self.subTest(value=val):
                self.d["offerings"][0]["observed_on"]=val
                with self.assertRaises(ValueError):
                    validate(self.d)

    def test_host_cache_avoids_repeated_parsing(self):
        from stackweft import evidence_host,evidence_rows
        ids={x["id"] for x in self.d["categories"]}
        evidence_host.cache_clear()
        try:
            unfiltered=list(evidence_rows(self.d["offerings"],ids))
            selected=list(evidence_rows(self.d["offerings"],ids,"support.khanacademy.org"))
            self.assertEqual([x["category_id"] for x in selected],["SW-20-05"])
            info=evidence_host.cache_info()
            self.assertEqual(info.misses,len({x["source_url"] for x in unfiltered}))
            self.assertLess(info.misses,len(unfiltered))
        finally:
            evidence_host.cache_clear()

    def coverage(self,*args):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--coverage","--format","json"]
        r=subprocess.run(cmd+list(args),capture_output=True,text=True,check=True)
        return json.loads(r.stdout)

    def test_consumer_sources(self):
        records=json.loads((ROOT/"consumer-sources.json").read_text())
        self.assertEqual(records,self.d["offerings"][55:62])
        view=self.coverage("--domain","consumer devices")
        self.assertEqual((view["categories"],view["with_named_offerings"],view["without_named_offerings"]),(6,6,0))
        self.assertEqual(sum(row["named_offerings"] for row in view["rows"]),23)

    def test_missing_only_retains_totals(self):
        a=self.coverage()
        b=self.coverage("--missing-only")
        self.assertEqual({k:v for k,v in a.items() if k!="rows"},{k:v for k,v in b.items() if k!="rows"})
        self.assertEqual(len(b["rows"]),a["without_named_offerings"])
        self.assertTrue(all(not x["named_offerings"] for x in b["rows"]))

    def test_cross_listed_offering_counts_in_each_category(self):
        data=self.coverage("--domain","Retrieval and enterprise knowledge")
        expected={r["id"]:sum(r["id"] in n["category_ids"] for n in self.d["offerings"])
                  for r in data["rows"]}
        self.assertGreater(sum(expected.values()),len(expected))
        self.assertEqual({r["id"]:r["named_offerings"] for r in data["rows"]},expected)

    def test_bad_coverage_combinations(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py")]
        for args in (["--coverage","--offerings"],["--coverage","--format","csv"],
                     ["--missing-only"],["--coverage","--source-host","suno.com"]):
            with self.subTest(args=args):
                r=subprocess.run(cmd+args,capture_output=True,text=True)
                self.assertEqual((r.returncode,r.stdout),(2,""))

    def test_coverage_matches_reference_on_entire_catalogue(self):
        view=self.coverage()
        by_category={r["id"]:sum(r["id"] in entry["category_ids"] for entry in self.d["offerings"])
                     for r in self.d["categories"]}
        self.assertEqual({r["id"]:r["named_offerings"] for r in view["rows"]},by_category)
        self.assertLess(sum(len(r["category_ids"]) for r in self.d["offerings"]),
                        len(self.d["categories"])*len(self.d["offerings"]))

    def matrix(self,*args):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--provider-matrix","--format","json"]
        return json.loads(subprocess.run(cmd+list(args),capture_output=True,text=True,check=True).stdout)

    def test_assurance_sources_and_six_categories(self):
        records=json.loads((ROOT/"assurance-sources.json").read_text())
        self.assertEqual(records,self.d["offerings"][62:69])
        m=self.matrix("--domain","evaluation, verification")
        self.assertEqual((m["categories_selected"],m["provider_count"]),(6,20))
        self.assertEqual({c["id"] for p in m["providers"] for c in p["categories"]},
                         {f"SW-13-{i:02d}" for i in range(1,7)})

    def test_matrix_exact_category_keeps_two_auditors(self):
        r=self.matrix("--category","SW-13-03")
        self.assertEqual([p["provider"] for p in r["providers"]],["BSI","Holistic AI"])

    def test_matrix_distinct_offerings_from_cross_lists(self):
        m=self.matrix()
        expected={(o["provider"],c,o["id"]) for o in self.d["offerings"] for c in o["category_ids"]}
        actual={(x["provider"],c["id"],i) for x in m["providers"] for c in x["categories"] for i in c["offering_ids"]}
        self.assertEqual(actual,expected)
        for i in m["providers"]:
            self.assertEqual(i["distinct_offerings"],len({o for p,c,o in expected if p==i["provider"]}))

    def test_matrix_combination_rejected(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--provider-matrix"]
        for args in (["--coverage"],["--offerings"],["--format","evidence"],["--missing-only"]):
            with self.subTest(args=args):
                r=subprocess.run(cmd+args,capture_output=True,text=True)
                self.assertEqual((r.returncode,r.stdout),(2,""))

    def test_matrix_empty_domain(self):
        a=self.matrix("--domain","zzzzzz")
        self.assertEqual(a,{"categories_selected":0,"provider_count":0,"providers":[]})

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.current=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())
        self.current={**self.current,"version":"0.1.9","offerings":self.current["offerings"][:76]}
        self.before={**self.current,"version":"0.1.8","offerings":self.current["offerings"][:69]}

    def test_first_party_segment(self):
        rows=json.loads((ROOT/"developer-sources.json").read_text())
        self.assertEqual(rows,self.current["offerings"][69:76])
        self.assertEqual({k for row in rows for k in row["category_ids"]},
                         {f"SW-10-0{i}" for i in range(1,7)})

    def test_release_comparison(self):
        from stackweft import snapshot_diff
        r=snapshot_diff(self.before,self.current)
        self.assertEqual(r["offerings"],{"added":[f"SWO-{i:04}" for i in range(70,77)],"removed":[],"changed":[]})
        self.assertEqual(r["coverage"]["first_named"],[f"SW-10-0{i}" for i in range(1,7)])
        self.assertEqual(r["categories"],{"added":[],"removed":[],"changed":[]})

    def test_reverse_comparison(self):
        from stackweft import snapshot_diff
        r=snapshot_diff(self.current,self.before)
        self.assertEqual(r["coverage"]["last_named_removed"],[f"SW-10-0{i}" for i in range(1,7)])

    def test_order_independence(self):
        from stackweft import snapshot_diff
        rows=[{**o,"category_ids":list(reversed(o["category_ids"]))} for o in reversed(self.current["offerings"])]
        cats=[{**c,"domain_references":list(reversed(c["domain_references"]))} for c in reversed(self.current["categories"])]
        r=snapshot_diff(self.current,{**self.current,"offerings":rows,"categories":cats})
        self.assertEqual(r["offerings"]["changed"],[])
        self.assertEqual(r["categories"]["changed"],[])

    def test_source_and_evidence_edits(self):
        from stackweft import snapshot_diff
        recent=self.current["offerings"][-1]
        changed={**recent,"source_url":"https://learn.microsoft.com/en-us/agent-framework/overview"}
        sources={**self.current["sources"]}
        k=next(iter(sources))
        sources.pop(k)
        r=snapshot_diff(self.current,{**self.current,"offerings":self.current["offerings"][:-1]+[changed],"sources":sources})
        self.assertEqual(r["offerings"]["changed"],[{"id":recent["id"],"fields":["source_url"]}])
        self.assertEqual(r["sources"]["removed"],[k])

    def test_cli_and_invalid_versions(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"old.json"
            p.write_text(json.dumps(self.before),encoding="utf-8")
            cmd=[sys.executable,str(ROOT/"stackweft.py"),"--against",str(p)]
            output=json.loads(subprocess.check_output(cmd))
            self.assertEqual(output["coverage"]["first_named"],118)
            self.assertEqual(subprocess.run(cmd+["--domain","Developer"],capture_output=True).returncode,2)
            p.write_text(json.dumps({**self.before,"version":None}),encoding="utf-8")
            r=subprocess.run(cmd,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertIn(b"major.minor.patch",r.stderr)

class DomainCoverageTests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())

    def test_release_covers_every_domain_and_type(self):
        t=json.loads((ROOT/"cross-domain-sources.json").read_text())
        cats={c["id"]:c for c in self.d["categories"]}
        self.assertEqual(t,self.d["offerings"][76:106])
        self.assertEqual({cats[x["category_ids"][0]]["domain"] for x in t},{c["domain"] for c in cats.values()})
        self.assertEqual({cats[x["category_ids"][0]]["type"] for x in t},{"product","tool","service","resource"})

    def test_domain_counts_match_reference(self):
        from stackweft import domain_coverage
        rows=domain_coverage(self.d["categories"],self.d["offerings"])
        for row in rows:
            eligible={c["id"] for c in self.d["categories"] if c["domain"]==row["domain"]}
            actual={o["id"] for o in self.d["offerings"] if eligible.intersection(o["category_ids"])}
            covered={x for o in self.d["offerings"] for x in o["category_ids"] if x in eligible}
            self.assertEqual((row["distinct_offerings"],row["covered"],row["missing_category_ids"]),
                             (len(actual),len(covered),sorted(eligible-covered)))
        self.assertEqual(len(rows),30)
        self.assertTrue(all(row["distinct_offerings"] for row in rows))

    def test_real_cli_domain_selection(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--domain-coverage","--domain","Compute and silicon"]
        a=json.loads(subprocess.check_output(cmd+["--format","json"]))
        self.assertEqual(len(a),1)
        self.assertEqual(a[0]["missing_category_ids"],[])
        self.assertEqual(subprocess.run(cmd+["--format","csv"],capture_output=True).returncode,2)

class SourceIndexTests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())

    def test_release_tranche(self):
        a=json.loads((ROOT/"cross-domain-round2.json").read_text())
        self.assertEqual(a,self.d["offerings"][106:136])
        cats={r["id"]:r for r in self.d["categories"]}
        rows=[cats[o["category_ids"][0]] for o in a]
        self.assertEqual(len({q["domain"] for q in rows}),30)
        self.assertEqual({q["type"] for q in rows},{"product","resource","service","tool"})

    def test_relations_in_source_index(self):
        from stackweft import citation_index
        from urllib.parse import urlsplit
        a=citation_index(self.d["categories"],self.d["offerings"])
        self.assertEqual(sum(r["relations"] for r in a),sum(len(r["category_ids"]) for r in self.d["offerings"]))
        self.assertTrue(all(urlsplit(u).hostname==r["hostname"] for r in a for u in r["urls"]))
        self.assertEqual(sorted(set(o for r in a for o in r["offering_ids"])),sorted(r["id"] for r in self.d["offerings"]))

    def test_exact_cli_filter(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--source-index","--category","SW-26-06","--format","json"]
        a=json.loads(subprocess.check_output(cmd))
        self.assertEqual({x["hostname"] for x in a},{"alphafold.ebi.ac.uk","github.com","docs.openml.org","openalex.org","www.openml.org","openneuro.org","info.figshare.com","datadryad.org","galaxyproject.org"})
        self.assertEqual({r["relations"] for r in a},{1})

class OverlapTests(unittest.TestCase):
    def setUp(self):self.d=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())

    def test_new_slice(self):
        a=json.loads((ROOT/"cross-domain-round3.json").read_text())
        self.assertEqual(self.d["offerings"][136:166],a)
        cols={c["id"]:c for c in self.d["categories"]}
        rows=[cols[o["category_ids"][0]] for o in a]
        self.assertEqual(len({x["domain"] for x in rows}),30)
        self.assertEqual({x["type"] for x in rows},{"product","resource","service","tool"})

    def test_overlap_real_cross_listing(self):
        from stackweft import overlap
        candidate=next(r for r in self.d["offerings"] if len(r["category_ids"])>1)
        a,b=candidate["category_ids"][:2]
        rows=overlap(self.d,a,b)["shared"]
        row=next(x for x in rows if x["id"]==candidate["id"])
        self.assertEqual(row["left_source"],candidate.get("capability_sources",{}).get(a,candidate["source_url"]))
        self.assertEqual(row["right_source"],candidate.get("capability_sources",{}).get(b,candidate["source_url"]))

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--overlap","SW-14-02"]
        r=json.loads(subprocess.check_output(cmd+["SW-25-01","--format","json"]))
        self.assertEqual(r["shared"],[])
        self.assertTrue(r["left_only"] and r["right_only"])
        self.assertEqual(subprocess.run(cmd+["SW-14-02"],capture_output=True).returncode,2)

class TypeGridTests(unittest.TestCase):
    def setUp(self):self.d=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())

    def test_new_breadth(self):
        rows=json.loads((ROOT/"cross-domain-round4.json").read_text())
        self.assertEqual(rows,self.d["offerings"][166:196])
        cats={k["id"]:k for k in self.d["categories"]}
        targets=[cats[row["category_ids"][0]] for row in rows]
        self.assertEqual(len({x["domain"] for x in targets}),30)
        self.assertEqual({x["type"] for x in targets},{"product","resource","service","tool"})

    def test_matrix_totals(self):
        from stackweft import type_grid
        view=type_grid(self.d["categories"],self.d["offerings"])
        actual={k for o in self.d["offerings"] for k in o["category_ids"]}
        self.assertEqual(sum(row["categories"] for row in view),181)
        self.assertEqual(sum(row["mapped"] for row in view),len(actual))
        self.assertEqual({k for row in view for k in row["unmapped_ids"]},
                         {k["id"] for k in self.d["categories"]}-actual)

    def test_exact_cli_type_filter(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--type-grid","--type","resource","--format","json"]
        rows=json.loads(subprocess.check_output(cmd))
        self.assertEqual({r["type"] for r in rows},{"resource"})
        self.assertEqual(len(rows),len({r["domain"] for r in self.d["categories"] if r["type"]=="resource"}))

class DomainDeltaTests(unittest.TestCase):
    def setUp(self):
        self.now=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())
        self.now={**self.now,"version":"0.1.14","offerings":self.now["offerings"][:226]}
        self.before={**self.now,"version":"0.1.13","offerings":self.now["offerings"][:196]}

    def test_new_records_and_types(self):
        items=json.loads((ROOT/"cross-domain-round5.json").read_text())
        self.assertEqual(self.now["offerings"][196:226],items)
        categories={r["id"]:r for r in self.now["categories"]}
        mapped=[categories[x["category_ids"][0]] for x in items]
        self.assertEqual(len({r["domain"] for r in mapped}),30)
        self.assertEqual({r["type"] for r in mapped},{"product","resource","service","tool"})

    def test_real_delta(self):
        from stackweft import domain_delta
        xs=domain_delta(self.before,self.now)["domains"]
        self.assertEqual(len(xs),30)
        self.assertTrue(all(len(x["gained_offering_ids"])==1 and not x["lost_offering_ids"] for x in xs))

    def test_reverse_and_cli_format(self):
        import tempfile
        from stackweft import domain_delta
        xs=domain_delta(self.now,self.before)["domains"]
        self.assertTrue(all(len(x["lost_offering_ids"])==1 for x in xs))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"old.json";p.write_text(json.dumps(self.before))
            a=json.loads(subprocess.check_output([sys.executable,str(ROOT/"stackweft.py"),"--domain-delta",str(p)]))
            self.assertEqual(sum(row["gained_offering_ids"] for row in a["domains"]),360)

class EvidenceReviewTests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())

    def test_new_sources(self):
        items=json.loads((ROOT/"cross-domain-round6.json").read_text())
        self.assertEqual(self.d["offerings"][226:256],items)
        cats={r["id"]:r for r in self.d["categories"]}
        mapped=[cats[x["category_ids"][0]] for x in items]
        self.assertEqual(len({r["domain"] for r in mapped}),30)
        self.assertEqual({r["type"] for r in mapped},{"product","resource","tool","service"})

    def test_relation_boundaries_and_evidence(self):
        from datetime import date,timedelta
        from stackweft import evidence_review,iso_date
        record=next(r for r in self.d["offerings"] if len(r["category_ids"])>1)
        cat=record["category_ids"][0]
        observed=iso_date(record["observed_on"])
        self.assertFalse(any(r["offering_id"]==record["id"]
                             for r in evidence_review(self.d,observed,1,category=cat)))
        matches=[r for r in evidence_review(self.d,observed+timedelta(days=1),1,category=cat)
                 if r["offering_id"]==record["id"]]
        self.assertEqual(len(matches),1)
        self.assertEqual(matches[0]["age_days"],1)
        self.assertEqual(matches[0]["source_url"],record.get("capability_sources",{}).get(cat,record["source_url"]))

    def test_cli_review(self):
        cli=[sys.executable,str(ROOT/"stackweft.py"),"--evidence-review","2027-03-13","--format","json"]
        report=json.loads(subprocess.check_output(cli))
        self.assertGreater(report["offerings_due"],0)
        self.assertEqual(report["relations_due"],len(report["relations"]))
        self.assertTrue(all(r["age_days"]>=90 for r in report["relations"]))
        self.assertEqual(subprocess.run(cli+["--review-days","0"],capture_output=True).returncode,2)
