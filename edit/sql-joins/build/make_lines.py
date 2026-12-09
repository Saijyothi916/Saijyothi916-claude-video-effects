import json, re, sys
E_DIR = "/home/user/Saijyothi916-claude-video-effects/edit/sql-joins"
cap = json.load(open(f"{E_DIR}/captions.json"))
segs = cap["segments"]
LINES = [
 ("p1",0.43,2.5,"Mee daggara two tables unnaayanukondi."),
 ("p1",2.7,6.97,"Oka table lo Employees details, inko table lo Departments details unnaayi."),
 ("p1",7.3,10.67,"Mari oka table lo unna records anni kaavaali ante ela?"),
 ("p1",10.93,13.67,"That's where LEFT JOIN and RIGHT JOIN come in!"),
 ("p1",14.07,15.67,"Mundugaa LEFT JOIN chooddaam."),
 ("p1",15.9,19.73,"Employees table lo unna employees andari details kaavaali anukundaam."),
 ("p1",19.97,23.87,"Department match ayinaa, kaakapoyinaa employees andaroo raavaali."),
 ("p1",24.2,26.33,"Appudu LEFT JOIN use chestaam."),
 ("p1+p2",26.77,1.6,"Ika RIGHT JOIN lo, Departments table lo unna departments anni raavaali."),
 ("p2",1.77,5.3,"Employees match ayinaa, kaakapoyinaa departments kanipistaayi."),
 ("p2",5.63,7.57,"Ante simple gaa cheppaalante,"),
 ("p2",7.8,11.07,"LEFT JOIN ante left table lo unna anni records."),
 ("p2",11.37,14.97,"RIGHT JOIN ante right table lo unna anni records."),
 ("p2",15.23,17.5,"Matching data unte details vastaayi."),
 ("p2",17.7,21.57,"Match lekapothe other table columns lo NULL vastundi."),
 ("p2",21.93,25.8,"Ippudu cheppandi, Employees andaroo kaavaalante ee JOIN use chestaaru?"),
 ("p2",26.1,27.14,"Comment your answer!"),
]
KEY = {"left","right","join","null","employees","departments","department","records","table","tables","match","matching","sql","comment"}
def segs_for(src,a,b):
    out=[]
    for s in segs:
        if src=="p1+p2":
            ok=(s["source"]=="p1" and s["src_start"]>=a-0.05) or (s["source"]=="p2" and s["src_end"]<=b+0.05)
        else:
            ok=s["source"]==src and s["src_start"]>=a-0.05 and s["src_end"]<=b+0.05
        if ok: out.append((s["out_start"], s["out_start"]+s["out_dur"]))
    return out
lines=[]
for i,(src,a,b,text) in enumerate(LINES):
    sp=segs_for(src,a,b); assert sp,(i,text)
    tot=sum(e-s for s,e in sp)
    toks=text.split()
    w=[len(re.sub(r"[^\w]","",t))+1.5 for t in toks]; W=sum(w)
    words=[]; acc=0
    def at(x):
        for s,e in sp:
            if x<=e-s+1e-9: return s+x
            x-=e-s
        return sp[-1][1]
    for t,wt in zip(toks,w):
        st=at(acc*tot/W); acc+=wt; en=at(acc*tot/W)
        bare=re.sub(r"[^\w]","",t).lower()
        words.append({"text":t,"start":round(st,3),"end":round(en,3),"key":bare in KEY})
    lines.append({"i":i,"text":text,"start":round(sp[0][0],3),"end":round(sp[-1][1],3),"words":words})
json.dump({"duration":cap["duration"],"lines":lines},open(f"{E_DIR}/build/lines.json","w"),indent=1)
for l in lines: print(l["i"],l["start"],l["end"],l["text"])
