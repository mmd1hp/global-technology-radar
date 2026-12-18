import math
import re
from collections import Counter, defaultdict
from urllib.parse import urlsplit

STOP = set("the and with for from new how why this that into using based via are an of to in on as at by is it a we can our your has have first more than what show hn introduces announces".split())


def terms(title):
    words = re.findall(r"[a-z][a-z0-9+#-]*", title.lower())
    return {phrase for n in (1, 2, 3) for i in range(len(words)-n+1)
            if all(w not in STOP and len(w)>1 for w in words[i:i+n])
            for phrase in [" ".join(words[i:i+n])]}


def rank(rows, previous, older, config):
    clusters = defaultdict(list)
    for i, row in enumerate(rows):
        for term in terms(row["title"]):
            clusters[term].append(i)
    topics = {}
    claimed = set()
    for term, ids in sorted(clusters.items(), key=lambda p: (-len(p[1]), -len(p[0].split()), p[0])):
        key = tuple(ids)
        if key in claimed or (len(ids)==1 and rows[ids[0]]["group"]!="github"):
            continue
        claimed.add(key)
        docs = [rows[i] for i in ids]
        n = len(ids)
        prior = previous.get(term)
        growth = n-prior["mentions"] if prior else None
        domains = len({urlsplit(d["url"]).hostname for d in docs})
        research = sum(d["group"]=="research" for d in docs)
        community = sum(d["group"]=="community" for d in docs)
        adoption = sum(bool(re.search(r"\b(deployed|in production|rollout|adopted)\b", d["title"]+" "+d["summary"], re.I)) for d in docs)
        cats = [k for k, (_, pattern) in config["categories"].items() if any(re.search(pattern,d["title"], re.I) for d in docs)]
        stars = {d["url"]: d["stars"] for d in docs if d["stars"] is not None}
        changes = [v-prior["stars"][k] for k,v in stars.items() if prior and k in prior["stars"]]
        signals = dict(github=min(1,math.log1p(max(stars.values()))/10 + max(0,sum(changes))/1000) if stars else None,
                       sources=min(domains/4,1), research=min(1,max(0,research-prior["research"])/3) if prior else None,
                       community=min(community/4,1), adoption=min(adoption/2,1),
                       relevance=max([config["categories"][c][0]/30 for c in cats],default=0),
                       freshness=float(not prior) if previous else None)
        weights=config["weights"]
        total=sum(weights[k] for k,v in signals.items() if v is not None)
        score=round(100*sum(weights[k]*min(1,v) for k,v in signals.items() if v is not None)/total,1) if total else 0
        stage="Early emerging technology"
        if growth is not None and growth<0: stage="Declining technology"
        elif prior and older.get(term) and adoption and prior["adoption"]: stage="Mature technology"
        elif adoption: stage="Real-world adoption"
        elif domains>=4 and not research and not stars: stage="Peak hype"
        elif growth is not None and growth>=2: stage="Rapidly growing technology"
        elif research: stage="Experimental research"
        topics[term]=dict(score=score, mentions=n, growth=growth, research=research, stars=stars,
                          star_change=sum(changes) if changes else None, adoption=adoption, categories=cats,
                          acceleration=growth-prior["growth"] if prior and growth is not None and prior["growth"] is not None else None,
                          stage=stage, confidence="medium" if domains>=3 and prior else "low",
                          tfidf=round(n*math.log((1+len(rows))/(1+n)),2), evidence=docs[:3])
    return dict(sorted(topics.items(),key=lambda p:(-p[1]["score"],-p[1]["tfidf"],p[0]))[:100])
