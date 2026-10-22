"""Bounded gauge/screen declaration analysis. Does not guess telemetry bindings."""
import json,math,zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

def declarations(archive):
    with zipfile.ZipFile(archive) as z:
        configs=[n for n in z.namelist() if n.casefold().endswith('/mojoconfig.xml') or n.casefold()=='mojoconfig.xml']
        if len(configs)>1:raise ValueError('Ambiguous instrument configuration')
        gauges={}
        if configs:
            if z.getinfo(configs[0]).file_size>1024*1024:raise ValueError('Instrument configuration exceeds limit')
            root=ET.fromstring(z.read(configs[0]))
            for gauge in root.iter('GaugeNormaliser'):
                name=gauge.get('Name','').casefold()
                if not name or name in gauges:raise ValueError('Missing/duplicate gauge declaration')
                points=[(float(p.attrib['In']),float(p.attrib['Out'])) for p in gauge.iter('Point')]
                if len(points)<2 or any(not math.isfinite(x+y) for x,y in points) or any(a[0]>=b[0] for a,b in zip(points,points[1:])):raise ValueError('Invalid gauge calibration')
                gauges[name]=points
        candidates=[n for n in z.namelist() if n.casefold().endswith('.modelbin') and '/interior/' in '/'+n.casefold() and any(k in n.casefold() for k in ('gauge','tach','speedo','display','nav_','screen'))]
        return dict(gauges=gauges,modelCandidates=candidates)

def stage(source,native,output):
    try:a,b=declarations(source),declarations(native)
    except (ValueError,KeyError,ET.ParseError) as exc:
        report=dict(status='UNSUPPORTED_INSTRUMENT_DECLARATIONS',reason=str(exc),sourceAccurate=False,runtimeVerified=False)
        output=Path(output);output.mkdir(parents=True,exist_ok=False);(output/'report.json').write_text(json.dumps(report,indent=2));return report
    report=dict(status='DECLARATIONS_ANALYSED_NO_RUNTIME_BINDING',source=a,native=b,exactControllerNames=sorted(set(a['gauges'])&set(b['gauges'])),unsupportedSourceControllers=sorted(set(a['gauges'])-set(b['gauges'])),sourceAccurate=False,runtimeVerified=False,limitations=['Matching names do not prove gauge units, bone axes or animation curve compatibility','Digital screen telemetry/render targets are not converted; filename candidates are not proof of display support'])
    output=Path(output);output.mkdir(parents=True,exist_ok=False);(output/'report.json').write_text(json.dumps(report,indent=2));return report
