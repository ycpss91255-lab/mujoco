import json, sys
P = json.load(open(sys.argv[1])); pub = json.load(open(sys.argv[2]))
s = P['startWall']; ws = P['ws']
t = [(m['wall'] - s) / 1000 for m in ws]
q = [m['q'] for m in ws]
mov = [max(abs(a - b) for a, b in zip(q[i], q[i - 1])) > 1e-4 for i in range(1, len(q))]
mv = [t[i + 1] for i, x in enumerate(mov) if x]
r0 = [t[i + 1] for i, x in enumerate(mov) if x]
print(json.dumps({'pub_start_s': round((pub['pub_start_wall'] - s) / 1000, 2), 'pub_end_s': round((pub['pub_end_wall'] - s) / 1000, 2),
  'first_motion_s': round(mv[0], 2) if mv else None, 'last_motion_s': round(mv[-1], 2) if mv else None,
  'moving_frames_frac': round(sum(mov) / len(mov), 3),
  'robot_x0': q[0][0], 'robot_x1': q[-1][0], 'robot_dx_m': round(q[-1][0] - q[0][0], 4),
  'floor_pallet_x0': q[0][30], 'floor_pallet_x1': q[-1][30], 'floor_pallet_dx_m': round(q[-1][30] - q[0][30], 4),
  'rack_pallet_y': [q[0][10], q[-1][10]], 'simt': [ws[0]['simt'], ws[-1]['simt']]}))
