import json, re, sys, importlib
from collections import Counter
from pathlib import Path
from common import SKILLS, KINDS
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
ids=set(); total=0; show = "--show" in sys.argv
days = sorted(int(m[1]) for p in Path(__file__).parent.glob("day*.py") if (m := re.fullmatch(r"day(\d+)\.py", p.name)))
reviews_dir = Path(__file__).parents[2] / "lab" / "reviews"

def line_no(ref, lines, item_id):
    """A bug line is a 1-based number, or a snippet that occurs on exactly one line."""
    if isinstance(ref, int):
        return ref
    hits = [i for i, l in enumerate(lines, 1) if ref in l]
    assert len(hits) == 1, f"{item_id}: {ref!r} matches lines {hits}, need exactly one"
    return hits[0]

for n in days:
    m = importlib.import_module(f"day{n}")
    items=[]
    for it in m.ITEMS:
        assert it["id"] not in ids, it["id"]; ids.add(it["id"])
        assert it["skill"] in SKILLS and it["kind"] in KINDS, it["id"]
        it["day"]=n
        if it["kind"] in ("mcq","decision"):
            assert 0 <= it["answer"] < len(it["options"]), it["id"]
            assert len(set(it["options"])) == len(it["options"]), it["id"]
        if it["kind"]=="bug":
            src=it["code"]["src"].splitlines()
            groups=[[line_no(x, src, it["id"]) for x in (g if isinstance(g,list) else [g])] for g in it["bug_lines"]]
            nlines=len(src)
            for g in groups: assert all(1<=x<=nlines for x in g), it["id"]
            it["bug_lines"]=groups
            if show:
                print("==",it["id"],groups)
                for i,l in enumerate(it["code"]["src"].splitlines(),1):
                    print(f"{'*' if any(i in g for g in groups) else ' '}{i:3} {l}")
        if it["kind"] in ("short","config","review","lab","decision"):
            assert it.get("rubric"), it["id"]
        if it["kind"]=="review":
            assert (reviews_dir/it["mr"]/"meta.json").exists(), f"{it['id']}: no lab/reviews/{it['mr']} (run reviews.py first)"
        items.append(it)
    (out/f"day{n}.json").write_text(json.dumps({"day":n,"theme":m.THEME,**({"track":m.TRACK} if hasattr(m,"TRACK") else {}),"items":items},indent=1,ensure_ascii=False), encoding="utf-8", newline="\n")
    total+=len(items)
    print(f"day{n}: {len(items)} items", dict(Counter(i['kind'] for i in items)), f"{sum(i['target_sec'] for i in items)//60} min target")
    # If the right answer is usually the longest option, people can guess it. 25-35% is about chance.
    picks=[i for i in items if "options" in i]
    tell=sum(len(i["options"][i["answer"]])==max(map(len,i["options"])) for i in picks)
    print(f"       right answer is the longest option in {tell}/{len(picks)}")
print("total",total)
