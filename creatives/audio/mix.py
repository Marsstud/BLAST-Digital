#!/usr/bin/env python3
"""Сведение: озвучка (по фразам) + музыка с дакингом под голос + SFX → вклеивается в MP4.
python3 audio/mix.py timing   — записать тайминги сцен (video/*.timing.js) из plan.json
python3 audio/mix.py mix      — свести звук и собрать out/*.mp4 (видео уже отрендерено render.js)"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'audio'); OUT = os.path.join(ROOT, 'out')
plan = {k: v for k, v in json.load(open(os.path.join(A, 'plan.json'))).items() if not k.startswith('_')}

def timing():
    for name, p in plan.items():
        with open(os.path.join(ROOT, 'video', name + '.timing.js'), 'w') as f:
            f.write('window.RETIME=%s;\n' % json.dumps(p['scenes']))
        print('timing', name, p['scenes'][-1][1], 's')

def mix(name):
    p = plan[name]; dur = p['scenes'][-1][1]
    ins, f = [], []
    def add(path): ins.extend(['-i', os.path.join(A, path)]); return len(ins)//2 - 1
    vo = add(p['vo']); mu = add(p['music'])
    # озвучка: режем фразы и ставим на место
    labels = []
    for i, (s, e, at) in enumerate(p['vo_segments']):
        f.append(f'[{vo}:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={e-s-0.06:.2f}:d=0.06,adelay={int(at*1000)}:all=1[v{i}]')
        labels.append(f'[v{i}]')
    f.append(f'{"".join(labels)}amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{dur},'
             'highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,volume=1.6,asplit=2[vo][vokey]')
    # музыка: громкость, затухание в конце, дакинг под голос
    f.append(f'[{mu}:a]aloop=loop=-1:size=2e9,atrim=0:{dur},volume={p["music_vol"]},'
             f'afade=t=in:d=0.3,afade=t=out:st={dur-1.6:.2f}:d=1.6[mu0]')
    f.append('[mu0][vokey]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[mu]')
    # эффекты
    fx = []
    for j, (file, at, vol) in enumerate(p['sfx']):
        k = add(file)
        f.append(f'[{k}:a]volume={vol},adelay={int(at*1000)}:all=1[s{j}]'); fx.append(f'[s{j}]')
    f.append(f'[vo][mu]{"".join(fx)}amix=inputs={2+len(fx)}:normalize=0,atrim=0:{dur},'
             'alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=11[out]')
    wav = os.path.join(A, name + '.mix.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *ins, '-filter_complex', ';'.join(f),
                    '-map', '[out]', '-ar', '48000', '-ac', '2', wav], check=True)
    silent = os.path.join(OUT, name + '.mp4'); final = os.path.join(OUT, name + '.sound.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', final], check=True)
    os.replace(final, silent); print('mixed', silent)

if __name__ == '__main__':
    if sys.argv[1] == 'timing': timing()
    else: [mix(n) for n in plan if len(sys.argv) < 3 or sys.argv[2] in n]
