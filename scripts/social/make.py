#!/usr/bin/env python3
"""Between Conferences content maker.

Builds social posts from General Conference talks on churchofjesuschrist.org.

  python3 make.py fetch  <talk-path>                  # e.g. 2026/10/13runia (downloads video + captions)
  python3 make.py find   <talk-path> "<quote>"        # print where the quote is spoken
  python3 make.py clip   <talk-path> "<quote>" <id>   # framed talk clip; full quote below, words darken as spoken
  python3 make.py kinetic <talk-path> "<quote>" <id> [scene]  # animated quote over the speaker's audio
  python3 make.py still  <talk-path> "<quote>" <id> <scene>   # square + story quote cards
  python3 make.py text   <talk-path>                  # full spoken text (to pick verbatim quotes)
  python3 make.py list   <yyyy/mm>                    # talk paths for a conference

Media cache:  social/library/<yyyy>/<mm>/<slug>/{video.mp4,captions.vtt,meta.json}
Output:       social/posts/<id>/...
Needs scripts/social/server.py running on 127.0.0.1:8742.
"""
import difflib, html, json, os, re, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
LIB = os.path.join(ROOT, 'social', 'library')
POSTS = os.path.join(ROOT, 'social', 'posts')
OUT = os.path.join(HERE, 'out')
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
UA = {'User-Agent': 'Mozilla/5.0'}
BASE = 'https://www.churchofjesuschrist.org/study/general-conference/'


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def talk_dir(path):
    return os.path.join(LIB, *path.split('/'))


def fetch(path, quality='720', video=True):
    """Download a talk's video and captions once; return its metadata."""
    d = talk_dir(path)
    meta_p = os.path.join(d, 'meta.json')
    vf = os.path.join(d, 'video.mp4')
    if os.path.exists(meta_p) and (not video or os.path.exists(vf)):
        meta = json.load(open(meta_p))
        if video and not os.path.exists(vf):
            subprocess.run(['curl', '-sL', '-A', UA['User-Agent'], meta['video'], '-o', vf], check=True)
        return meta
    os.makedirs(d, exist_ok=True)
    page = get(BASE + path + '?lang=eng').decode('utf-8', 'replace')
    vids = re.findall(r'https://binary-lookup[^"\\]*/(\d+)/default\.mp4', page)
    base = re.search(r'(https://binary-lookup[^"\\]*/assets/[a-z0-9]+)/', page).group(1)
    q = quality if quality in vids else sorted(set(vids), key=int)[-1]
    title = html.unescape(re.search(r'<title>([^<|]*)', page).group(1)).strip()
    m = re.search(r'class="author-name"[^>]*>(?:By )?([^<]+)<', page)
    speaker = html.unescape(m.group(1)).replace('By ', '').replace('\xa0', ' ').strip() if m else ''
    meta = {'path': path, 'title': title, 'speaker': speaker, 'url': BASE + path + '?lang=eng',
            'video': f'{base}/{q}/default.mp4', 'vtt': f'{base}/default/default.vtt'}
    open(os.path.join(d, 'captions.vtt'), 'wb').write(get(meta['vtt']))
    if video and not (os.path.exists(vf) and os.path.getsize(vf) > 1_000_000):
        subprocess.run(['curl', '-sL', '-A', UA['User-Agent'], meta['video'], '-o', vf], check=True)
    json.dump(meta, open(meta_p, 'w'), indent=1)
    return meta


def load(path, video=True):
    d = talk_dir(path)
    meta = fetch(path, video=video)
    meta['dir'] = d
    meta['videofile'] = os.path.join(d, 'video.mp4')
    return meta


def ts(t):
    h, m, s = t.split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)


def words_with_times(vtt):
    """Split each caption cue into words, spreading the cue's time across them by length."""
    out = []
    for block in open(vtt, encoding='utf-8').read().split('\n\n'):
        m = re.search(r'(\d+:\d+:\d+\.\d+) --> (\d+:\d+:\d+\.\d+)', block)
        if not m:
            continue
        a, b = ts(m.group(1)), ts(m.group(2))
        text = ' '.join(block.split('\n')[1:]).strip()
        ws = text.split()
        total = sum(len(w) + 1 for w in ws) or 1
        t = a
        for w in ws:
            dt = (b - a) * (len(w) + 1) / total
            out.append((w, t, t + dt))
            t += dt
    return out


