import json, sys, importlib
from pathlib import Path
from common import SKILLS, KINDS
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
ids=set(); total=0; show = "--show" in sys.argv
for n in range(1,6):
    m = importlib.import_module(f"day{n}")
    items=[]
    for it in m.ITEMS:
        assert it["id"] not in ids, it["id"]; ids.add(it["id"])
        assert it["skill"] in SKILLS and it["kind"] in KINDS, it["id"]
        it["day"]=n
        if it["kind"] in ("mcq","decision"):
            assert 0 <= it["answer"] < len(it["options"]), it["id"]
        if it["kind"]=="bug":
            groups=[g if isinstance(g,list) else [g] for g in it["bug_lines"]]
            nlines=len(it["code"]["src"].splitlines())
            for g in groups: assert all(1<=x<=nlines for x in g), it["id"]
            it["bug_lines"]=groups
            if show:
                print("==",it["id"],groups)
                for i,l in enumerate(it["code"]["src"].splitlines(),1):
                    print(f"{'*' if any(i in g for g in groups) else ' '}{i:3} {l}")
        if it["kind"] in ("short","config","review","lab","decision"):
            assert it.get("rubric"), it["id"]
        items.append(it)
    (out/f"day{n}.json").write_text(json.dumps({"day":n,"theme":m.THEME,"items":items},indent=1,ensure_ascii=False))
    total+=len(items)
    from collections import Counter
    print(f"day{n}: {len(items)} items", dict(Counter(i['kind'] for i in items)), f"{sum(i['target_sec'] for i in items)//60} min target")
print("total",total)
