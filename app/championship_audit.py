"""Read-only category/campaign inventory. Candidate mappings require review."""
import argparse,collections,hashlib,json,sqlite3
from pathlib import Path
from contextlib import closing


def connect(path):
 return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)


def inventory(source,native):
 def rows(c,t):
  c.row_factory=sqlite3.Row
  return [dict(r) for r in c.execute('SELECT * FROM "'+t+'"')]
 sb={r['Id']:r for r in rows(source,'CarBuckets')}; nb={r['Id']:r for r in rows(native,'CarBuckets')}
 sc={r['Id']:r for r in rows(source,'Data_Car')}; nc={r['Id']:r for r in rows(native,'Data_Car')}
 sm=collections.defaultdict(list);nm=collections.defaultdict(list)
 for r in rows(source,'Data_Car_Buckets'):sm[r['CarId']].append(r['CarBucket'])
 for r in rows(native,'Data_Car_Buckets'):nm[r['CarId']].append(r['CarBucket'])
 native_media=collections.defaultdict(list)
 for r in nc.values():native_media[r['MediaName'].casefold()].append(r['Id'])
 campaigns=rows(native,'Campaigns');events=rows(native,'AnthemEvents');races=rows(native,'AnthemEventRaces')
 votes=collections.defaultdict(collections.Counter);examples=collections.defaultdict(list)
 for cid,car in sc.items():
  matches=native_media[car['MediaName'].casefold()]
  if len(matches)!=1:continue
  for bucket in sm[cid]:
   for target in nm[matches[0]]:
    votes[bucket][target]+=1
    examples[(bucket,target)].append(car['MediaName'])
 result=[]
 for bid,bucket in sorted(sb.items()):
  cars=[sc[c] for c,bs in sm.items() if bid in bs and c in sc]
  candidates=[]
  for tid,count in votes[bid].most_common():
   cs=[c for c in campaigns if c['CarBucket']==tid];ids={c['Id'] for c in cs}
   es=[e for e in events if e['CampaignId'] in ids];eids={e['AnthemEventId'] for e in es}
   candidates.append(dict(nativeBucket=tid,nativeNameToken=nb.get(tid,{}).get('Name'),sharedMediaVotes=count,examples=examples[(bid,tid)][:8],campaigns=len(cs),events=len(es),raceRows=sum(r['AnthemEventId'] in eids for r in races)))
  result.append(dict(sourceBucket=bid,nameToken=bucket['Name'],parent=bucket['ParentBucketId'],carCount=len(cars),examples=[c['MediaName'] for c in cars[:8]],candidates=candidates,status='REVIEW_CANDIDATES' if candidates else 'NO_SHARED_CAR_EVIDENCE'))
 orphans={}
 for label,items,buckets in [('source',sm,sb),('native',nm,nb)]:
  orphans[label]=sorted({b for bs in items.values() for b in bs if b not in buckets})
 return dict(schemaVersion=1,status='RESEARCH_ONLY_NO_WRITES',sourceBuckets=len(sb),nativeBuckets=len(nb),nativeCampaigns=len(campaigns),categories=result,orphanBucketReferences=orphans,performanceClasses=dict(source=rows(source,'CarClasses'),native=rows(native,'CarClasses')),warnings=['Numeric bucket IDs and parents are not portable across games.','Candidate votes use identical MediaName, not coincident car IDs.','Localized bucket tokens are unresolved; examples are evidence, not category names.','PI class thresholds differ; copying ClassID does not preserve displayed performance class.','Campaign and race row counts show database links, not proven UI or save compatibility.'])


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-db',required=True);p.add_argument('--native-db',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 paths=[Path(a.source_db),Path(a.native_db)];before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
 with closing(connect(paths[0])) as s,closing(connect(paths[1])) as n:r=inventory(s,n)
 if before!=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]:raise RuntimeError('Input changed during audit')
 r['inputSHA256']=dict(zip(['source','native'],before));out=Path(a.output)
 if out.resolve() in [p.resolve() for p in paths]:raise ValueError('Output must not overwrite input')
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({k:r[k] for k in ['status','sourceBuckets','nativeBuckets','nativeCampaigns']}))
if __name__=='__main__':main()
