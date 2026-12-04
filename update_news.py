"""Refresh public headlines; stdlib only. Keep previous items if a feed fails."""
import concurrent.futures as cf, datetime as dt, email.utils, html, json, re, sys, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
P=Path(__file__).parent; UTC=dt.timezone.utc
FEEDS=[('STAT','Science','https://www.statnews.com/feed/'),('Healthcare Dive','Business','https://www.healthcaredive.com/feeds/news/'),('KFF Health News','Policy & ethics','https://kffhealthnews.org/feed/'),('NIH','Science','https://www.nih.gov/news-releases/feed.xml'),('ScienceDaily','Science','https://www.sciencedaily.com/rss/health_medicine.xml'),('MedTech Dive','Innovation','https://www.medtechdive.com/feeds/news/'),('AAMC','Training','https://news.google.com/rss/search?q=site%3Aaamc.org%2Fnews+when%3A30d&hl=en-US&gl=US&ceid=US%3Aen'),('Academic Medicine','Training','https://news.google.com/rss/search?q=site%3Aacademic.oup.com%2Facademicmedicine+when%3A30d&hl=en-US&gl=US&ceid=US%3Aen'),('FDA','Science','https://news.google.com/rss/search?q=site%3Afda.gov%2Fnews-events%2Fpress-announcements+when%3A30d&hl=en-US&gl=US&ceid=US%3Aen'),('CMS','Business','https://news.google.com/rss/search?q=site%3Acms.gov%2Fnewsroom+when%3A30d&hl=en-US&gl=US&ceid=US%3Aen'),('AMA','Training','https://news.google.com/rss/search?q=site%3Aama-assn.org+%28residency+OR+medical+students+OR+medical+education%29+when%3A30d&hl=en-US&gl=US&ceid=US%3Aen')]
CATS=['Science','Business','Training','Policy & ethics','Innovation']
PATTERNS={'Training':r'\b(residenc\w*|medical school|medical students?|medical education|physician workforce|graduate medical education|fellowship|match day|training programs?)\b','Innovation':r'\b(artificial intelligence|AI|digital health|telehealth|robot\w*|medical device|health tech|wearable\w*)\b','Policy & ethics':r'\b(medicaid|medicare|congress|health equity|health disparities|public health|health policy|access to care|legislation|ethics|insurance coverage)\b','Business':r'\b(hospital\w*|payer\w*|insurer\w*|merger\w*|acquisition\w*|reimbursement|private equity|revenue|profit\w*|payment\w*|financial|costs)\b','Science':r'\b(trial\w*|study|research|therapy|therapies|drug\w*|gene\w*|cancer|vaccine\w*|FDA|treatment\w*)\b'}
def classify(t,default):
 if default=='Training':return default
 if default=='Innovation':return default
 if re.search(PATTERNS['Training'],t,re.I):return 'Training'
 if re.search(PATTERNS['Innovation'],t,re.I):return 'Innovation'
 if default=='Science' and re.search(PATTERNS['Science'],t,re.I):return 'Science'
 if default in ('Business','Policy & ethics'):return default
 if re.search(PATTERNS['Policy & ethics'],t,re.I):return 'Policy & ethics'
 return default

def parse_date(s):
 try:d=email.utils.parsedate_to_datetime(s)
 except Exception:
  try:d=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
  except Exception:return None
 if d.tzinfo is None:d=d.replace(tzinfo=UTC)
 return d.astimezone(UTC)
def clean(s):return ' '.join(html.unescape(re.sub('<[^>]*>',' ',s or '')).split())
def parse_xml(raw,source,cat,now):
 root=ET.fromstring(raw); out=[]
 for node in root.findall('.//item')+root.findall('.//{*}entry'):
  def val(*keys):
   for k in keys:
    v=node.find(k)
    if v is None:v=node.find('{*}'+k)
    if v is not None and v.text:return v.text
   return ''
  title=clean(val('title'));url=val('link')
  if not url:
   for v in node.findall('{*}link'):
    if v.get('rel','alternate')=='alternate':url=v.get('href','');break
  date=parse_date(val('pubDate','published','updated','date'))
  if not title or not url.startswith(('https://','http://')) or not date or date>now+dt.timedelta(hours=12) or date<now-dt.timedelta(days=30):continue
  if 'news.google.com' in url and ' - ' in title:title=title.rsplit(' - ',1)[0]
  if re.search(r'\b(sponsored|advertorial|webinar|podcast transcript)\b',title,re.I):continue
  out.append(dict(title=title,url=url,source=source,date=date.isoformat(),cat=classify(title,cat)))
 return out

def fetch(spec,now):
 source,cat,url=spec
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'ClinicalBriefReader/1.0 (educational RSS reader)','Accept':'application/rss+xml, application/atom+xml, application/xml, text/xml, */*'})
  with urllib.request.urlopen(req,timeout=14) as f:raw=f.read(4_000_000)
  out=parse_xml(raw,source,cat,now)
  return source,out,None if out else 'No recent dated items'
 except Exception as e:return source,[],str(e)

def dedupe_rank(items,now):
 unique={}; seen=set()
 def score(s):
  d=parse_date(s['date']); age=(now-d).total_seconds()/86400 if d else 100
  relevant=sum(bool(re.search(p,s['title'],re.I)) for p in PATTERNS.values()); return max(0,30-age)*2+relevant*2
 for s in sorted(items,key=score,reverse=True):
  key=re.sub(r'[^a-z0-9]','',s['title'].lower()); u=s['url'].split('?')[0]
  if key in seen or u in unique:continue
  seen.add(key);unique[u]=s
 buckets={c:[] for c in CATS}
 for s in unique.values():
  d=parse_date(s['date']);
  if d and now-d<=dt.timedelta(days=30) and s['cat'] in buckets:buckets[s['cat']].append(s)
 result=[]
 for i in range(3):
  for c in CATS:
   if len(buckets[c])>i:result.append(buckets[c][i])
 return result

def main():
 now=dt.datetime.now(UTC); old=json.loads((P/'news.json').read_text()); allitems=[]; failed=[]
 with cf.ThreadPoolExecutor(max_workers=8) as ex:
  for name,items,err in ex.map(lambda x:fetch(x,now),FEEDS):
   if err:failed.append(name);print(name,err,file=sys.stderr)
   else:allitems.extend(items);print(name,len(items))
 if not allitems:raise SystemExit('All feeds failed; preserving previous edition.')
 # Keep recent previous picks, including background when a topic has no new items.
 allitems.extend(old['stories']); result=dedupe_rank(allitems,now)
 data={'updated':now.isoformat(),'mode':'live','failed':failed,'stories':result}
 (P/'news.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
 # Keep standalone HTML consistent with the hosted data as well.
 index=P/'index.html'; content=index.read_text(); payload=json.dumps(data,ensure_ascii=False).replace('<','\\u003c')
 index.write_text(re.sub(r'(<script type="application/json" id="news-data">).*?(</script>)',lambda m:m[1]+payload+m[2],content,flags=re.S))
if __name__=='__main__':main()
