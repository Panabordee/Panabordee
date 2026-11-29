import base64, datetime as dt, json, os, random, urllib.request, html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY = '''query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date weekday contributionCount contributionLevel } } } } } }'''

def get_calendar():
    req = urllib.request.Request('https://api.github.com/graphql', data=json.dumps({'query': QUERY, 'variables': {'login': os.environ['GITHUB_USERNAME']}}).encode(), headers={'Authorization': 'Bearer '+os.environ['GITHUB_TOKEN'], 'Content-Type':'application/json','User-Agent':'winter-profile'})
    with urllib.request.urlopen(req, timeout=30) as response:
        data=json.load(response)
    if data.get('errors'): raise RuntimeError(str(data['errors']))
    return data['data']['user']['contributionsCollection']['contributionCalendar']

def render(cal, preview=False):
    bg=base64.b64encode((ROOT/'assets/winter.jpg').read_bytes()).decode()
    colors={'NONE':'#203e70','FIRST_QUARTILE':'#2c65a0','SECOND_QUARTILE':'#4396d8','THIRD_QUARTILE':'#73c9f3','FOURTH_QUARTILE':'#c2efff'}
    s=[f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2172" height="724" viewBox="0 0 2172 724">
    <title>Winter contributions</title><image width="2172" height="724" xlink:href="data:image/jpeg;base64,{bg}"/>
    <defs><linearGradient id="panel" x2="0" y2="1"><stop stop-color="#102a55"/><stop offset="1" stop-color="#183969"/></linearGradient></defs>
    <rect x="325" y="125" width="1595" height="254" rx="15" fill="url(#panel)" stroke="#416b9b" stroke-opacity=".6" stroke-width="2"/>
    <g font-family="monospace" font-size="19" fill="#dcefff">''']
    weeks=cal['weeks']; step=min(27, 1450/max(1,len(weeks))); x0=417; y0=182; size=step-5
    for y,label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
        s.append(f'<text x="400" y="{y0+y*24+17}" text-anchor="end">{label}</text>')
    seen=None; last=-10
    for x,week in enumerate(weeks):
        for day in week['contributionDays']:
            date=dt.date.fromisoformat(day['date']); month=date.strftime('%b'); y=day['weekday']; px=x0+x*step; py=y0+y*24
            if month!=seen and x-last>=3:
                s.append(f'<text x="{px:.1f}" y="166">{month}</text>'); seen=month; last=x
            count=day['contributionCount']; color=colors[day['contributionLevel']]
            s.append(f'<rect x="{px:.1f}" y="{py}" width="{size:.1f}" height="20" rx="3" fill="{color}"><title>{date}: {count} contributions</title></rect>')
    label='Preview — simulated data' if preview else f"{cal['totalContributions']:,} contributions in the last year"
    s.append(f'<text x="1122" y="366" text-anchor="middle" font-size="16" fill="#a9d7f5">{html.escape(label)}</text></g>')
    rng=random.Random(42)
    for i in range(70):
        x=rng.randrange(2172); y=rng.randrange(724); duration=rng.uniform(8,22); r=rng.uniform(1.4,3.3)
        s.append(f'<circle cx="{x}" cy="{y}" r="{r:.1f}" fill="#e7f5ff" opacity=".55"><animate attributeName="cy" from="-8" to="732" dur="{duration:.1f}s" begin="-{rng.uniform(0,duration):.1f}s" repeatCount="indefinite"/></circle>')
    # Small animated snowballs supplement the fixed illustrated snowball fight.
    for path,begin in [('M 875 510 Q 1100 310 1330 505','0s'),('M 1370 510 Q 1120 345 885 505','2.5s')]:
        s.append(f'<g><circle r="10" fill="#f0f8ff" stroke="#88bce9" stroke-width="2"/><animateMotion path="{path}" dur="5s" begin="{begin}" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;.32;.65;1" calcMode="linear"/><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;.31;.33;.64;.66;1" dur="5s" begin="{begin}" repeatCount="indefinite"/></g>')
    s.append('</svg>'); return '\n'.join(s)

if __name__=='__main__':
    import sys
    preview='--preview' in sys.argv
    if preview:
        rng=random.Random(9); start=dt.date(2025,11,30); weeks=[]; total=0
        for x in range(53):
            days=[]
            for y in range(7):
                count=rng.choice([0,0,0,0,0,1,3,6,10]); total+=count
                level=['NONE','FIRST_QUARTILE','SECOND_QUARTILE','THIRD_QUARTILE','FOURTH_QUARTILE'][0 if count==0 else 1 if count<=1 else 2 if count<=3 else 3 if count<=6 else 4]
                days.append(dict(date=str(start+dt.timedelta(days=x*7+y)),weekday=y,contributionCount=count,contributionLevel=level))
            weeks.append(dict(contributionDays=days))
        cal=dict(weeks=weeks,totalContributions=total)
    else: cal=get_calendar()
    out=ROOT/'dist'; out.mkdir(exist_ok=True); (out/'winter.svg').write_text(render(cal,preview),encoding='utf-8')
