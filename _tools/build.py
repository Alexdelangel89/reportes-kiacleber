"""Construye data_kia.json y data_hyundai.json desde raw/ (Meta + Google) y metas."""
import json, re, glob, os
from parse import load

AG = {'kia': {'SEN':('Norte','Sendero'),'CUM':('Norte','Cumbres'),'SAL':('Norte','Max'),'MON':('Norte','Pape'),
              'NOR':('Norte','Norte (todas)'),'AVE':('Noreste','Avenida'),'TAJ':('Noreste','Tajín'),'VIC':('Noreste','Victoria'),
              'NRE':('Noreste','Noreste (todas)')},
      'hyundai': {'SEN':('Monterrey','Sendero'),'VAO':('Monterrey','Valle Oriente'),'JUV':('Chihuahua','Juventud'),'TRI':('Juárez','Triunfo')}}
MODELS = ['SELTOS_HEV','SPORTAGE_HEV','TUCSON_HEV','PALISADE_HEV','ELANTRA_HEV','CRETA GRAND','GRAND_I10','K3','K4','SELTOS','SPORTAGE','SONET','CRETA','TUCSON','VENUE','ELANTRA','PALISADE']
PRETTY = {'SELTOS_HEV':'Seltos HEV','SPORTAGE_HEV':'Sportage HEV','TUCSON_HEV':'Tucson HEV','PALISADE_HEV':'Palisade HEV','ELANTRA_HEV':'Elantra HEV',
          'CRETA GRAND':'Creta Grand','GRAND_I10':'Grand i10','K3':'K3','K4':'K4','SELTOS':'Seltos','SPORTAGE':'Sportage','SONET':'Sonet',
          'CRETA':'Creta','TUCSON':'Tucson','VENUE':'Venue','ELANTRA':'Elantra','PALISADE':'Palisade'}
SPECIAL = [('10_AÑOS','10 años Kia Cleber'),('ENGANCHE','Enganche 10%'),('VUELVE_CASA','Vuelve a casa'),('59_MIN','59 minutos o gratis'),
           ('MILLÓN','Millón de unidades'),('OPEN','Open'),('OFERTA_LABORAL','Oferta laboral'),('FLOTY','Floty'),('LLANTAS','Llantas 4x3'),('SERV_24','Servicio 24/7'),('SERV24','Servicio 24/7'),('SERV_IMG_EXTRA','Servicio (extra)'),('NIRO','Niro'),('EV3','EV3'),('SEGURO_GAP','Seguro GAP'),('MEJOR_MES','Mejor mes'),('BUEN_FIN','Buen Fin'),('AUTOFEST','Autofest')]

def classify(name, brand):
    n = name.upper().replace(' _','_').replace('_ ','_')
    agency = None
    for code,(reg,ag) in AG[brand].items():
        if re.search(r'_%s(_|$| |#)' % code, n) or n.endswith('_'+code) or ('_%s_'%code) in n:
            agency = (reg, ag)
    if not agency:
        for code,(reg,ag) in AG[brand].items():
            if ag.upper() in n: agency=(reg,ag)
    if not agency: agency = ('Otra','Otra')
    if n.startswith('ALC'):
        dep='Alcance'; model=next((lbl for k,lbl in SPECIAL if k in n), 'Otra campaña')
    elif 'CONV_SEM' in n: dep, model = 'Seminuevos', 'Seminuevos'
    elif 'CONV_COMPRA' in n: dep, model = 'Tomas', 'Tomas'
    else:
        dep='Nuevos'
        model = next((PRETTY[m] for m in MODELS if re.search(r'(^|_)%s(_|$)' % m.replace(' ','[ _]'), n)), 'General')
    return agency[0], agency[1], dep, model

def num(v):
    if v is None: return 0
    if isinstance(v, dict): v = v.get('value')
    try: return float(v)
    except: return 0

def meta_rows(path, brand):
    ents,_ = load(path); out=[]
    for e in ents:
        reg,ag,dep,mod = classify(e['name'], brand)
        out.append(dict(d=e['date_start'], ch='Meta', r=reg, a=ag, dep=dep, m=mod, c=e['name'],
                        sp=round(num(e['amount_spent']),2), ld=int(num(e['onsite_conversion_lead_grouped'] if 'onsite_conversion_lead_grouped' in e else e.get('lead'))), im=int(num(e.get('impressions'))), cl=int(num(e.get('clicks')))))
    return out

def google_rows(path, brand):
    out=[]
    for g in json.load(open(path)):
        reg,ag,_,_ = classify(g['camp'], brand)
        out.append(dict(d=g['date'], ch='Google', r=reg, a=ag, dep='Nuevos', m='Búsqueda Google', c=g['camp'],
                        sp=g['cost'], ld=int(round(g['conv'])), im=g['impr'], cl=g['clicks']))
    return out

def merge(old, new):
    """Reemplaza en el histórico los días que trae la nueva extracción."""
    days = {(x['ch'], x['d']) for x in new}
    keep = [x for x in old if (x['ch'], x['d']) not in days]
    return sorted(keep+new, key=lambda x:(x['d'], x['ch'], x['a'], x['c']))

