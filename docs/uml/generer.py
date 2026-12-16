"""Régénère les PNG et SVG des diagrammes avec le serveur PlantUML.

Utilisation : python docs/uml/generer.py docs/uml/*.puml
"""
import sys, zlib, urllib.request, pathlib
A="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
def enc(data):
    c=zlib.compressobj(9, zlib.DEFLATED, -15); b=c.compress(data)+c.flush()
    out=[]
    for i in range(0,len(b),3):
        ch=b[i:i+3]+b"\0\0"; b1,b2,b3=ch[0],ch[1],ch[2]
        out+= [A[b1>>2],A[((b1&3)<<4)|(b2>>4)],A[((b2&15)<<2)|(b3>>6)],A[b3&63]]
    return "".join(out)
for f in sys.argv[1:]:
    p=pathlib.Path(f); code=enc(p.read_bytes())
    for fmt in ("png","svg"):
        url=f"https://www.plantuml.com/plantuml/{fmt}/{code}"
        req=urllib.request.Request(url, headers={"User-Agent":"plantuml-client"})
        try:
            r=urllib.request.urlopen(req, timeout=60); data=r.read(); st=r.status
        except urllib.error.HTTPError as e:
            data=e.read(); st=e.code
        p.with_suffix("."+fmt).write_bytes(data)
        print(p.stem, fmt, st, len(data), "url_len", len(url))
