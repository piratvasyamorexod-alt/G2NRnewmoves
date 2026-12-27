from pathlib import Path
import tempfile,csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/authoring/U2'))
from analyze_u2_trace import read,inspect
# Actor yaw changed 180 degrees in six samples even if native hook sees
# the RotateWorld call outside its own stack. Actual native calls, W and
# grounded state are still required; camera-only turn must not trigger.
columns='time_s,vx_m_s,vz_m_s,intent_x,intent_z,phase,mode,w,y,ground,water,blocked,load,stage,foot,capture,game_ms,dt_game_s,velocity_valid,native_forward_calls,forward_fresh,heading_deg,turn_calls,turn_native_deg,turn_observed_deg,gait,run_frames,heading_delta_deg,heading_delta_valid,potion_active'.split(',')
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'trace.csv'
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,columns);w.writeheader()
  for cap in (1,2):
   for i in range(70):
    phase=i%32;turn=5<=i<11;native=turn and cap==1
    row=dict.fromkeys(columns,0)
    row.update(time_s=cap*10+i*.02,vz_m_s=5.2,intent_z=1,phase=phase,mode='free',w=1,y=1,ground=1,stage='run',foot='',capture=cap,game_ms=i*20,dt_game_s=.02,velocity_valid=1,native_forward_calls=1,forward_fresh=1,turn_calls=int(native),turn_native_deg=30 if native else 0,turn_observed_deg=0,gait='R1B',run_frames=33,heading_delta_deg=30 if turn else 0,heading_delta_valid=1)
    w.writerow(row)
 r=inspect(read(p))
 assert r[0]['rapid_turns'] and r[0]['rapid_turns'][0]['gait']=='R1B'
 assert r[0]['rapid_turns'][0]['yaw_total_deg']==180
 assert not r[1]['rapid_turns']
 print('U2 analyzer: actor heading, native calls and camera-only rejection verified')