def curly(t):
    """Typographer's quotes for on-screen text."""
    t = re.sub(r"(\w)'(\w)", '\\1’\\2', t)
    t = re.sub(r'"(\w)', '“\\1', t)
    return t.replace('"', '”').replace("'", '’')


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower().replace('’', "'"))


def find(path, quote):
    """Return (start, end, [(word, t0, t1)...]) for where the quote is spoken."""
    meta = load(path, video=False)
    words = words_with_times(os.path.join(meta['dir'], 'captions.vtt'))
    toks = [norm(w) for w, _, _ in words]
    q = [norm(w) for w in quote.split() if norm(w)]
    n = len(q)
    best, span = 0, (0, 0)
    for i in range(0, max(1, len(toks) - n + 1)):
        win = toks[i:i + n + 8]
        sm = difflib.SequenceMatcher(None, win, q, autojunk=False)
        blocks = [bl for bl in sm.get_matching_blocks() if bl.size]
        if not blocks:
            continue
        lo, hi = blocks[0].a, blocks[-1].a + blocks[-1].size
        r = difflib.SequenceMatcher(None, win[lo:hi], q, autojunk=False).ratio()
        if r > best:
            best, span = r, (i + lo, i + hi)
    if best < 0.85 or (span[1] - span[0]) < 0.7 * n or n < 5:
        raise SystemExit(f'Quote not found in captions (best match {best:.2f}): {quote}')
    seg = words[span[0]:span[1]]
    return seg[0][1], seg[-1][2], seg, best


def render(job_name, ops, outdir):
    """Run render ops in headless Chrome through job.html; wait for the files."""
    os.makedirs(os.path.join(OUT, 'jobs'), exist_ok=True)
    done = os.path.join(OUT, 'jobs', job_name + '.done')
    if os.path.exists(done):
        os.remove(done)
    json.dump({'dir': outdir, 'ops': ops}, open(os.path.join(OUT, 'jobs', job_name + '.json'), 'w'))
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-first-run',
                    '--user-data-dir=' + os.path.join(OUT, 'chrome-profile'),
                    '--virtual-time-budget=60000', '--dump-dom',
                    f'http://127.0.0.1:8742/job.html?job={job_name}'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    if not os.path.exists(done):
        raise SystemExit('Render failed: ' + job_name)
    return os.path.join(OUT, outdir)


def chunks(seg, max_words=6):
    """Group spoken words into caption chunks, breaking after punctuation where possible."""
    out, cur = [], []
    for w in seg:
        cur.append(w)
        if len(cur) >= max_words or (len(cur) >= 3 and re.search(r'[.,;:!?—]$', w[0])):
            out.append(cur)
            cur = []
    if cur:
        if out and len(cur) < 3:
            out[-1] += cur
        else:
            out.append(cur)
    return [(' '.join(w for w, _, _ in c), c[0][1], c[-1][2]) for c in out]


FF = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error']
ENC = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30',
       '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-movflags', '+faststart']
END_SECS = 2.5


def lead_in(path, seg, target=16.0, max_back=20.0):
    """Prepend whole sentences spoken just before the quote so a short quote has context."""
    words = words_with_times(os.path.join(talk_dir(path), 'captions.vtt'))
    i = next(k for k, w in enumerate(words) if abs(w[1] - seg[0][1]) < 1e-6)
    need = target - (seg[-1][2] - seg[0][1])
    if need <= 0:
        return seg
    best = i
    for k in range(i - 1, -1, -1):
        if seg[0][1] - words[k][1] > max_back:
            break
        if k == 0 or re.search(r'[.!?][”"’)]?$', words[k - 1][0]):
            best = k
            if seg[0][1] - words[k][1] >= need:
                break
    return words[best:i] + seg


def sequence(items, out):
    """Encode [(png, seconds), ...] as one 30 fps track with alpha (exact timing; the concat demuxer drifts)."""
    inputs, labels = [], []
    for i, (png, secs) in enumerate(items):
        n = max(1, round(secs * 30))
        inputs += ['-loop', '1', '-framerate', '30', '-t', f'{n / 30:.4f}', '-i', png]
        labels.append(f'[{i}:v]format=rgba,trim=end_frame={n},setpts=PTS-STARTPTS[s{i}]')
    graph = ';'.join(labels) + ';' + ''.join(f'[s{i}]' for i in range(len(items))) + f'concat=n={len(items)}:v=1:a=0[v]'
    subprocess.run(FF + inputs + ['-filter_complex', graph, '-map', '[v]', '-c:v', 'png', out], check=True)
    return out


