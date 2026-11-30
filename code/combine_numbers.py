"""combine_numbers.py - use the sheet-based number where there is one, otherwise the sharp-tile number (optionally only if read at least MINREAD times).
usage: python combine_numbers.py NAME TILE_DRAFT MINREAD   -> work/draft_pc/draft_numbers_NAME.geojson"""
import sys,json
DP=r'D:\Pycharm Projects\anthropology\hamtramck\work\draft_pc'
name,tile,minread=sys.argv[1],sys.argv[2],int(sys.argv[3]); basename=sys.argv[4] if len(sys.argv)>4 else 'N7_d20_c80_r0'
A=json.load(open(DP+f'\\draft_numbers_{basename}.geojson'))['features']; T=json.load(open(f'{DP}\\draft_numbers_{tile}.geojson'))['features']
n=0
for a,t in zip(A,T):
    p=a['properties']; q=t['properties']
    if not p.get('address_number') and q.get('address_number') and q.get('read_times',1)>=minread:
        p.update({'address_number':q['address_number'],'address_text':q['address_text'],'number_confidence':q['number_confidence'],'check':q['check'] or q.get('read_times',1)<2,'sheet':q['sheet'],'read_times':q.get('read_times',1)}); n+=1
json.dump({'type':'FeatureCollection','features':A},open(f'{DP}\\draft_numbers_{name}.geojson','w')); print(name,'filled from tiles:',n)

