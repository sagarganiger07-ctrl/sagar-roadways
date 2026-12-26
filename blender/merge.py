"""Joins fleet.json with the seat positions Blender exported, for both Godot and the page."""
import json,os
H=os.path.dirname(os.path.abspath(__file__)); f=json.load(open(H+'/fleet.json',encoding='utf8'))
word={'vayu':'#12a5a6','bijli':'#a8d820','neela':'#2f6bf5','agni':'#e0272f','raja':'#7a35a0'}
for b in f['buses']:
    i=json.load(open(f"{H}/../godot/models/{b['id']}.json")); i['span']=i.pop('cabin'); b.update(i); b['word']=word[b['id']]
json.dump(f,open(H+'/../godot/data/fleet.json','w',encoding='utf8'),separators=(',',':')); json.dump(f,open(H+'/../site/fleet.json','w',encoding='utf8'),separators=(',',':'))
