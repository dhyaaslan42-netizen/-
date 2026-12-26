import sys,re,json,urllib.parse,subprocess
from concurrent.futures import ThreadPoolExecutor
def q(s):
  h=subprocess.run(["curl","-sL","-m","25","-A","Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36","https://www.youtube.com/results?search_query="+urllib.parse.quote(s)],capture_output=True,text=True).stdout
  m=re.search(r"var ytInitialData = (\{.*?\});</script>",h)
  out=[]
  if m:
    def walk(o):
      if isinstance(o,dict):
        if "videoRenderer" in o:
          v=o["videoRenderer"]; out.append((v["videoId"],v["title"]["runs"][0]["text"],v.get("lengthText",{}).get("simpleText"),v.get("publishedTimeText",{}).get("simpleText"),v.get("ownerText",{}).get("runs",[{}])[0].get("text")))
        for x in o.values(): walk(x)
      elif isinstance(o,list):
        for x in o: walk(x)
    walk(json.loads(m[1]))
  return s,out
with ThreadPoolExecutor(5) as e:
  for s,o in e.map(q,sys.argv[1:]):
    print("##",s)
    for x in o[:18]: print(" ",*x,sep=" | ")