def clip(path, quote, pid, pad=0.35):
    meta = load(path)
    a, b, qseg, score = find(path, quote)
    seg = lead_in(path, qseg)
    a = seg[0][1]
    a, b = max(0, a - pad), b + pad + 0.4
    text = curly(quote); text = text[0].upper() + text[1:]
    shown = text.split()
    # time at which display word k (1-based) has been spoken, mapped proportionally onto spoken words
    t_k = [qseg[min(len(qseg) - 1, round(k * len(qseg) / len(shown)) - 1)][2] for k in range(1, len(shown) + 1)]
    tmp = f'post-{pid}'
    ops = [{'fn': 'clipBg', 'args': [meta['speaker'], meta['title']], 'name': 'bg.png'},
           {'fn': 'endCard', 'args': [], 'name': 'end.png'}]
    ops += [{'fn': 'quoteBand', 'args': [text, k], 'name': f'q{k}.png'} for k in range(len(shown) + 1)]
    d = render(tmp, ops, tmp)
    dur = b - a
    # quote band as an image sequence: q0 until the first word, then q1..qn as each word lands
    marks = [0.0] + [max(0.0, t - a) for t in t_k] + [dur]
    band = sequence([(f'{d}/q{k}.png', marks[k + 1] - marks[k]) for k in range(len(shown) + 1)], os.path.join(d, 'band.mov'))
    inputs = ['-loop', '1', '-t', f'{dur:.3f}', '-i', f'{d}/bg.png',
              '-ss', f'{a:.3f}', '-t', f'{dur:.3f}', '-i', meta['videofile'],
              '-i', band]
    f = ['[1:v]crop=ih:ih:(iw-ih)/2:0,scale=960:960,setsar=1[v]', '[0:v][v]overlay=60:330[b0]',
         '[2:v]format=rgba[q]', '[b0][q]overlay=0:1310:shortest=0[b1]',
         f'[1:a]afade=t=in:d=0.15,afade=t=out:st={dur - 0.3:.3f}:d=0.3[a]']
    main = os.path.join(d, 'main.mp4')
    subprocess.run(FF + inputs + ['-filter_complex', ';'.join(f), '-map', '[b1]', '-map', '[a]', '-t', f'{dur:.3f}'] + ENC + [main], check=True)
    return finish(pid, main, d, meta, quote, 'clip', a, b, score)


def kinetic(path, quote, pid, scene=None):
    """Animated quote: lines fill in as the speaker says them, over the talk audio."""
    meta = load(path)
    a, b, seg, score = find(path, quote)
    a, b = max(0, a - 0.3), b + 1.8
    tmp = f'post-{pid}'
    d = render(tmp + '-lines', [{'fn': 'kineticLines', 'args': [curly(quote)], 'name': 'lines.json'}], tmp)
    lines = json.load(open(os.path.join(d, 'lines.json')))
    # time each line by the spoken word that completes it
    times, wi = [], 0
    for ln in lines:
        wi = min(wi + len(ln.split()), len(seg))
        times.append(seg[wi - 1][2] - a if wi else 0)
    ops = [{'fn': 'kinetic', 'args': [curly(quote), k, meta['speaker'], meta['title'], scene], 'name': f'k{k}.png'}
           for k in range(len(lines) + 1)]
    ops.append({'fn': 'endCard', 'args': [], 'name': 'end.png'})
    render(tmp, ops, tmp)
    dur = b - a
    # first line appears as speaking starts; each later line when the previous one finishes
    starts = [0.0] + [max(0.0, t) for t in times[:-1]]
    items = [(f'{d}/k0.png', 0.25)]
    for k in range(1, len(lines) + 1):
        st = max(0.25, starts[k - 1])
        e = starts[k] if k < len(lines) else dur
        items.append((f'{d}/k{k}.png', max(0.1, e - st)))
    track = sequence(items, os.path.join(d, 'k.mov'))
    main = os.path.join(d, 'main.mp4')
    subprocess.run(FF + ['-i', track, '-ss', f'{a:.3f}', '-t', f'{dur:.3f}', '-i', meta['videofile'],
                         '-filter_complex', f'[0:v]format=yuv420p[v];[1:a]afade=t=in:d=0.15,afade=t=out:st={dur - 0.4:.3f}:d=0.4[a]',
                         '-map', '[v]', '-map', '[a]', '-t', f'{dur:.3f}'] + ENC + [main], check=True)
    return finish(pid, main, d, meta, quote, 'kinetic', a, b, score)


