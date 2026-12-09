"""Sound for UGC-3 «100 000 ₸ — заявок ноль». python3 mix3.py <cut.mov> <out.wav>
Loud voice (as in mix2) + music-v3 ducked under it + SFX on every graphic beat, -13 LUFS."""
import sys, subprocess, os
src, out = sys.argv[1:3]
# src may be a DeepFilterNet-cleaned voice wav (deep-filter -D -a 35); then skip the ffmpeg denoiser
NR = '' if os.environ.get('DENOISED') else 'afftdn=nf=-25,'
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')
END = 18.8
SFX = [('whoosh', 0.0, .5), ('coins', 0.09, .7), ('impact', 1.81, .75), ('impact', 2.17, .45), ('whoosh', 3.25, .45),
       ('whoosh', 3.6, .25), ('impact', 4.57, .55), ('trailer/sfx-cock', 4.99, .6)] + \
      [('ping', t, .45) for t in (5.65, 6.45, 7.21, 7.65, 8.29)] + \
      [('pop', 7.97, .5), ('whoosh', 8.7, .45)] + [('pop', t, .55) for t in (9.75, 10.23, 11.15)] + \
      [('marker', 11.71, .35), ('whoosh', 12.9, .35)] + [('ping', t, .55) for t in (12.95, 13.25, 13.67)] + \
      [('whoosh', 14.2, .45), ('marker', 14.85, .35), ('pop', 15.39, .45), ('whoosh', 16.15, .5),
       ('impact', 17.53, .5)] + [('pop', t, .45) for t in (18.05, 18.21, 18.37)]
ins = ['-i', src, '-i', f'{A}/music-v3.mp3']
fc = ['[0:a]aformat=channel_layouts=stereo,highpass=f=90,%sacompressor=threshold=-24dB:ratio=4:attack=4:release=100:makeup=8,equalizer=f=3000:t=q:w=1.2:g=4,equalizer=f=180:t=q:w=1:g=2,volume=1.6,apad,atrim=0:%s,asplit=2[voice][sc]' % (NR, END),
      '[1:a]atrim=0:%s,volume=0.24,afade=t=in:d=0.3,afade=t=out:st=%s:d=0.8[m0]' % (END, END - 0.8),
      '[m0][sc]sidechaincompress=threshold=0.03:ratio=8:attack=10:release=300[mus]']
for k, (n, t, v) in enumerate(SFX):
    f = f'{A}/{n}.mp3' if '/' in n else f'{A}/sfx-{n}.mp3'
    ins += ['-i', f]
    fc.append(f'[{k+2}:a]aformat=channel_layouts=stereo,volume={v*0.6:.2f},adelay={int(t*1000)}:all=1[s{k}]')
fc.append('[voice][mus]' + ''.join(f'[s{k}]' for k in range(len(SFX))) +
          f'amix=inputs={2+len(SFX)}:normalize=0,atrim=0:{END},alimiter=limit=0.95,loudnorm=I=-13:TP=-1.0:LRA=9[o]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '[o]', '-ar', '48000', out], check=True)
print('mix3 ok')
