import urllib.request,json
for h in ['nipponmatcha.com','www.nipponmatcha.com','nippon-matcha.com','nipponmatcha.co','nipponmatcha.us','nipponmatcha.shop','thenipponmatcha.com','nipponmatchausa.com','drinknipponmatcha.com']:
    for p in ('/products.json?limit=250','/'):
        try:
            r=urllib.request.urlopen(urllib.request.Request('https://'+h+p,headers={'User-Agent':'MatchaLove/0.1 (+https://github.com/bdgroves/matchalove)'}),timeout=15)
            b=r.read().decode('utf8','replace')
            print('PROBE',h,p,r.status,r.url,len(b))
            if p!='/':
                for x in json.loads(b)['products']: print('PROBE  ',x['handle'],'|',x['title'],'|',[(v['title'],v['price'],v['available']) for v in x['variants']])
            else: print('PROBE  ',' '.join(b[b.find('<title'):][:200].split()))
        except Exception as e: print('PROBE',h,p,type(e).__name__,str(e)[:90])
