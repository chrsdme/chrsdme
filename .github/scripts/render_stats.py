#!/usr/bin/env python3
"""Build blue SVG cards only from the user's public GitHub data."""
import collections, datetime as dt, html, json, os, re, urllib.parse, urllib.request
from pathlib import Path
OWNER='chrsdme'
TOKEN=os.environ['GH_TOKEN']
API='https://api.github.com'
OUT=Path('dist');OUT.mkdir(exist_ok=True)
def get(path,params):
    req=urllib.request.Request(API+path+'?'+urllib.parse.urlencode(params),headers={'Accept':'application/vnd.github+json','Authorization':'Bearer '+TOKEN,'User-Agent':'chrsdme-public-profile-stats','X-GitHub-Api-Version':'2022-11-28'})
    with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
def t(x,y,s,size=15,color='#d9ebfb',weight=400,anchor='start'):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(s))}</text>'
def svg(title,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="325" viewBox="0 0 600 325" role="img" aria-label="{html.escape(title,quote=True)}"><rect x="1" y="1" width="598" height="323" rx="14" fill="#142437" stroke="#365875" stroke-width="2"/>{body}</svg>'
repos=[]
for page in range(1,21):
    batch=get('/users/'+OWNER+'/repos',{'type':'owner','per_page':100,'sort':'pushed','direction':'desc','page':page})
    repos+=batch
    if len(batch)<100:break
else: raise RuntimeError('Public repository pagination exhausted')
repos=[r for r in repos if not r.get('private') and not r.get('fork') and r.get('visibility','public')=='public' and not r.get('archived')]
counts=collections.Counter(r.get('language') for r in repos if r.get('language'))
top=counts.most_common(4)
remainder=sum(counts.values())-sum(n for _,n in top)
if remainder:top.append(('Other',remainder))
body=t(24,38,'Top languages by repository',23,weight=700)+t(24,63,'Public, owned, non-fork repositories',13,'#a4bfd5')
palette=['#2f6390','#4c8fbe','#78bce3','#a3ddfb','#d3e9f6']
total=sum(n for _,n in top);x=24
if total:
    for i,(lang,n) in enumerate(top):
        w=552*n/total;body+=f'<rect x="{x:.2f}" y="83" width="{w:.2f}" height="18" rx="2" fill="{palette[i]}"/>';x+=w
    for i,(lang,n) in enumerate(top):
        y=136+i*29
        body+=f'<rect x="24" y="{y-12}" width="13" height="13" rx="2" fill="{palette[i]}"/>'+t(48,y,lang,15)+t(566,y,f'{n} · {n/total:.0%}',15,anchor='end')
else:body+=t(24,115,'No public repositories with language data.',16)
body+=t(24,305,f'{total} repositories with language data',13,'#a4bfd5')
(OUT/'languages.svg').write_text(svg('Public repository language distribution',body),encoding='utf-8')
since=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=90)).isoformat().replace('+00:00','Z')
hours=[0]*24;seen=set();sample=repos[:12];capped=False
for repo in sample:
    name=repo['name'];assert re.fullmatch(r'[A-Za-z0-9_.-]+',name)
    try: commits=get('/repos/'+OWNER+'/'+name+'/commits',{'author':OWNER,'since':since,'per_page':100})
    except __import__('urllib.error').error.HTTPError as exc:
        if exc.code==409:continue
        raise
    if len(commits)==100:capped=True
    for c in commits:
        if c['sha'] in seen:continue
        seen.add(c['sha']);stamp=c.get('commit',{}).get('author',{}).get('date')
        if stamp:hours[dt.datetime.fromisoformat(stamp.replace('Z','+00:00')).hour]+=1
body=t(24,38,'Commit activity by UTC hour',23,weight=700)+t(24,63,f'Last 90 days · up to {len(sample)} recent public repos',13,'#a4bfd5')
m=max(hours) if max(hours)>0 else 1
for i,n in enumerate(hours):
    height=n/m*165;x=27+i*23
    if n:body+=f'<rect x="{x}" y="{246-height:.2f}" width="17" height="{height:.2f}" rx="2" fill="#74bce9"/>'
    if i in (0,6,12,18,23):body+=t(x+8,267,i,13,'#a4bfd5',anchor='middle')
body+=f'<path d="M24 247H576" stroke="#365875" fill="none"/>'
body+=t(24,294,f'{sum(hours)} authored commits'+(' · max 100 per repo' if capped else ''),14,'#bcd6ed')
body+=t(24,312,'Scope: owned, non-fork, public repositories only',12,'#a4bfd5')
(OUT/'commit-activity.svg').write_text(svg('Public authored commit activity by UTC hour',body),encoding='utf-8')
