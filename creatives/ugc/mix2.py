"""Sound for UGC-2 «Не буду объяснять» (dynamic cut). python3 mix2.py <cut.mov> <out.wav>
Voice (cleaned) + music-v3 (≈117 bpm, ducked under voice) + SFX on every graphic hit, -14 LUFS."""
import sys, subprocess, os
src, out = sys.argv[1:3]
NR = '' if os.environ.get('DENOISED') else 'afftdn=nf=-25,'  # DENOISED=1: src is a DeepFilterNet wav
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')
END = 18.0
SFX = [('whoosh', 0.0, .55), ('impact', 2.67, .7), ('whoosh', 2.15, .25), ('whoosh', 3.30, .45), ('impact', 3.39, .5),
       ('whoosh', 4.42, .5)] + [('pop', t, .55) for t in (5.28, 6.24, 7.04, 7.52, 8.16)] + \
      [('whoosh', 8.66, .25), ('pop', 9.92, .6)] + [('ping', t, .5) for t in (11.92, 12.18, 12.40)] + \
      [('whoosh', 12.9, .55), ('impact', 15.24, .6), ('whoosh', 16.04, .25), ('marker', 13.6, .4)]
ins = ['-i', src, '-i', f'{A}/music-v3.mp3']
fc = ['[0:a]aformat=channel_layouts=stereo,highpass=f=90,%sacompressor=threshold=-24dB:ratio=4:attack=4:release=100:makeup=8,equalizer=f=3000:t=q:w=1.2:g=4,equalizer=f=180:t=q:w=1:g=2,volume=1.6,apad,atrim=0:%s,asplit=2[voice][sc]' % (NR, END),
      '[1:a]atrim=0:%s,volume=0.24,afade=t=in:d=0.3,afade=t=out:st=%s:d=0.8[m0]' % (END, END - 0.8),
      '[m0][sc]sidechaincompress=threshold=0.03:ratio=8:attack=10:release=300[mus]']
for k, (n, t, v) in enumerate(SFX):
    ins += ['-i', f'{A}/sfx-{n}.mp3']
    fc.append(f'[{k+2}:a]aformat=channel_layouts=stereo,volume={v*0.6:.2f},adelay={int(t*1000)}:all=1[s{k}]')
fc.append('[voice][mus]' + ''.join(f'[s{k}]' for k in range(len(SFX))) +
          f'amix=inputs={2+len(SFX)}:normalize=0,atrim=0:{END},alimiter=limit=0.95,loudnorm=I=-13:TP=-1.0:LRA=9[o]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '[o]', '-ar', '48000', out], check=True)
print('mix2 ok')
