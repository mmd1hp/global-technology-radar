import argparse
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from collect import read
from engine import rank

DATA=Path("data")
CONFIG=json.loads(Path("config.json").read_text())


def load(path, default):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else default


def save(path, obj):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")),encoding="utf8")
    temp.replace(path)


def deliver(messages, week):
    hooks=json.loads(os.environ.get("DISCORD_WEBHOOKS") or "{}")
    ledger=DATA/f"{week}.sent.json"
    sent=load(ledger,[])
    for channel, content in messages.items():
        url=hooks.get(channel)
        if not url or channel in sent or not content: continue
        if not re.fullmatch(r"https://discord\.com/api/webhooks/\d+/[\w-]+",url):
            print("Invalid webhook for",channel)
            continue
        body=json.dumps({"content":content[:1950],"allowed_mentions":{"parse":[]}}).encode()
        try:
            with urlopen(Request(url,data=body,headers={"Content-Type":"application/json","User-Agent":"GlobalTechRadar/1.0"}),timeout=12):
                sent.append(channel)
                save(ledger,sent)
                print("Delivered",channel)
        except Exception as error:
            print("Delivery failed",channel,type(error).__name__,getattr(error,"code",""))


def report(topics, week):
    sections={"Emerging technologies":[],"Breakthrough candidates":[],"Rising trends":[],"Hype watch":[],
              "Career opportunities":[],"Business opportunities":[],"Learning priorities":[]}
    channels={}
    for term,x in list(topics.items())[:20]:
        docs=x["evidence"]
        learn="Learn now" if x["adoption"] and x["confidence"]=="medium" else "Experiment with it" if x["score"]>=55 else "Monitor closely" if x["score"]>=25 else "Low priority"
        links=" ".join("<"+d["url"]+">" for d in docs)
        line=f"**{term}** · {x['score']}/100 · {x['stage']} · {x['confidence']} confidence\n{docs[0]['title']}\nObserved mentions {x['mentions']}, weekly change {x['growth'] if x['growth'] is not None else 'unknown'}. {links}"
        section="Hype watch" if x["stage"]=="Peak hype" else "Rising trends" if (x["growth"] or 0)>0 else "Breakthrough candidates" if x["research"] else "Emerging technologies"
        sections[section].append(line)
        sections["Learning priorities"].append(f"{learn} — {term}. Start with {links}")
        cats=x["categories"]
        if len(cats)>1:
            idea=f"Hypothesis — could {term} solve a problem shared by {cats[0]} and {cats[1]}? {links}"
            sections["Business opportunities"].append(idea)
            channels.setdefault("cross-industry-opportunities",idea)
        if x["adoption"]:
            sections["Career opportunities"].append(f"Hypothesis — teams deploying {term} may need integration skills. {links}")
        targets=cats+["early-signals"]+(["research-papers"] if x["research"] else [])+(["github-trending"] if x["stars"] else [])
        for channel in targets: channels.setdefault(channel,line)
    body=f"# Technology Radar · week of {week}\n"
    for name,lines in sections.items():
        body+="\n## "+name+"\n\n"+"\n\n".join(lines[:5] or ["Insufficient evidence."])+"\n"
    channels["weekly-report"]=body[:1900]
    channels["worth-learning"]="\n".join(sections["Learning priorities"][:3])
    return body,channels


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--send",action="store_true")
    parser.add_argument("--partial-report",action="store_true")
    args=parser.parse_args()
    today=datetime.now(timezone.utc).date()
    week=today-timedelta(days=(today.weekday()-4)%7)
    DATA.mkdir(exist_ok=True)
    path=DATA/f"{week}.items.json"
    rows=load(path,{})
    old_urls=set(load(DATA/f"{week-timedelta(days=7)}.items.json",{}))
    seen_titles={d["title"].casefold() for d in rows.values()}
    success=0
    for source in CONFIG["sources"]:
        try:
            items=list(read(source,today))
            for d in items:
                url=d["url"]
                if d["stars"] is None and url in old_urls: continue
                if url in rows or d["title"].casefold() not in seen_titles:
                    rows[url]=d
                    seen_titles.add(d["title"].casefold())
            success+=bool(items)
            print(source[0],len(items))
        except Exception as error:
            print(source[0],"unavailable",type(error).__name__,getattr(error,"code",""))
    save(path,rows)
    if args.partial_report:
        if not success or not rows:
            raise SystemExit("No fresh source data for partial report")
        topics=rank(list(rows.values()),{}, {},CONFIG)
        body,_=report(topics,week)
        heading=f"# Technology Radar · partial week of {week}\nWeekly growth is unavailable.\n"
        Path("partial-report.md").write_text(heading+body.split("\n",1)[1],encoding="utf8")
        report_url=f"https://github.com/{os.environ.get('GITHUB_REPOSITORY','')}/blob/{os.environ.get('GITHUB_REF_NAME','main')}/partial-report.md"
        lines=[heading]
        for term, topic in list(topics.items())[:4]:
            evidence=topic["evidence"][0]
            lines.append(f"**{term}** · {topic['score']}/100 · {topic['stage']} · {topic['mentions']} sampled mentions · {topic['confidence']} confidence\n<{evidence['url']}>")
        if args.send:
            receipt=f"{week}.partial"
            deliver({"weekly-report":"\n\n".join(lines+[f"Full report: <{report_url}>"])},receipt)
            if "weekly-report" not in load(DATA/f"{receipt}.sent.json",[]):
                raise SystemExit("Partial report delivery failed")
        return
    closed=week-timedelta(days=7)
    sample=DATA/f"{closed}.items.json"
    if sample.exists():
        prior=load(DATA/f"{closed-timedelta(days=7)}.topics.json",{})
        older=load(DATA/f"{closed-timedelta(days=14)}.topics.json",{})
        topics=rank(list(load(sample,{}).values()),prior,older,CONFIG)
        save(DATA/f"{closed}.topics.json",topics)
        body,messages=report(topics,closed)
        Path("weekly.md").write_text(body,encoding="utf8")
        if args.send: deliver(messages,closed)
    cutoff=week-timedelta(weeks=CONFIG["retention_weeks"])
    for file in DATA.glob("????-??-??.*.json"):
        if date.fromisoformat(file.name[:10])<cutoff: file.unlink()
    if not success: raise SystemExit("All sources unavailable")


if __name__=="__main__":
    main()
