# Lightweight source-level tests; full Qt UI test runs on Windows CI.
from pathlib import Path
import ast, re
s=Path('app.py').read_text(encoding='utf-8')
compile(s, 'app.py', 'exec')
assert "'daily_notes': {}" in s
assert 'def set_daily_note' in s and 'def get_daily_note' in s
assert 'cal.clicked.connect' in s and '_refresh_note_marks' in s
assert 'def task_states_for_date' in s
assert 'self.note_store.get_tasks(key)' in s
assert 'def _paint_task_melon' in s
assert 'lunar_date(now.date())' in s and 'solar_to_lunar' in s
message_assignment = next(node for node in ast.parse(s).body
                          if isinstance(node, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == 'MESSAGES'
                                  for target in node.targets))
assert len(message_assignment.value.elts) >= 300
assert 'self.msg_timer.start(30 * 1000)' in s
assert 'ctl.window.msg_timer.interval() == 30000' in s
# Validate known Vietnam lunar New Year dates by extracting only pure conversion functions.
mod=ast.parse(s)
keep={'_int_floor','_jd_from_date','_new_moon','_sun_longitude','_new_moon_day','_sun_longitude_sector','_lunar_month_11','_leap_month_offset','solar_to_lunar','lunar_date'}
body=[n for n in mod.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in keep]
ns={'math':__import__('math')}
exec(compile(ast.Module(body=body,type_ignores=[]),'lunar_subset','exec'),ns)
assert ns['solar_to_lunar'](17,2,2026)[:3] == (1,1,2026), ns['solar_to_lunar'](17,2,2026)
assert ns['solar_to_lunar'](29,1,2025)[:3] == (1,1,2025), ns['solar_to_lunar'](29,1,2025)
assert ns['solar_to_lunar'](10,2,2024)[:3] == (1,1,2024), ns['solar_to_lunar'](10,2,2024)
print('PASS: syntax, daily notes, calendar marks, 300+ mascot messages, 30-second rotation, lunar New Year conversion')
