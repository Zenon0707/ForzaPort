"""Bounded desktop feedback with complete logs retained outside sealed packages."""
import json
from datetime import datetime
from pathlib import Path
from json_digest import summarise,short

PROGRESS_REPORTS={
    "experimental-steering-report.json":"Experimental drift/steering limits staged; rear-steer physics is not implemented",
    "digital-gauges/report.json":"Native digital-layout fallback report available; source UI design not reproduced",
    "analog-gauges/report.json":"Native analogue telemetry adaptation report available; digital displays separate",
    "instruments/report.json":"Dial/screen declarations analysed; runtime mapping is not yet implemented",
    "surface-mapping/report.json":"Source dirt/splatter participation report available",
    "ambient-occlusion/report.json":"Source AO adaptation report available",
    "pi-report.json":"Source/catalogue PI provenance available; owned PI unmeasured",
    "source-stock-report.json":"Stock physics report available",
    "category-report.json":"Source category translation report available",
    "driver-placement-report.json":"Driver alignment report available",
    "upgrade-report.json":"Upgrade report available",
    "steering-animation/binding/report.json":"Steering geometry report available",
    "cabin-locators/report.json":"Cockpit locator report available",
    "cabin-finishes/finish-report.json":"Interior finish report available",
    "conversion-coverage.json":"Feature coverage report available",
    "validation.json":"Package validation report available",
}


def new_progress(output,seen):
    rows=[]
    if not output:return rows
    batch=Path(output)/"batch-report.json"
    if batch.is_file():
        try:
            report=read_report(batch);jobs=report.get('jobs',[]);key='batch:'+str(len(jobs))
            if key not in seen:
                seen.add(key);rows.append(f"Queue: {len(jobs)}/{report.get('totalJobs',len(jobs))} jobs finished; successful outputs preserved.")
        except (OSError,ValueError):pass
    for name,label in PROGRESS_REPORTS.items():
        path=Path(output)/name
        if name not in seen and path.is_file() and path.stat().st_size:
            seen.add(name);rows.append(label)
    return rows


BUILD_MODULES={"batch_build","convert_car","fh5_preview","archive_inspect"}
REPORTS=("category-report.json","driver-placement-report.json","conversion-coverage.json","preview-report.json","cabin-locators/report.json",
         "steering-animation/report.json","source-stock-report.json","upgrade-report.json","validation.json")


def read_report(path):
    if path.stat().st_size>16*1024*1024:raise ValueError("Report exceeds 16 MiB summary limit; see original file")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def feature_lines(coverage):
    features=coverage.get("features",{})
    if not isinstance(features,dict):raise ValueError("Invalid feature report")
    labels={"category":"Vehicle category", "wheels":"Wheels","driver":"Driver placement","displays":"Dashboard/screens","animations":"Animations", "registration":"Registration", "name":"Name", "autoshow":"Autoshow",
            "geometry":"Body geometry", "materials":"Materials", "interior":"Interior", "powertrain":"Powertrain",
            "handling":"Handling", "pi":"PI/class", "mirrors":"Mirrors", "lights":"Lights",
            "mechanicalUpgrades":"Mechanical upgrades", "visualUpgrades":"Visual upgrades",
            "factoryColours":"Factory colours", "vinylMasks":"Vinyl masks", "dirtMapping":"Dirt mapping", "thumbnails":"Thumbnails", "audio":"Audio"}
    rows=[]
    # Put the common problem areas first, before the successful registration details.
    priority=("category","wheels","driver","displays","animations")
    for name in [*priority,*[n for n in features if n not in priority]]:
        item=features.get(name)
        if not isinstance(item,dict):continue
        state=str(item.get("status","UNKNOWN"))
        words={"DONOR_RETAINED":"donor retained; source mapping unavailable", "UNIMPLEMENTED":"needs work","PARTIAL":"partly converted; test required",
               "APPROXIMATION":"approximation; test required",
               "STAGED_RUNTIME_UNPROVEN":"built; gameplay not verified"}.get(state,state)
        evidence=item.get("evidence")
        rows.append(labels.get(name,name)+": "+words+(". "+short(evidence,180) if evidence else ""))
    return rows


def summarise_operation(module,returncode,output=None,stdout="",stderr=""):
    rows=[("Build finished in staging; nothing installed." if module in BUILD_MODULES else "Operation completed.") if returncode==0 else "Operation failed; review the saved full log."]
    output=Path(output) if output else None
    if module=="batch_build" and output and (output/"batch-report.json").is_file():
        rows=["Queue finished; successful outputs preserved. Nothing installed."]
        report=read_report(output/"batch-report.json"); jobs=report.get("jobs",[])
        rows+=[f"Queue: {sum(j.get('status')=='BUILT_RUNTIME_UNPROVEN' for j in jobs)}/{len(jobs)} packages built.",
               "Independent incremental packages; Add Car rebases each against the current recipient. No combined batch install action."]
        rows += ["Failed: "+Path(j['archive']).name+". "+short(j.get('error','')) for j in jobs if j.get('status')=='FAILED'][:8]
        return "\n".join(rows)

    if output and output.is_dir() and module in BUILD_MODULES:
        coverage=output/"conversion-coverage.json"
        if coverage.is_file():
            try:rows+=feature_lines(read_report(coverage))
            except (OSError,ValueError,TypeError,AttributeError) as error:rows.append("Feature summary unavailable: "+short(error))
        elif module=="fh5_preview":
            rows += ["FH5 preview: native donor physics, wheels and driver clips retained.",
                     "Materials/animations are partial; this is not a complete source-car conversion."]
        elif module=="archive_inspect":rows.append("Inspection only: no playable package or registration created.")
        else:rows.append("Feature report absent; conversion completeness is unknown.")
        for name in REPORTS:
            path=output/name
            if not path.is_file() or name=="conversion-coverage.json":continue
            try:rows += [name+": "+"; ".join(summarise(read_report(path))[:4])]
            except (OSError,ValueError,TypeError,AttributeError) as error:rows.append(name+": summary unavailable ("+short(error)+")")
    if returncode:
        causes=[line for line in (stdout+'\n'+stderr).splitlines() if 'Unhandled exception.' in line]
        if causes:rows.append('Helper error: '+short(causes[-1],400))
        tail=(stdout+"\n"+stderr).strip().splitlines()[-12:]
        rows += ["Error detail:",*[short(line,240) for line in tail]]
    elif module not in BUILD_MODULES:
        rows += [short(line,240) for line in (stdout+"\n"+stderr).strip().splitlines()[-8:]]
    return "\n".join(rows[:60])


def save_feedback(module,result,output=None,log_root=None,log_label=None):
    # Never put mutable logs inside the sealed payload/package.
    folder=Path(output)/"logs" if output and Path(output).is_dir() and module in BUILD_MODULES else Path(log_root or Path.home()/"Documents/Codex/ForzaPort Logs")
    folder.mkdir(parents=True,exist_ok=True)
    import re
    label=re.sub(r"[^A-Za-z0-9_-]+","_",log_label or module)[:120]
    stem=datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")+"-"+label
    log=folder/(stem+".log");log.write_text((result.stdout or "")+"\n[stderr]\n"+(result.stderr or ""),encoding="utf-8")
    summary=summarise_operation(module,result.returncode,output,result.stdout or "",result.stderr or "")
    if log_label:summary="Operation: "+log_label+"\n"+summary
    summary+="\nFull log: "+str(log)
    (folder/(stem+".summary.txt")).write_text(summary+"\n",encoding="utf-8")
    return summary
