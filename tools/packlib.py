"""問題パック生成の共通部品（build_pack.py から抽出）。"""
import json

TODAY = "2026-11-19"
REVIEW = {
    "reviewer": "開発担当AI（Claude）",
    "method": "AIによる確認: 英文の自然さ / 語義と用法IDの一致 / 空欄の語形 / 誤答が少なくとも1文で成立しないこと / 許容別解 / 場面の曖昧さ",
    "humanReviewed": False,
    "sources": [],
    "date": TODAY,
}

senses = []
contexts = []
puzzles = []

def S(sid, word, gloss, pos="", nuance="", confusables=None, helper=False):
    senses.append({"id": sid, "word": word, "pos": pos, "gloss": gloss, "nuance": nuance,
                   "confusables": confusables or [], "helper": helper})

def C(cid, sid, en, ja, scene=""):
    contexts.append({"id": cid, "senseId": sid, "en": en, "ja": ja, "scene": scene, "difficulty": 2})
    return cid

V2 = set()
def ver(pid): return 2 if pid in V2 else 1

def common(pid, word, items, options, answers, notes, hints, explanation, status="approved", difficulty=1, fill=None):
    sents = []
    cids = []
    for i, (text, sid, ja, meaning) in enumerate(items):
        cid = C(f"{pid}.c{i}", sid, text.replace("___", fill or word), ja)
        cids.append(cid)
        sents.append({"text": text, "senseId": sid, "contextId": cid, "ja": ja, "meaning": meaning})
    puzzles.append({
        "id": pid, "type": "common", "version": ver(pid), "status": status, "review": REVIEW if status == "approved" else {**REVIEW, "notes": "確認未了"},
        "targetWords": [word], "senseIds": sorted({s[1] for s in items}), "directSenseIds": [],
        "contextIds": cids, "difficulty": difficulty, "sentences": sents, "options": options,
        "answers": answers, "distractorNotes": notes, "hints": hints, "explanation": explanation,
    })


def swap(pid, targets, slots, explanation, hints, direct=None, difficulty=1):
    cids, sids, tiles, out = [], set(), [], []
    for i, (text, accept, sid, ja, why) in enumerate(slots):
        cid = C(f"{pid}.c{i}", sid, text.replace("___", accept[0]), ja)
        cids.append(cid)
        sids.add(sid)
        tiles.append(accept[0])
        out.append({"text": text, "accept": accept, "senseId": sid, "contextId": cid, "ja": ja, "why": why})
    tsenses = [s for s in sorted(sids) if s.split(".")[0] in [t.replace(" ", "") for t in targets]]
    puzzles.append({
        "id": pid, "type": "swap", "version": 1, "status": "approved", "review": REVIEW,
        "targetWords": targets, "senseIds": sorted(sids), "directSenseIds": direct if direct is not None else tsenses,
        "contextIds": cids, "difficulty": difficulty, "tiles": [{"id": t, "text": t} for t in tiles],
        "slots": out, "hints": hints, "explanation": explanation,
    })


def dialogue(pid, targets, scene, lines, cards, blanks, key, clue, explanation, hints, difficulty=1):
    cids, sids = [], set()
    for c in cards:
        if c.get("senseId"):
            cid = C(f"{pid}.{c['id']}", c["senseId"], c["text"], c["ja"], scene)
            c["contextId"] = cid
            cids.append(cid)
            sids.add(c["senseId"])
    keysense = next(c["senseId"] for c in cards if c["id"] == key)
    puzzles.append({
        "id": pid, "type": "dialogue", "version": ver(pid), "status": "approved", "review": REVIEW,
        "targetWords": targets, "senseIds": sorted(sids), "directSenseIds": [keysense],
        "contextIds": [next(c["contextId"] for c in cards if c["id"] == key)], "difficulty": difficulty,
        "scene": scene, "lines": lines, "cards": cards, "blanks": [{"accept": b} for b in blanks],
        "keyCardId": key, "clue": clue, "hints": hints, "explanation": explanation,
    })


def L(sp, text=None, blank=None):
    return {"speaker": sp, "text": text} if blank is None else {"speaker": sp, "blank": blank}


def route(pid, word, layout, cards, conds, explanation, hints, difficulty=2):
    rows = [r.split() for r in layout.strip().split("\n")]
    cells, start, goal = [], None, None
    for r, row in enumerate(rows):
        for c, k in enumerate(row):
            if k == "S": start = [r, c]
            elif k == "G": goal = [r, c]
            else: cells.append({"r": r, "c": c, "cardId": k})
    cl = []
    cids = []
    for k, (text, w, sid, ja) in cards.items():
        cid = C(f"{pid}.{k}", sid, text, ja)
        cids.append(cid)
        cl.append({"id": k, "text": text, "word": w, "senseId": sid, "ja": ja, "contextId": cid})
    puzzles.append({
        "id": pid, "type": "route", "version": ver(pid), "status": "approved", "review": REVIEW,
        "targetWords": [word], "senseIds": sorted({c["senseId"] for c in conds}), "directSenseIds": [],
        "contextIds": cids, "difficulty": difficulty,
        "board": {"rows": len(rows), "cols": len(rows[0]), "start": start, "goal": goal, "cells": cells},
        "cards": cl, "conditions": conds, "hints": hints, "explanation": explanation,
    })


def cond(sid, word, ja, en):
    return {"senseId": sid, "word": word, "ja": ja, "en": en}

