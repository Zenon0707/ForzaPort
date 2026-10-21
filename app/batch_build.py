"""Bounded sequential build queue using the same FH6 backend as Single car.

Outputs are independent baseline-specific packages, not a merged batch installer.
No shared database is mutated. The installer refuses stale baselines after an install.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
from manufacturer_adapter import text as localized
from roster_plan import locate, MOUNT
from workshop_request import prepare
from worker_process import run as worker


def run(values, archives, output, execute=worker):
    out = Path(output).resolve()
    if out.exists():
        raise FileExistsError('Use a fresh queue folder')
    if values.get('sourceGame', 'FH6') != 'FH6':
        raise ValueError('This conversion queue currently supports FH6 only')
    paths = [Path(p).resolve() for p in archives]
    if not paths or len(paths) != len(set(paths)):
        raise ValueError('Choose one or more distinct source archives')
    root = locate(values['game']); mount = root / MOUNT
    baseline = mount / 'mediapc/stripped/gamedbRC.slt'
    if not baseline.is_file():
        baseline = mount / 'media/stripped/gamedbRC.slt'
    with closing(sqlite3.connect(baseline.as_uri() + '?mode=ro', uri=True)) as db:
        first = db.execute('SELECT coalesce(max(Id),0)+1 FROM Data_Car').fetchone()[0]
    out.mkdir(parents=True)
    report = dict(schemaVersion=1, status='BUILDING', jobs=[], totalJobs=len(paths), installationReady=False,
                  limits=['Independent baseline-specific packages; no combined database/install package',
                          'Car IDs are reserved within this queue; upgrade namespaces are package-local',
                          'Installing one package changes the baseline: rebuild/rebase remaining packages before installation',
                          'No installation, game launch or shared database mutation'])
    report_path = out / 'batch-report.json'
    def save():
        temp=report_path.with_suffix('.tmp');temp.write_text(json.dumps(report,indent=2),encoding='utf-8');temp.replace(report_path)
    for index, archive in enumerate(paths):
        job = dict(index=index, archive=str(archive), carId=first + index, status='FAILED')
        folder = out / ('job-' + str(index + 1))
        try:
            with closing(sqlite3.connect(Path(values['database']).resolve().as_uri() + '?mode=ro', uri=True)) as source:
                source.row_factory = sqlite3.Row
                rows = source.execute('SELECT * FROM Data_Car WHERE lower(MediaName)=lower(?)', (archive.stem,)).fetchall()
                if len(rows) != 1:
                    raise ValueError('Source archive must resolve to one vehicle')
                car = dict(rows[0])
            locale = Path(values['materials']).resolve().parents[2] / 'stripped/stringtables/EN.zip'
            name = localized(locale, 'Data_Car', car['DisplayName'])
            media = ('FP_' + re.sub('[^A-Za-z0-9_]', '_', archive.stem))[:54] + '_' + str(first + index)
            request = prepare(values | dict(mode='build', archive=str(archive), name=name,
                                            media=media, output=str(folder), donor=None))
            args = [*request['args'], '--car-id', str(first + index)]
            print(f'Job {index+1}/{len(paths)}: converting {archive.stem}', flush=True)
            result = execute(request['module'], args, capture_output=True)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / 'queue-worker.log').write_text((result.stdout or '') + '\n' + (result.stderr or ''), encoding='utf-8')
            if result.returncode:
                details=[line.strip() for line in ((result.stderr or '')+'\n'+(result.stdout or '')).splitlines() if line.startswith(('ValueError:', 'NotImplementedError:', 'RuntimeError:'))]
                raise RuntimeError(details[-1][:500] if details else 'Conversion failed; see job log and feature reports')
            job.update(status='BUILT_RUNTIME_UNPROVEN', package=request['package'])
        except Exception as exc:
            job['error'] = str(exc)
        report['jobs'].append(job)
        save()
        print(f'Job {index+1}/{len(paths)}: {job["status"]}', flush=True)
    report['status'] = 'FINISHED_WITH_FAILURES' if any(j['status'] == 'FAILED' for j in report['jobs']) else 'STAGED_RUNTIME_UNPROVEN'
    save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); request = json.loads(args.request.read_text(encoding='utf-8'))
    result = run(request['values'], request['archives'], args.output)
    return 1 if result['status'] == 'FINISHED_WITH_FAILURES' else 0


if __name__ == '__main__':
    raise SystemExit(main())
