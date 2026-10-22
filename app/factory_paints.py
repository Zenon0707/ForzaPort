"""Source palette extraction with deterministic native solid-finish flattening."""
from palette_adapter import stage_palette

def stage(source_zip,native_zip,source_materials,native_materials,own,output,tool,db,car_id,media):
 report=stage_palette(source_zip,native_zip,source_materials,native_materials,None,own,output,tool,db,car_id,media,primary_mask=1)
 return report|dict(defaultFinish='native_gloss',sourceFinishReproduced=False,policy='Source palette order/base RGB preserved; finishes flattened to the default glossy native solid paint. Colour classes use nearest native preview RGB. Metallic/pearl/special finishes are approximated, not reproduced.',recipeRequired=False)
