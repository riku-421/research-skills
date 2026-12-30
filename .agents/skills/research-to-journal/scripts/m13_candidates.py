"""M13 1.3. Offline candidate generation only. Python >= 3.9."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

VERSION = '1.3'
FIELDS = 'source title alt_title doi pmid year author journal volume issue pages kind'.split()
HEAD = 'uid file_no filename record_no line_start line_end'.split() + FIELDS
TAIL = 'doi_key pmid_key year_key pages_key warnings'.split()
PAIR = ('pair_id uid_a uid_b match title_dice support flags priority '
        'decision reviewer date rationale').split()
VIEW = 'filename record_no source title alt_title author year journal volume issue pages doi pmid kind warnings'.split()
PAIR[8:8] = [k+'_'+suffix for suffix in ('a','b') for k in VIEW]
TAG = {'0':'kind', 'T':'title', 'Q':'alt_title', 'R':'doi', 'D':'year',
       'A':'author', 'J':'journal', 'B':'journal', 'V':'volume', 'N':'issue',
       'P':'pages', 'F':'source'}
LABEL = {'题名':'title','标题':'title','篇名':'title','英文题名':'alt_title',
         '英文篇名':'alt_title','作者':'author','第一作者':'author','刊名':'journal',
         '期刊名称':'journal','来源':'journal','年份':'year','年':'year','出版年':'year',
         '卷':'volume','卷号':'volume','期':'issue','期号':'issue','页码':'pages',
         '文献类型':'kind','doi':'doi','pmid':'pmid','title':'title',
         'author':'author','journal':'journal','year':'year','volume':'volume',
         'issue':'issue','pages':'pages','translated title':'alt_title'}
HEADER = re.compile(r'^%(\S)(?:\s+(.*)|$)')
LAB = re.compile(r'^([^:：\t]{1,30}?)\s*(?:[:：]|\t)\s*(.*)$')
HAN = re.compile(r'[\u3400-\u9fff\U00020000-\U0002fa1f]')
LINK = re.compile(r'(?:https?|ftp)://\S+', re.I)
DOI = re.compile(r'10\.[0-9]{4,9}/\S+', re.I)
NOTICE = re.compile(r'勘误|更正|撤稿|撤回|预印本|研究方案|随访|会议摘要|\b(?:erratum|correction|corrigendum|retracted|retraction|preprint|protocol|follow.up|comment|reply)\b', re.I)


def norm(s):
    return unicodedata.normalize('NFKC', s).strip().casefold()


def compact(s):
    return ''.join(c for c in norm(s) if c.isalnum())


def number(s):
    s = norm(s)
    return (s.lstrip('0') or '0') if re.fullmatch('[0-9]+', s) else compact(s)


def page_key(raw):
    # Expand abbreviated ends, but never conflate e-pages and print pages.
    s = re.sub(r'\s+', '', norm(raw))
    m = re.fullmatch(r'([a-z]*)([0-9]{1,10})(?:[-‐‑–—−~～至]([a-z]*)([0-9]{1,10}))?', s)
    if not m:
        return ('', '')
    prefix, a, p2, b = m.groups()
    if not b:
        return (prefix+number(a), '')  # unknown whether first or last
    if p2 and p2 != prefix:
        return ('','')
    if len(b) < len(a):
        step = 10**len(b)
        end = int(a)//step*step + int(b)
        b = str(end + (step if end < int(a) else 0))
    if int(b) < int(a):
        return ('','')
    return (prefix+number(a), prefix+number(b))


def as_csv(s):
    # A visible prefix prevents spreadsheet formulas. Exact raw bytes stay at source.
    return "'" + s if isinstance(s,str) and s.lstrip().startswith(('=', '+', '-', '@')) else s


def digest(b):
    return hashlib.sha256(b).hexdigest()


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def write_csv(path, names, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(names)
        for row in rows:
            w.writerow([as_csv(row[k]) for k in names])


def decode(b, encoding):
    if encoding == 'auto':
        if b.startswith((b'\xff\xfe', b'\xfe\xff')):
            encs = ['utf-16']
        else:
            encs = ['utf-8-sig','gb18030']
    else:
        encs = [encoding]
    for enc in encs:
        try:
            s = b.decode(enc)
            break
        except UnicodeDecodeError:
            pass
    else:
        raise ValueError('decode_failed')
    if s.count('\0') > max(16,len(s)//10):
        raise ValueError('excess_nuls_check_encoding')
    s, n = re.subn(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufeff]', '', s)
    return s, enc, n


def csv_records(s):
    reader = csv.reader(io.StringIO(s,newline=''), strict=True)
    fields = [k.strip().lower() for k in next(reader, [])]
    if not set(fields).issuperset({'title','doi','pmid','year','source'}) or len(set(fields)) != len(fields):
        raise ValueError('csv_header_expected_source_title_doi_pmid_year')
    while True:
        first = reader.line_num + 1
        vals = next(reader, None)
        if vals is None:
            break
        if not vals:
            continue
        if len(vals) != len(fields):
            raise ValueError(f'csv_width_line_{first}')
        yield first, reader.line_num, {k:[v] for k,v in zip(fields,vals) if k in FIELDS}, []


def text_records(s, tagged):
    data, warnings = defaultdict(list), []
    start, last = 0, None
    for i,line in enumerate(s.splitlines(),1):
        line = line.strip()
        if not line:
            last = None
            continue
        match = (HEADER if tagged else LAB).match(line)
        if not match:
            if tagged and line.startswith('%'):
                raise ValueError(f'malformed_tag_line_{i}')
            if not start:
                raise ValueError(f'unrecognized_line_{i}')
            if last and data[last]:
                data[last][-1] += ' ' + line
                warnings.append('continuation')
            elif last is None:
                warnings.append('unparsed_line')
            continue
        token, value = match.groups()
        key = TAG.get(token) if tagged else LABEL.get(norm(token))
        if not tagged and not start and key != 'title':
            raise ValueError(f'label_txt_requires_title_first_line_{i}')
        if tagged and token == 'M' and re.match(r'(?i)^pmid\s*:',value or ''):
            key = 'pmid'
        if tagged and not start and token != '0':
            raise ValueError(f'missing_record_header_line_{i}')
        boundary = (token == '0') if tagged else (key == 'title' and 'title' in data)
        if start and boundary:
            yield start, i-1, data, warnings
            data, warnings, start = defaultdict(list), [], 0
        if not start:
            start = i
        last = key or ''
        if key:
            if tagged and key == 'title' and data.get(key):
                raise ValueError(f'repeated_title_check_header_line_{i}')
            data[key].append((value or '').strip())
    if start:
        if not tagged and 'title' not in data:
            raise ValueError('unsupported_txt_missing_title')
        yield start, i, data, warnings


def record(info, seq, start, end, data, warnings):
    uid = 'F%03d-R%07d' % (info['file_no'], seq)
    r = dict(uid=uid,file_no=info['file_no'],filename=info['filename'],
             record_no=seq,line_start=start,line_end=end)
    for key in FIELDS:
        vals = list(dict.fromkeys(v.strip() for v in data.get(key,[]) if v.strip()))
        if len(vals)>1 and key not in ('author','alt_title'):
            warnings.append('multiple_'+key)
        # Keep all conflicting values visible, disable ambiguous single-value keys.
        raw = (' | ' if key!='author' else ' ; ').join(vals)
        if key == 'doi':
            raw = re.sub(r'(?i)https?://(?:dx\.)?doi\.org/(10\.[0-9]{4,9}/[^?\s#]+)(?:[?#]\S*)?', r'doi:\1',raw)
        r[key], count = LINK.subn('[URL]',raw)
        if count:
            warnings.append('url_redacted')
    if 'multiple_doi' in warnings or 'multiple_pmid' in warnings:
        warnings.append('id_ambiguous')
    r['source'] = r['source'] or f"{info['filename']}#{seq}"
    d = re.sub(r'^doi\s*:\s*','',norm(r['doi']))
    p = re.sub(r'^pmid\s*:\s*','',norm(r['pmid']))
    r['doi_key'] = d if DOI.fullmatch(d) and '?' not in d and '#' not in d else ''
    r['pmid_key'] = p if re.fullmatch('[1-9][0-9]*',p) else ''
    y = re.fullmatch(r'((?:1[5-9]|20|21)\d{2})(?:年|[-/.]\d{1,2}(?:[-/.]\d{1,2})?)?',norm(r['year']))
    r['year_key'] = y[1] if y else ''
    r['ends'] = page_key(r['pages'])
    r['pages_key'] = '-'.join(filter(None,r['ends']))
    for k in ('doi','pmid','year','pages'):
        if r[k] and not r[k+'_key']:
            warnings.append('invalid_'+k)
    r['titles'] = list(dict.fromkeys(filter(None, (compact(t) for t in
                       [r['title']]+r['alt_title'].split('|')))))
    r['main'] = compact(r['title'])
    r['lang'] = 'han' if HAN.search(r['main']) else 'latin' if re.search('[a-z]',r['main']) else ''
    r['author_key'] = compact(re.split('[;；、|]',r['author'])[0])
    r['journal_key'] = compact(r['journal'])
    r['volume_key'], r['issue_key'] = number(r['volume']), number(r['issue'])
    r['kind_key'] = compact(r['kind'])
    for k in ('journal','volume','issue','kind'):
        if 'multiple_'+k in warnings:
            r[k+'_key'] = ''
    if not r['main']:
        warnings.append('missing_title')
    if not (r['titles'] or r['doi_key'] or r['pmid_key']):
        warnings.append('no_exact_key')
    if not r['doi_key'] and not r['pmid_key'] and len(r['titles']) < 2 and not (
            r['year_key'] and (r['pages_key'] or (r['volume_key'] and r['issue_key']))):
        warnings.append('sparse_linkage')
    if NOTICE.search(r['title']+' '+r['kind']):
        warnings.append('check_version')
    r['warnings'] = '+'.join(sorted(set(warnings)))
    return r


def read_file(path, info, encoding):
    b = path.read_bytes()
    info.update(sha256=digest(b), bytes=len(b))
    s, enc, controls = decode(b,encoding)
    info.update(encoding=enc, controls_removed=controls)
    ext = path.suffix.lower()
    if ext == '.csv':
        fmt = 'csv'
        records = csv_records(s)
    elif ext in ('.txt','.enw'):
        tagged = s.lstrip().startswith('%')
        if not tagged and ext == '.enw':
            raise ValueError('enw_requires_percent_tags')
        fmt = 'endnote' if tagged else 'label_txt'
        records = text_records(s,tagged)
    else:
        raise ValueError('unsupported_extension')
    info.update(format=fmt, records=0)
    for seq, args in enumerate(records,1):
        row = record(info,seq,*args)
        info['records'] = seq
        yield row
    if not info['records']:
        raise ValueError('empty_input')


def grams(t):
    return {t[i:i+3] for i in range(len(t)-2)}


def metadata(r):
    """Bounded evidence for blocking. Never use a year, surname or topic alone."""
    year = r['year_key']
    if not year:
        return
    for page in set(filter(None,r['ends'])):
        for k in ('volume','issue','author','journal'):
            if r[k+'_key']:
                yield ('page',year,page,k,r[k+'_key'])
    if r['volume_key'] and r['issue_key']:
        for k in ('author','journal'):
            if r[k+'_key']:
                yield ('serial',year,r['volume_key'],r['issue_key'],k,r[k+'_key'])


def evidence(a,b,similar):
    hits, flags, support = [], [], []
    for k in ('doi','pmid','year','volume','issue','journal','author','kind'):
        x,y = a[k+'_key'],b[k+'_key']
        if x and y:
            if x != y:
                flags.append(k+'_diff')
            elif k in ('doi','pmid'):
                hits.append(k)
            else:
                support.append(k)
    if a['main'] and a['main']==b['main']:
        hits.append('title')
    elif set(a['titles']).intersection(b['titles']):
        hits.append('alt_title')
    elif similar:
        hits.append('near_title')
    if a['main'] and b['main'] and a['main']!=b['main']:
        flags.append('title_diff')
    if a['pages_key'] and b['pages_key']:
        if a['ends']==b['ends']:
            support.append('pages')
        else:
            flags.append('pages_diff')
            if set(filter(None,a['ends'])).intersection(b['ends']):
                support.append('page_endpoint')
    cross = {a['lang'],b['lang']}=={'han','latin'}
    if cross:
        flags.append('cross_script')
    page = 'pages' in support or 'page_endpoint' in support
    counterpart = 'journal' in support or 'author' in support
    serial = 'volume' in support and 'issue' in support
    if 'year' in support and ((page and (counterpart or 'volume' in support or 'issue' in support))
                              or (serial and counterpart)):
        # An absent serial field is permitted. A contradictory one needs
        # independent support before opening a new cross-script candidate.
        contradiction = 'volume_diff' in flags or 'issue_diff' in flags
        if cross and (counterpart or not contradiction or hits):
            hits.append('cross_metadata')
        elif not cross and page and counterpart and not hits and a['main'] and b['main']:
            hits.append('metadata_only')
    if not hits:
        return None
    if 'page_endpoint' in support or ('cross_metadata' in hits and (not page or not serial)):
        flags.append('partial_locator')
    if any('check_version' in r['warnings'] for r in (a,b)):
        flags.append('version_check')
    if any('multiple_' in r['warnings'] or 'invalid_' in r['warnings'] for r in (a,b)):
        flags.append('check_fields')
    if a['main'] and b['main'] and re.findall(r'\d+',a['main']) != re.findall(r'\d+',b['main']):
        flags.append('title_numbers_diff')
    priority = ('conflict' if set(flags).intersection({
        'doi_diff','pmid_diff','year_diff','volume_diff','issue_diff','pages_diff',
        'kind_diff','version_check','check_fields','title_numbers_diff'})
        else 'identifier' if 'doi' in hits or 'pmid' in hits
        else 'title' if 'title' in hits or 'alt_title' in hits else 'manual')
    u,v = a['uid'],b['uid']
    return dict(pair_id=u+'__'+v,uid_a=u,uid_b=v,match='+'.join(hits),
                support='+'.join(support),flags='+'.join(flags),priority=priority,
                decision='pending',reviewer='',date='',rationale='')


def pairs(rows, opt, stats):
    # All exact keys use uncapped postings. For near titles, sort unique
    # trigrams by global rarity. Dice >= t implies intersection >=
    # t/(2-t) * max(len(A),len(B)). Both prefixes must share a gram.
    hist = Counter()
    for r in rows:
        if len(r['main']) >= opt.min_chars:
            hist.update(grams(r['main']))
    exact, blocks, prefix = (defaultdict(list) for _ in range(3))
    sets = []
    stats.update(compared=0,pairs=0,reason_counts={},flag_counts={},priorities={})
    def track(group, value):
        for k in filter(None,value.split('+')):
            group[k] = group.get(k,0)+1
    for i,r in enumerate(rows):
        candidates = set()
        keys = [(k,r[k+'_key']) for k in ('doi','pmid') if r[k+'_key']]
        keys.extend(('title',t) for t in r['titles'])
        for key in keys:
            candidates.update(exact[key])
            exact[key].append(i)
        for key in metadata(r):
            candidates.update(blocks[key])
            blocks[key].append(i)
        g = grams(r['main']) if len(r['main']) >= opt.min_chars else set()
        required = candidates.copy()
        sets.append(g)
        if g:
            # Integer arithmetic on a percentage. ceil(n*t/(200-t)).
            z = 200-opt.dice
            cut = len(g) - (len(g)*opt.dice+z-1)//z + 1
            for pos,term in enumerate(sorted(g,key=lambda s:(hist[s],s))[:cut]):
                # The first shared gram must have enough suffix left on BOTH sides.
                left = len(g)-pos
                for j,right,size in prefix[term]:
                    bound = opt.dice*(len(g)+size)
                    if 200*left >= bound and 200*right >= bound:
                        candidates.add(j)
                prefix[term].append((i,left,len(g)))
        for j in sorted(candidates):
            if stats['compared'] >= opt.max_checks:
                raise ValueError('comparison_limit')
            stats['compared'] += 1
            h = sets[j]
            score, near = '', False
            if h and g and rows[j]['main']!=r['main']:
                common = len(h.intersection(g))
                near = 200*common >= opt.dice*(len(g)+len(h))
                if not near and j not in required:
                    continue
                score = f'{2*common/(len(g)+len(h)):.5f}'
            elif h and g:
                score = '1.00000'
            result = evidence(rows[j],r,near)
            if result:
                if stats['pairs'] >= opt.max_pairs:
                    raise ValueError('pair_limit')
                stats['pairs'] += 1
                for key, name in [('match','reason_counts'),('flags','flag_counts'),
                                  ('priority','priorities')]:
                    track(stats[name],result[key])
                for suffix,rec in [('a',rows[j]),('b',r)]:
                    result.update({k+'_'+suffix:rec[k] for k in VIEW})
                yield dict(result,title_dice=score)


def utc():
    return datetime.now(timezone.utc).isoformat()


def run(opt):
    out = opt.out
    out.mkdir(exist_ok=False)
    log = dict(version=VERSION, started_utc=utc(), status='running', files=[],
               python=sys.version.split()[0],engine_sha256=digest(Path(__file__).read_bytes()),
               settings={k:v for k,v in vars(opt).items() if k not in ('inputs','out')},
               automatic_removals=0, outputs={})
    dump(out/'run.json',log)
    partial = out/'pairs.partial'
    try:
        rows = []
        seen = set()
        for i,path in enumerate(opt.inputs,1):
            info = dict(file_no=i,filename=path.name)
            log['files'].append(info)
            rows.extend(read_file(path,info,opt.encoding))
            info['same_bytes_as_previous'] = info['sha256'] in seen
            seen.add(info['sha256'])
        log['records'] = len(rows)
        log['possible_pairs'] = len(rows)*(len(rows)-1)//2
        log['warnings'] = dict(Counter(w for r in rows for w in r['warnings'].split('+') if w))
        write_csv(out/'records.csv',HEAD+TAIL,rows)
        log['outputs']['records.csv'] = digest((out/'records.csv').read_bytes())
        if opt.expect is not None and len(rows)!=opt.expect:
            raise ValueError('record_count_mismatch')
        if opt.inventory:
            log['status'] = 'inventory_only'
        else:
            write_csv(partial,PAIR,pairs(rows,opt,log))
            sha = hashlib.sha256()
            with partial.open('rb') as f:
                for chunk in iter(lambda:f.read(1024*1024), b''):
                    sha.update(chunk)
            log['outputs']['pairs.csv'] = sha.hexdigest()
            partial.rename(out/'pairs.csv')
            log['status'] = 'complete'
    except (OSError, ValueError, csv.Error) as err:
        log['status'] = 'incomplete'
        log['error'] = str(err) if isinstance(err,ValueError) else type(err).__name__
        if partial.exists():
            partial.unlink()
        raise
    finally:
        log['finished_utc'] = utc()
        dump(out/'run.json',log)
    return log


def main(args=None):
    p = argparse.ArgumentParser(description='M13 1.3 | offline, no merges or deletions')
    p.add_argument('inputs',type=Path,nargs='+',help='ordered CSV / TXT / ENW files')
    p.add_argument('--out',required=True,type=Path,help='new directory under existing parent')
    p.add_argument('--encoding',choices=['auto','utf-8-sig','utf-16','gb18030'],default='auto')
    p.add_argument('--expect',type=int,help='expected total input records before matching')
    p.add_argument('--inventory',action='store_true',help='record ledger only')
    p.add_argument('--dice',type=int,default=80,help='trigram Dice percent, 1..100')
    p.add_argument('--min-chars',type=int,default=10)
    p.add_argument('--max-pairs',type=int,default=100000)
    p.add_argument('--max-checks',type=int,default=3000000)
    opt = p.parse_args(args)
    if not (1<=opt.dice<=100 and opt.min_chars>=3 and opt.max_pairs>0 and opt.max_checks>0):
        p.error('invalid thresholds or limits')
    try:
        result = run(opt)
    except (OSError, ValueError, csv.Error) as err:
        p.exit(2,'M13 stopped: '+str(err)+'\n')
    print(json.dumps({k:result[k] for k in ('status','records','pairs','automatic_removals')
                      if k in result}))


if __name__ == '__main__':
    main()
