"""Read our diagnostic CSV only, derive meaningful rapid-turn episodes.
No API hooks, no game writes, no external effects. Python stdlib only.
"""
import csv,math,sys,collections,json
from pathlib import Path

def wrap(a):return (a+180)%360-180

def heading(x,z):return math.degrees(math.atan2(x,z))

def read(p):
 with open(p,encoding='utf-8-sig',newline='') as f:
  rows=list(csv.DictReader(f));required={'time_s','vx_m_s','vz_m_s','intent_x','intent_z','phase','mode','w','y','ground','water','blocked','load','stage','foot','capture','game_ms','dt_game_s','velocity_valid','native_forward_calls','forward_fresh','heading_deg','turn_calls','turn_native_deg','turn_observed_deg'}
  if not rows or not required.issubset(rows[0]): raise ValueError('Missing U2 diagnostic columns')
  for a in rows:
   for k in required-{'mode','stage','foot'}:a[k]=float(a[k]);assert math.isfinite(a[k]),k
   # New captures also have signed per-frame actor yaw. Keep support for the
   # earlier 0.4.21 format, but do not assume camera motion is a turn.
   a['gait']=a.get('gait') or 'R1'
   a['heading_delta_valid']=float(a.get('heading_delta_valid') or 0)
   a['heading_delta_deg']=float(a.get('heading_delta_deg') or 0)
   a['run_frames']=int(float(a.get('run_frames') or 33))
   a['potion_active']=float(a.get('potion_active') or 0)
   for k in ('heading_delta_deg','heading_delta_valid','potion_active'):assert math.isfinite(a[k])
   a['speed']=math.hypot(a['vx_m_s'],a['vz_m_s']);a['intent_valid']=math.hypot(a['intent_x'],a['intent_z'])>.5 and a['forward_fresh']>0
   a['mismatch']=abs(wrap(heading(a['intent_x'],a['intent_z'])-heading(a['vx_m_s'],a['vz_m_s']))) if a['intent_valid'] and a['velocity_valid'] and a['speed']>.1 else None
 return rows

def inspect(rows):
 runs=collections.defaultdict(list)
 for r in rows:runs[int(r['capture'])].append(r)
 result=[]
 for cap,seq in runs.items():
  assert all(b['time_s']>=a['time_s'] for a,b in zip(seq,seq[1:]))
  active=[r for r in seq if r['w'] and r['y'] and r['ground'] and not r['water'] and r['mode'] in ('free','rune')]
  # Accumulated actual native yaw in last 350ms. Avoid classifying a
  # large camera movement with no native turn call as a turn candidate.
  events=[];i=0
  while i<len(seq):
   x=seq[i];j=i
   while j>0 and x['time_s']-seq[j-1]['time_s']<=.35:j-=1
   window=seq[j:i+1];native_delta=sum(r['turn_observed_deg'] for r in window)
   delta=sum(r['heading_delta_deg'] if r['heading_delta_valid'] else r['turn_observed_deg'] for r in window)
   calls=sum(r['turn_calls'] for r in window)
   if calls>0 and abs(delta)>=90 and x['w'] and x['y'] and x['ground'] and not x['water']:
    k=i
    while k+1<len(seq) and seq[k+1]['time_s']-x['time_s']<=1.2:k+=1
    part=seq[j:k+1];valid=[r for r in part if r['velocity_valid']];intents=[r['mismatch'] for r in part if r['mismatch'] is not None]
    run_rows=[r for r in window if r['stage']=='run' and r['phase']>=0]
    entry=run_rows[0] if run_rows else window[0]
    pre=[r['speed'] for r in valid if r['time_s']<=x['time_s']]
    post=[r['speed'] for r in valid if r['time_s']>x['time_s']]
    heading_total=sum(r['heading_delta_deg'] if r['heading_delta_valid'] else r['turn_observed_deg'] for r in part);
    events.append({'row':i,'time_s':round(x['time_s'],3),'yaw_over_350ms_deg':round(delta,1),'native_observed_yaw_deg':round(native_delta,1),'yaw_total_deg':round(heading_total,1),'gait':entry['gait'],'potion_active':bool(entry['potion_active']),'run_frames':entry['run_frames'],'pre_max_speed_m_s':round(max(pre),3) if pre else None,'post_min_speed_m_s':round(min(post),3) if post else None,'native_turn_calls':int(calls),'direction':'right' if delta>0 else 'left','min_speed_m_s':round(min(r['speed'] for r in valid),3) if valid else None,'max_intent_mismatch_deg':round(max(intents),1) if intents else None,'brake_with_w':any(r['stage']=='brake' and r['w'] for r in part),'accel_with_w':any(r['stage']=='accel' and r['w'] for r in part),'foot':[r['foot'] for r in part if r['stage']=='brake' and r['foot']][:1],'obstruction_flag':any(r['blocked'] for r in part),'released_w':any(not r['w'] for r in part),'initial_phase':entry['phase']})
    i=k+1
   else:i+=1
  result.append({'capture':cap,'rows':len(seq),'eligible_rows':len(active),'native_forward_observed':sum(r['native_forward_calls'] for r in seq),'fresh_native_intent_fraction':round(sum(r['intent_valid'] for r in active)/max(1,len(active)),3),'native_turn_calls':int(sum(r['turn_calls'] for r in seq)),'valid_velocity_fraction':round(sum(r['velocity_valid'] for r in seq)/len(seq),3),'rapid_turns':events})
 return result
if __name__=='__main__':print(json.dumps(inspect(read(Path(sys.argv[1]))),indent=2))
