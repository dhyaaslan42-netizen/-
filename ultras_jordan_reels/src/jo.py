import json
d=json.load(open("ne.json"));N={}
for f in d["features"]:
  p=f["properties"];n=p.get("ADMIN") or p.get("name") 
  if n in("Jordan","Syria","Iraq","Saudi Arabia","Israel","Palestine","Lebanon","Egypt","Kuwait","Turkey","Iran","Qatar","United Arab Emirates","Oman","Yemen","Bahrain","Cyprus"):
    g=f["geometry"]; P=g["coordinates"] if g["type"]=="MultiPolygon" else [g["coordinates"]]
    N[n]=[r[0] for r in P if len(r[0])>30]
print({k:(len(v),sum(map(len,v))) for k,v in N.items()}); json.dump(N,open("geo.json","w"))
