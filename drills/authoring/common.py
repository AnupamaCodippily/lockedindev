"""Authoring helpers for the DevLockIn drill dataset. Emits plain dicts."""
from textwrap import dedent

SKILLS = {"docker", "git", "python", "java", "spring", "celery", "aws", "opensearch", "systems", "review", "linux"}
KINDS = {"mcq", "bug", "decision", "short", "config", "review", "lab"}


def _c(s):
    return dedent(s).strip("\n")


def mcq(id, skill, title, prompt, options, answer, explain, t=30, d=1, code=None, lang=None):
    it = dict(id=id, kind="mcq", skill=skill, title=title, prompt=_c(prompt),
              options=options, answer=answer, explain=_c(explain), target_sec=t, difficulty=d)
    if code:
        it["code"] = {"lang": lang or "text", "src": _c(code)}
    return it


def decision(id, skill, title, prompt, options, answer, explain, rubric, t=90, d=2):
    return dict(id=id, kind="decision", skill=skill, title=title, prompt=_c(prompt),
                options=options, answer=answer, explain=_c(explain), rubric=rubric,
                target_sec=t, difficulty=d)


def bug(id, skill, title, prompt, code, lang, bug_lines, explain, t=60, d=2):
    return dict(id=id, kind="bug", skill=skill, title=title, prompt=_c(prompt),
                code={"lang": lang, "src": _c(code)}, bug_lines=bug_lines,
                explain=_c(explain), target_sec=t, difficulty=d)


def short(id, skill, title, prompt, model, rubric, t=120, d=2, kind="short"):
    return dict(id=id, kind=kind, skill=skill, title=title, prompt=_c(prompt),
                model_answer=_c(model), rubric=rubric, target_sec=t, difficulty=d)


def config(id, skill, title, prompt, model, rubric, t=300, d=2):
    return short(id, skill, title, prompt, model, rubric, t, d, kind="config")


def review(id, skill, title, mr, prompt, rubric, explain, t=900, d=3):
    return dict(id=id, kind="review", skill=skill, title=title, mr=mr, prompt=_c(prompt),
                rubric=rubric, explain=_c(explain), target_sec=t, difficulty=d)


def lab(id, skill, title, prompt, verify, rubric, t=600, d=2, model=""):
    return dict(id=id, kind="lab", skill=skill, title=title, prompt=_c(prompt),
                verify=_c(verify), rubric=rubric, model_answer=_c(model),
                target_sec=t, difficulty=d)
