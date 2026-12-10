"""Sound for UGC-1 «Таргет под ключ». python3 mix1.py <voice: b.mov or DeepFilterNet wav> <out.wav>
Voice + music-v1 ducked under it + SFX on graphic beats, -14 LUFS. DENOISED=1 skips the ffmpeg denoiser."""
import sys, subprocess, os
src, out = sys.argv[1:3]
NR = '' if os.environ.get('DENOISED') else 'afftdn=nf=-25,'
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')
END = 20
SFX = [("whoosh", 3.92, .35), ("impact", 3.38, .4), ("whoosh", 5.48, .3), ("whoosh", 12.0, .3), ("whoosh", 15.46, .35)]
SFX += [("pop", t, .45) for t in (5.52, 6.52, 7.00, 8.08, 8.68, 9.96, 11.0)]
SFX += [("ping", t, .35) for t in (13.9, 14.3, 14.84)]
ins = ["-i", src, "-i", f"{A}/music-v1.mp3"]
fc = [f"[0:a]aresample=48000,highpass=f=80,{NR}acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=4,apad=whole_dur={END},asplit=2[vo][sc]",
      f"[1:a]aresample=48000,atrim=0:{END},volume=0.16,afade=t=in:d=0.6,afade=t=out:st={END-1.2}:d=1.2[m0]",
      "[m0][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[mus]"]
for i, (n, t, v) in enumerate(SFX):
    ins += ["-i", f"{A}/sfx-{n}.mp3"]
    fc.append(f"[{i+2}:a]aresample=48000,volume={v},adelay={int(t*1000)}:all=1[s{i}]")
fc.append("[vo][mus]" + "".join(f"[s{i}]" for i in range(len(SFX))) +
          f"amix=inputs={2+len(SFX)}:normalize=0:duration=first,alimiter=limit=0.95,loudnorm=I=-14:TP=-1:LRA=9[out]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[out]", "-t", str(END), "-ar", "48000", out], check=True)
print("mix1 ok")
