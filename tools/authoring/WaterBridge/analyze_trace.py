#!/usr/bin/env python3
"""Read 0.4.31 water trace. Summarize native boundaries without inferring contact from animation names."""
import argparse,csv,json,math,statistics
from pathlib import Path
ACTION={0:"stand",1:"walk",2:"sneak",3:"run",4:"wade",5:"swim",6:"dive",7:"weapon"}
def num(row,key,default=None):
 try:
  x=float(row[key]);return x if math.isfinite(x) else default
 except (KeyError,ValueError,TypeError):return default
def yes(row,key):return num(row,key)==1
def blend(row):
 result=[]
 for i in range(6):
  name=row.get(f'ani{i}', '')
  if name:result.append({"name":name,"phase":num(row,f'phase{i}'),"frames":num(row,f'frames{i}'),"weight":num(row,f'weight{i}'),"fading":yes(row,f'fade{i}')})
 return result
def stage(row):
 a=num(row,'action')
 return ACTION.get(a,str(a))
def depth(row):
 v=num(row,'depth')
 return v if yes(row,'spatial_valid') and yes(row,'floor_poly') and yes(row,'water_poly') and v is not None and 0<=v<10000 else None
def sample(row):
 f=num(row,'floor_y')
 if f is None or not yes(row,'spatial_valid') or not yes(row,'floor_poly') or not -999999<f<999999:f=None
 heights={}
 if f is not None:
  for key in ['root','pelvis','lhand','rhand','lfoot','rfoot']:
   y=num(row,key+'_y');heights[key]=round(y-f,2) if y is not None else None
 return {"time":num(row,'time_s'),"action":stage(row),"water_level":num(row,'water_level'),"depth":depth(row),"w":yes(row,'w'),"back":yes(row,'back'),"strafe":yes(row,'strafe'),"sprint":yes(row,'y'),"weapon":num(row,'weapon'),"floor_vob":yes(row,'floor_vob'),"steep":yes(row,'steep_up') or yes(row,'steep_down'),"heights_above_cached_floor_cm":heights,"pelvis_animations":blend(row)}
def analyze(rows):
 events=[];episodes={};unusable=0
 for i,r in enumerate(rows):
  episode=r.get('episode');episodes.setdefault(episode,[]).append(r)
  if num(r,'water_level',0)>0 and depth(r) is None:unusable+=1
  if i==0:continue
  p=rows[i-1]
  if p.get('episode')!=episode:continue
  a,b=stage(p),stage(r)
  key=(a,b)
  if a==b or not ({a,b}&{'wade','swim','dive'}):continue
  # Short time window: retain observed simultaneous blend channels.
  center=num(r,'time_s',0)
  win=[q for q in rows[max(0,i-24):i+40] if q.get('episode')==episode and abs(num(q,'time_s',-1)-center)<=.8]
  caps=[q for q in win if depth(q) is not None]
  channels=sorted(set(x['name'] for q in win for x in blend(q)))
  entry={'episode':episode,'boundary':a+' -> '+b,'time':center,'before':sample(p),'after':sample(r),'channels':channels,
      'depth_range_cm':[min(depth(q) for q in caps),max(depth(q) for q in caps)] if caps else None,
      'cached_floor_or_stair':any(yes(q,'floor_vob') or yes(q,'stair') for q in win)}
  events.append(entry)
 return {'rows':len(rows),'episodes':len(episodes),'wet_rows_without_valid_depth':unusable,'events':events,
         'note':'Cached floor is the actor center only. Palm/foot support on slopes requires actual geometrical queries; this trace does not validate it.'}
def main():
 parser=argparse.ArgumentParser();parser.add_argument('csv',type=Path);args=parser.parse_args()
 with args.csv.open(newline='',encoding='utf-8-sig',errors='replace') as f:
  reader=csv.DictReader(f);assert reader.fieldnames and {'episode','time_s','action','depth','ani0','floor_y','water_y'}<=set(reader.fieldnames),'Not a 0.4.31 water trace'
  rows=[r for r in reader if None not in r and num(r,'time_s') is not None]
 print(json.dumps(analyze(rows),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
