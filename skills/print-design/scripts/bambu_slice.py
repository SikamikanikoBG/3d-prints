"""Slice a 3MF with the Bambu Studio command line, using the installed system presets, and report grams/time.

Resolves the preset 'inherits' chain into complete JSON files (the CLI needs full presets), applies overrides,
slices every plate and writes a Bambu project 3MF that opens sliced in Bambu Studio and can be sent to the printer.

usage:
  python bambu_slice.py in.3mf out_dir [--printer "Bambu Lab P2S 0.4 nozzle"]
         [--process "0.24mm Standard @BBL P2S"] [--filament "Bambu PETG HF @BBL P2S 0.4 nozzle"]
         [--bed "Textured PEI Plate"] [--set wall_loops=3 --set sparse_infill_density=12% ...]

Windows default paths; set BAMBU_EXE / BAMBU_SYSTEM to override.
Exit code 0 only if the slicer reports success (it refuses e.g. 'G-code conflicts' when parts are too close).
"""
import argparse, json, os, subprocess, sys, tempfile

EXE = os.environ.get('BAMBU_EXE', r'C:\Program Files\Bambu Studio\bambu-studio.exe')
SYS = os.environ.get('BAMBU_SYSTEM', os.path.join(os.environ.get('APPDATA', ''), 'BambuStudio', 'system', 'BBL'))


def index(kind):
    d = {}
    for root, _, files in os.walk(os.path.join(SYS, kind)):
        for f in files:
            if f.endswith('.json'):
                try:
                    j = json.load(open(os.path.join(root, f), encoding='utf8'))
                except Exception:
                    continue
                if 'name' in j:
                    d[j['name']] = j
    return d


def flat(kind, name):
    idx, chain = index(kind), []
    if name not in idx:
        sys.exit(f'preset not found: {kind}/{name}')
    while name:
        chain.append(idx[name]); name = idx[name].get('inherits')
    out = {}
    for j in reversed(chain):
        out.update(j)
    out.pop('inherits', None)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out_dir')
    ap.add_argument('--printer', default='Bambu Lab P2S 0.4 nozzle')
    ap.add_argument('--process', default='0.24mm Standard @BBL P2S')
    ap.add_argument('--filament', default='Bambu PETG HF @BBL P2S 0.4 nozzle')
    ap.add_argument('--bed', default='Textured PEI Plate')
    ap.add_argument('--set', action='append', default=[], help='process override key=value')
    a = ap.parse_args()
    tmp = tempfile.mkdtemp()
    m, p, f = flat('machine', a.printer), flat('process', a.process), flat('filament', a.filament)
    for kv in a.set:
        k, v = kv.split('=', 1)
        old = p.get(k)
        p[k] = [v] * len(old) if isinstance(old, list) else v
    p['name'] = a.process + ' (custom)'
    paths = []
    for name, cfg in (('machine', m), ('process', p), ('filament', f)):
        path = os.path.join(tmp, name + '.json'); json.dump(cfg, open(path, 'w', encoding='utf8'), indent=1); paths.append(path)
    os.makedirs(a.out_dir, exist_ok=True)
    out = os.path.splitext(os.path.basename(a.src))[0] + '_sliced.3mf'
    subprocess.run([EXE, '--load-settings', paths[0] + ';' + paths[1], '--load-filaments', paths[2],
                    '--curr-bed-type', a.bed, '--arrange', '0', '--orient', '0', '--slice', '0',
                    '--outputdir', a.out_dir, '--export-3mf', out, os.path.abspath(a.src)], capture_output=True, text=True)
    res = os.path.join(a.out_dir, 'result.json')
    j = json.load(open(res))
    print(j.get('error_string'))
    for pl in j.get('sliced_plates', []):
        g = sum(x['total_used_g'] for x in pl['filaments'])
        print(f"plate {pl['id']}: {g:.1f} g, {pl['main_predication'] / 60:.0f} min")
    for fn in os.listdir(a.out_dir):
        if fn.endswith('.gcode') or fn == 'result.json':
            os.remove(os.path.join(a.out_dir, fn))
    print('->', os.path.join(a.out_dir, out))
    sys.exit(0 if str(j.get('error_string', '')).startswith('Success') else 1)


if __name__ == '__main__':
    main()