def finish(pid, main, d, meta, quote, kind, a, b, score):
    """Append the end card (with a soft audio tail) and write the post folder."""
    out_dir = os.path.join(POSTS, pid)
    os.makedirs(out_dir, exist_ok=True)
    end = os.path.join(d, 'end.mp4')
    subprocess.run(FF + ['-loop', '1', '-t', str(END_SECS), '-i', f'{d}/end.png', '-f', 'lavfi', '-t', str(END_SECS),
                         '-i', 'anullsrc=r=48000:cl=stereo', '-vf', 'fps=30,format=yuv420p', '-shortest'] + ENC + [end], check=True)
    out = os.path.join(out_dir, f'{pid}.mp4')
    subprocess.run(FF + ['-i', main, '-i', end, '-filter_complex',
                         '[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]'] + ENC + [out], check=True)
    info = {'id': pid, 'kind': kind, 'talk': meta['path'], 'speaker': meta['speaker'], 'title': meta['title'],
            'talk_url': meta['url'], 'quote': quote, 'start': round(a, 2), 'end': round(b, 2), 'match': round(score, 2),
            'file': out, 'seconds': round(b - a + END_SECS, 1), 'made': time.strftime('%Y-%m-%d %H:%M')}
    json.dump(info, open(os.path.join(out_dir, 'post.json'), 'w'), indent=1)
    print(json.dumps(info, indent=1))
    return info


def still(path, quote, pid, scene):
    meta = load(path)
    tmp = f'post-{pid}'
    q = {'text': curly(quote), 'speaker': meta['speaker'], 'title': meta['title'], 'scene': scene}
    d = render(tmp, [{'fn': 'quoteCard', 'args': ['square', q], 'name': 'square.png'},
                     {'fn': 'quoteCard', 'args': ['story', q], 'name': 'story.png'}], tmp)
    out_dir = os.path.join(POSTS, pid)
    os.makedirs(out_dir, exist_ok=True)
    for n in ('square.png', 'story.png'):
        os.replace(os.path.join(d, n), os.path.join(out_dir, f'{pid}-{n}'))
    info = {'id': pid, 'kind': 'still', 'talk': path, 'speaker': meta['speaker'], 'title': meta['title'],
            'talk_url': meta['url'], 'quote': quote, 'scene': scene,
            'files': [os.path.join(out_dir, f'{pid}-{n}') for n in ('square.png', 'story.png')],
            'made': time.strftime('%Y-%m-%d %H:%M')}
    json.dump(info, open(os.path.join(out_dir, 'post.json'), 'w'), indent=1)
    print(json.dumps(info, indent=1))
    return info


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'fetch':
        print(json.dumps(fetch(args[0]), indent=1))
    elif cmd == 'find':
        a, b, seg, s = find(args[0], args[1])
        print(f'{a:.2f}-{b:.2f}s  match {s:.2f}  "{" ".join(w for w, _, _ in seg)}"')
    elif cmd == 'text':
        meta = load(args[0], video=False)
        print(meta['speaker'], '—', meta['title'])
        print(' '.join(w for w, _, _ in words_with_times(os.path.join(talk_dir(args[0]), 'captions.vtt'))))
    elif cmd == 'list':
        y, m = args[0].split('/')
        page = get(BASE + f'{y}/{m}?lang=eng').decode('utf-8', 'replace')
        for p in sorted(set(re.findall(rf'/study/general-conference/{y}/{m}/([0-9a-z-]+)', page))):
            if not p.endswith('session'):
                print(f'{y}/{m}/{p}')
    elif cmd == 'clip':
        clip(*args[:3])
    elif cmd == 'kinetic':
        kinetic(args[0], args[1], args[2], args[3] if len(args) > 3 else None)
    elif cmd == 'still':
        still(*args[:4])
