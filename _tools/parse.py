import json,sys
def load(p):
    d=json.load(open(p))
    if isinstance(d,list): d=json.loads(d[0]['text'])
    ents=json.loads(d['ad_entities'])
    return ents, d.get('pagination',{}).get('next_cursor')
if __name__=='__main__':
    e,c=load(sys.argv[1]); print(len(e), 'cursor:', c)
    print(sorted(set(x['date_start'] for x in e)))
