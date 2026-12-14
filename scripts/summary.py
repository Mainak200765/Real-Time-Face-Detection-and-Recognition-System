"""Format a results.json file as a readable, reproducible summary."""
import json
import sys
from pathlib import Path

def render(data):
    lines = ['# Stored-image benchmark','']
    if 'lfw' in data:
        lfw = data['lfw']
        sample = lfw['raw']
        lines.extend(['## LFW identification','',
            f"From {sample['images']:,} images of {sample['identities']} people, the run used {sample['gallery']} gallery identities, {sample['genuine']} genuine probes and {sample['impostors']} stranger probes per mode.",
            '', 'A genuine probe fails if its nearest identity is wrong or its distance exceeds the threshold. A stranger passes if any gallery distance is within the threshold. Lower rates are better.',
            '', '| Threshold | Raw false rejection | Raw false acceptance | Both false rejection | Both false acceptance |',
            '|---:|---:|---:|---:|---:|'])
        for a,b in zip(lfw['raw']['curve'],lfw['both']['curve']):
            lines.append(f"| {a['threshold']:.2f} | {a['frr']:.1%} | {a['far']:.1%} | {b['frr']:.1%} | {b['far']:.1%} |")
        lines.extend(['','Both means CLAHE followed by non-local means on probes. Raw gallery photos stay unchanged.',''])
        for mode,d in lfw.items():
            message = f"- {mode.capitalize()} detector hit rate was {d['detector_hit_rate']:.1%}."
            if d['eer']:
                message += f" Estimated equal error rate was {d['eer']['rate']:.1%} near {d['eer']['threshold']:.3f}."
            lines.append(message)
        lines.extend(['','The historical report targets at most 5% false acceptance and 15% false rejection. Values observed here describe this split only. Tuning and testing on the same split does not validate a deployment threshold.',''])
    if 'timing' in data:
        t = data['timing']
        lines.extend(['## CPU timing','',f"Processing time per 320 × 240 image over {t['repetitions']} repetitions. The throughput excludes camera capture and screen updates.",'',
                      '| Stage | Mean ms | Standard deviation ms |','|---|---:|---:|'])
        for key,r in t['stages'].items():
            lines.append(f"| {key} | {r['mean']:.2f} | {r['std']:.2f} |")
        lines.extend(['',f"Raw throughput was {t['stages']['raw']['fps']:.2f} frames/s. With both filters it was {t['stages']['both']['fps']:.2f} frames/s.",''])
    if 'sweep' in data:
        lines.extend(['## One-photo brightness and noise study','',
            'Each cell gives mean distance and successful detections over attempts. Lower distance means a closer match to the original photo. This test does not measure generalization to new photos.','',
            '| Brightness | Noise | Raw | CLAHE | NLM | Both |','|---:|---:|---:|---:|---:|---:|'])
        rows = data['sweep']
        for i in range(0,len(rows),4):
            r = rows[i]
            cells = [f"{x['mean']:.3f} ({x['detected']}/{x['trials']})" if x['detected'] else 'No detection' for x in rows[i:i+4]]
            lines.append(f"| {r['beta']} | {r['sigma']} | "+' | '.join(cells)+' |')
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    src = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'docs/results/results.json'
    src.with_suffix('.md').write_text(render(json.loads(src.read_text())),encoding='utf-8')
