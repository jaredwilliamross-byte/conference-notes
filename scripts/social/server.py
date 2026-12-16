import http.server,os,urllib.parse
ROOT=os.path.dirname(os.path.abspath(__file__))
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=ROOT,**k)
    def do_POST(s):
        q=urllib.parse.parse_qs(urllib.parse.urlparse(s.path).query)
        name=os.path.basename(q['name'][0]); sub=os.path.basename(q.get('dir',[''])[0])
        d=os.path.join(ROOT,'out',sub); os.makedirs(d,exist_ok=True)
        n=int(s.headers['Content-Length']); open(os.path.join(d,name),'wb').write(s.rfile.read(n))
        s.send_response(200); s.end_headers(); s.wfile.write(b'ok')
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',8742),H).serve_forever()