def kia_goals(sheet='NUEVOS'):
    f=glob.glob('/mnt/user-data/uploads/*KIA*')
    if not f: return None
    g=[]; txt=open(f[0]).read()
    m = {'K4':'K4','K3':'K3','Sportage':'Sportage','Sportage Hibrida':'Sportage HEV','Seltos':'Seltos','Seltos Hibrida':'Seltos HEV','Sonet':'Sonet'}
    sect = txt.split('## Sheet name: %s\n' % sheet)[1].split('## Sheet name')[0]
    semi = txt.split('## Sheet name: SEMINUEVOS\n')[1].split('## Sheet name')[0]
    import csv, io
    for block, deps in ((sect,'Nuevos'),(semi,None)):
        for row in csv.reader(io.StringIO(block)):
            if len(row)<8 or row[0]!='Meta' or row[1]!='Conversión': continue
            fam=row[4]; ag=row[3].replace('Tajín','Tajín')
            reg = 'Norte' if ag in ('Sendero','Cumbres','Max','Pape') else 'Noreste'
            if deps=='Nuevos':
                if fam not in m: continue
                dep, mod = 'Nuevos', m[fam]
            else:
                dep, mod = ('Seminuevos','Seminuevos') if fam=='Seminuevos' else ('Tomas','Tomas')
            money=lambda s: float(re.sub(r'[^\d]','',s.split(',')[0]) or 0)
            g.append(dict(r=reg,a=ag,dep=dep,m=mod,leads=int(row[5]),cpl=money(row[6]),inv=money(row[7])))
    return g

def hyundai_goals(sheet='Diciembre 2026 Bintent'):
    f=glob.glob('/mnt/user-data/uploads/*Hyundai*')
    if not f: return None
    txt=open(f[0]).read()
    sect=txt.split('## Sheet name: %s\n' % sheet)[1].split('## Sheet name')[0]
    import csv, io
    rows=list(csv.reader(io.StringIO(sect)))
    m={'Creta':'Creta','Creta Grand':'Creta Grand','Grand I10':'Grand i10','Elantra':'Elantra HEV','Tucson Gasolina':'Tucson','Venue':'Venue','Palisade':'Palisade HEV','Tucson HEV':'Tucson HEV'}
    reg={'Sendero':'Monterrey','Valle Oriente':'Monterrey','Juventud':'Chihuahua','Triunfo':'Juárez'}
    g=[]; left=right=None
    money=lambda s: float(re.sub(r'[^\d.]','',s) or 0)
    for r in rows:
        if r and r[0] in reg and len(r)>9 and r[9] in reg: left,right=r[0],r[9]; continue
        for off,ag in ((0,left),(9,right)):
            if ag and len(r)>off+4 and r[off+1] in m:
                g.append(dict(r=reg[ag],a=ag,dep='Nuevos',m=m[r[off+1]],cpl=money(r[off+2]),leads=int(money(r[off+3])),inv=money(r[off+4])))
    return g

if __name__=='__main__':
    # RAW: carpeta con norte.json, noreste.json, hyundai.json (Meta) y google_noreste.json, google_hyundai.json
    # OUT_KIA / OUT_HYU: rutas a data.json de cada sitio (repos reportes-kiacleber / reportes-hyundaicleber)
    RAW=os.environ.get('RAW','raw')
    outs={'kia':os.environ.get('OUT_KIA','site/data_kia.json'),'hyundai':os.environ.get('OUT_HYU','site/data_hyundai.json')}
    for brand, files, gfile, goals in (('kia',['norte.json','noreste.json'],'google_noreste.json',kia_goals),
                                        ('hyundai',['hyundai.json'],'google_hyundai.json',hyundai_goals)):
        new=[]
        for f in files:
            p=os.path.join(RAW,f)
            if os.path.exists(p): new+=meta_rows(p, brand)
        gp=os.path.join(RAW,gfile)
        if os.path.exists(gp):
            first=min([x['d'] for x in new], default='0000')
            new+=[x for x in google_rows(gp, brand) if x['d']>=first]
        out=outs[brand]
        prev=json.load(open(out)) if os.path.exists(out) else {}
        rows=merge(prev.get('rows',[]),new)
        prevg=prev.get('goals',{})
        if isinstance(prevg,list): prevg={prev.get('goals_month','2026-12'):prevg}
        sheets={'kia':{'2026-11':'NUEVOS NOVIEMBRE','2026-12':'NUEVOS'},'hyundai':{'2026-11':'Noviembre 2026 Bintent','2026-12':'Diciembre 2026 Bintent'}}[brand]
        g=dict(prevg)
        for mon,sh in sheets.items():
            try:
                v=goals(sh)
                if v: g[mon]=v
            except Exception as ex: print('metas',brand,mon,'no:',ex)
        gm=max(g) if g else ''
        os.makedirs(os.path.dirname(out) or '.',exist_ok=True)
        json.dump(dict(brand=brand, updated=os.environ.get('UPDATED',''), goals_month=gm, goals=g, rows=rows),
                  open(out,'w'), ensure_ascii=False, separators=(',',':'))
        print(brand, len(rows), 'rows', {k:len(v) for k,v in g.items()}, 'goals ->', out)
