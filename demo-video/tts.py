import json,os,base64,hashlib,wave,urllib.request,sys
KEY=os.environ['GEMINI_API_KEY']; MODEL='gemini-2.5-flash-preview-tts'; VOICE=sys.argv[1] if len(sys.argv)>1 else 'Aoede'
STYLE='Read this as a warm, upbeat woman narrating a short explainer video. Brisk, conversational, clear. Do not read these instructions aloud. Text: '
out={}
for s in json.load(open('script.json')):
    h=hashlib.md5((MODEL+VOICE+s['text']).encode()).hexdigest()[:10]
    f=f"vo/{s['id']}_{h}.wav"
    if not os.path.exists(f):
        body={"contents":[{"parts":[{"text":STYLE+s['text']}]}],"generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":VOICE}}}}}
        r=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}",json.dumps(body).encode(),{'Content-Type':'application/json'})
        d=json.load(urllib.request.urlopen(r,timeout=120))
        pcm=base64.b64decode(d['candidates'][0]['content']['parts'][0]['inlineData']['data'])
        with wave.open(f,'wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(pcm)
    with wave.open(f) as w: dur=w.getnframes()/w.getframerate()
    out[s['id']]={'file':f,'dur':round(dur,2),'text':s['text']}
    print(s['id'],round(dur,2))
json.dump(out,open('vo.json','w'),indent=1)
print('total',round(sum(v['dur'] for v in out.values()),1))
