import json, re, os
cache = json.load(open('/tmp/verify_defs_cache.json'))
def norm(t): return re.sub(r'\s+', '', str(t or '')).strip()
def norm_term(t):
    t = norm(t)
    t = re.sub(r'[（(][A-Za-z][A-Za-z0-9 ,\-/．.]*[）)]?', '', t)
    return t.strip('（()） ')
def clean_def(s): return re.sub(r'\s+', ' ', str(s or '')).strip()
BAD = re.compile(r'[。，；：、（）()\n]|^(第[一二三四五六七八九十百\d]+[章节]|图\s*\d|表\s*\d)')
STOP = {"口腔修复学", "口腔材料学"}
def ok(term, d):
    if term in STOP: return False
    if len(term) < 2 or len(term) > 24: return False
    if BAD.search(term): return False
    if not d or len(d) < 6 or len(d) > 400: return False
    if 'ISBN' in d or '出版社' in d or '图书在版编目' in d: return False
    return True

def build(slug, book, defs_path, toc_path, offset, backup_path, out_path):
    toc = json.load(open(toc_path, encoding='utf-8'))
    chs = []
    for i, c in enumerate(toc['chapters']):
        pp = c.get('printed_page')
        if pp is None and c.get('page'): pp = c['page'] - offset
        chs.append({'i': i, 'title': c['title'], 'pp': pp if pp is not None else 0})
    chs.sort(key=lambda x: x['pp'])
    def chap(pg):
        printed = pg - offset; t = None
        for x in chs:
            if x['pp'] <= printed: t = x
            else: break
        return t
    defs = json.load(open(defs_path, encoding='utf-8'))
    seen = {}; terms = []
    # 1) v2 verified
    for i, d in enumerate(defs):
        if cache.get(f"{book}:{i}") != 1: continue
        term = norm_term(d.get('term')); a = clean_def(d.get('definition'))
        if not ok(term, a): continue
        if term in seen:
            if float(d.get('confidence') or 0) > float(seen[term].get('confidence') or 0):
                old = seen[term]; old.update({'a': a, 'page': d.get('page'), 'source_sentence': d.get('source_sentence'), 'method': d.get('method'), 'confidence': d.get('confidence'), 'tier': d.get('tier')})
            continue
        c = chap(int(d.get('page') or 0))
        item = {'type': 'term', 'q': term, 'a': a, 'chapter': c['title'] if c else '', 'nodeId': str(c['i']) if c else '',
                'page': d.get('page'), 'source': 'textbook-definition', 'source_sentence': d.get('source_sentence'),
                'confidence': d.get('confidence'), 'method': d.get('method'),
                'tier': d.get('tier'), 'verified': 'llm', 'verified_at': '2026-12-17'}
        terms.append(item); seen[term] = item
    n_v2 = len(terms)
    # 2) old quiz valid terms not already covered
    old_q = json.load(open(backup_path, encoding='utf-8'))
    old_terms = [x for x in old_q if x.get('type') == 'term']
    for j, x in enumerate(old_terms):
        if cache.get(f"old:{book}:{j}") != 1: continue
        term = norm_term(x.get('q')); a = clean_def(x.get('a'))
        if not ok(term, a) or term in seen: continue
        item = {'type': 'term', 'q': term, 'a': a, 'chapter': x.get('chapter', ''), 'nodeId': x.get('nodeId', ''),
                'page': x.get('page'), 'source': 'textbook-definition-v1', 'source_sentence': x.get('source_sentence'),
                'confidence': x.get('confidence'), 'method': x.get('method'), 'tier': x.get('tier'),
                'verified': 'llm', 'verified_at': '2026-12-17'}
        terms.append(item); seen[term] = item
    n_old = len(terms) - n_v2
    terms.sort(key=lambda x: (x['page'] or 0))
    shorts = [x for x in old_q if x.get('type') == 'short']
    items = terms + shorts
    tmp = out_path + '.tmp'
    json.dump(items, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, out_path)
    print(slug, 'v2_verified:', n_v2, 'old_verified_added:', n_old, 'terms:', len(terms), 'shorts:', len(shorts), 'total:', len(items))

build('oral-prosthodontics', 'oral',
      '/Users/a997/Documents/学习记录/二组/口腔修复学学习站/definitions.json',
      '/Users/a997/Documents/学习记录/二组/口腔修复学学习站/toc.json', 25,
      '/tmp/quiz-backup-20261217/oral-quiz.json',
      '/Volumes/NAS/WebDAV/lr/study/oral-prosthodontics/quiz.json')
build('dental-materials', 'dental',
      '/Users/a997/Documents/学习记录/二组/牙科材料学学习站/definitions.json',
      '/Users/a997/Documents/学习记录/二组/牙科材料学学习站/toc.json', 16,
      '/tmp/quiz-backup-20261217/dental-quiz.json',
      '/Volumes/NAS/WebDAV/lr/study/dental-materials/quiz.json')
