"""Reviewed factory finish policies; unknown cars require an explicit recipe plan."""
from pathlib import Path
import json
from palette_adapter import stage_palette

def stage(source_zip,native_zip,source_materials,native_materials,own,output,tool,db,car_id,media):
 profiles=json.loads(Path(__file__).with_name('factory-paint-profiles.json').read_text())
 key=Path(source_zip).stem
 if key not in profiles:raise ValueError('Factory finish policy missing; supply an explicit palette adapter plan or explicitly skip factory paints')
 report=stage_palette(source_zip,native_zip,source_materials,native_materials,profiles[key]['recipes'],own,output,tool,db,car_id,media,primary_mask=1)
 return report|dict(policy=profiles[key]['policy'])
