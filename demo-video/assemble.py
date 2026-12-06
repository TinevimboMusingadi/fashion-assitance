import json,wave,subprocess,glob,numpy as np
st=json.load(open('starts.json')); vo=json.load(open('vo.json')); cuts=sorted(st['__cuts']); total=st['__total']
# keep-intervals = complement of cuts
keep=[];p=0.0
for a,b in cuts:
    keep.append((p,a)); p=b
keep.append((p,total))
def newt(t):
    off=0
    for a,b in cuts:
        if t>=b: off+=b-a
        elif t>a: off+=t-a
    return t-off
newtotal=newt(total)
# voice track
SR=24000; buf=np.zeros(int((newtotal+1)*SR),dtype=np.float32)
caps=[]
for k,v in vo.items():
    w=wave.open(v['file']); x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
    t=newt(st[k]); i=int(t*SR); buf[i:i+len(x)]+=x
    words=v['text'].split(); n=max(1,round(len(words)/9)); per=len(words)/n; dur=v['dur']
    for j in range(n):
        seg=words[int(j*per):int((j+1)*per)]
        caps.append((t+dur*j/n, t+dur*(j+1)/n-0.05, ' '.join(seg)))
pk=np.abs(buf).max(); buf=buf/pk*0.9 if pk>0.9 else buf
with wave.open('voice.wav','wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((buf*32767).astype(np.int16).tobytes())
def ts(t): h=int(t//3600);m=int(t%3600//60);s=t%60; return f"{h:02d}:{m:02d}:{s:06.3f}".replace('.',',')
open('captions.srt','w').write(''.join(f"{i+1}\n{ts(a)} --> {ts(b)}\n{txt}\n\n" for i,(a,b,txt) in enumerate(caps)))
rec=glob.glob('rec/*.webm')[0]
parts=''.join(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}];" for i,(a,b) in enumerate(keep))
fc=parts+''.join(f"[v{i}]" for i in range(len(keep)))+f"concat=n={len(keep)}:v=1:a=0,fps=30,scale=1920:1080:flags=lanczos,subtitles=captions.srt:force_style='FontName=Arial,FontSize=15,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&HC0000000,BorderStyle=3,Outline=2,Shadow=0,MarginV=28,Alignment=2'[v]"
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',rec,'-i','voice.wav','-filter_complex',fc,'-map','[v]','-map','1:a','-af','loudnorm=I=-14:TP=-1.5','-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','dripcheck_demo.mp4'],check=True)
print('length',round(newtotal,1),'s')
