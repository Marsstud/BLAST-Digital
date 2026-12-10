"""Sound mix for the trailer. python3 mix.py <aud_dir> <actor.mov> <out.wav>
aud_dir: vo1.mp3 (narrator), music.mp3, braam/boom/cock/wind/fire.mp3 (ElevenLabs); ping/pop/whoosh/impact from ../audio."""
import sys, subprocess, os
A, actor, out = sys.argv[1:4]
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')
END = 23.4
VO = [(0.20, 4.05, 0.06), (4.10, 6.20, 3.86), (6.60, 8.45, 5.78), (9.20, 11.15, 11.42), (11.85, 15.12, 19.56)]
ACT = [(0.15, 3.95, 7.70), (13.62, 15.47, 14.00), (15.42, 19.17, 15.85)]
notif = [14.15 + i * 0.16 * 0.9 ** i for i in range(7)]
SFX = [(f'{A}/fire.mp3', 0.0, 0.45), (f'{A}/wind.mp3', 3.85, 0.8), (f'{A}/braam.mp3', 7.12, 1.0), (f'{A}/boom.mp3', 7.15, 0.85)] + \
      [(f'{A}/cock.mp3', t - 0.05, 0.75) for t in (11.95, 12.33, 12.71, 13.09, 13.47)] + \
      [(f'{LIB}/sfx-ping.mp3', t, 0.3) for t in notif] + \
      [(f'{A}/boom.mp3', 15.2, 0.5), (f'{LIB}/sfx-whoosh.mp3', 15.75, 0.5), (f'{LIB}/sfx-pop.mp3', 18.0, 0.6),
       (f'{A}/braam.mp3', 19.45, 0.75), (f'{LIB}/sfx-impact.mp3', 22.3, 0.5), (f'{LIB}/sfx-whoosh.mp3', 5.8, 0.35)]
ins, fc, lab = [], [], []
def inp(path):
    ins.extend(['-i', path]); return len(ins) // 2 - 1
v = inp(f'{A}/vo1.mp3')
for k, (a, b, at) in enumerate(VO):
    fc.append(f'[{v}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={b-a-0.06}:d=0.06,adelay={int(at*1000)}:all=1[vo{k}]')
x = inp(actor)
for k, (a, b, at) in enumerate(ACT):
    fc.append(f'[{x}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,highpass=f=90,afftdn=nf=-25,'
              f'acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=4,afade=t=in:d=0.03,afade=t=out:st={b-a-0.05}:d=0.05,adelay={int(at*1000)}:all=1[ac{k}]')
voices = [f'[vo{k}]' for k in range(len(VO))] + [f'[ac{k}]' for k in range(len(ACT))]
fc.append(''.join(voices) + f'amix=inputs={len(voices)}:normalize=0,aformat=channel_layouts=stereo,asplit=3[voice][sc][sc2]')
m = inp(f'{A}/music.mp3')
fc.append(f'[{m}:a]atrim=4.75,asetpts=PTS-STARTPTS,volume=0.55,afade=t=out:st=18.6:d=0.7[mus0]')
fc.append('[mus0][sc]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=300[mus]')
for k, (path, at, vol) in enumerate(SFX):
    i = inp(path)
    tail = ',afade=t=out:st=0.45:d=0.6' if 'braam' in path else ''
    fc.append(f'[{i}:a]aformat=channel_layouts=stereo,volume={vol}{tail},adelay={int(at*1000)}:all=1[s{k}]')
fc.append(''.join(f'[s{k}]' for k in range(len(SFX))) + f'amix=inputs={len(SFX)}:normalize=0[sfx0]')
fc.append('[sfx0][sc2]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[sfx]')
fc.append('[voice][mus][sfx]' +
          f'amix=inputs=3:normalize=0,atrim=0:{END},alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=11[out]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '[out]', '-ar', '48000', out], check=True)
print('mix ok')
