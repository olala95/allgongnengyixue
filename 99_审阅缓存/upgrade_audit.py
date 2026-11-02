from pathlib import Path
import csv, hashlib, importlib.util, json, re, zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '04_方案编写工作区/20261102_架构优化升级与模块补齐'
CACHE = ROOT / '99_审阅缓存/架构优化升级_20261102'
OUT.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('extract_existing', ROOT / '99_审阅缓存/提取文档.py')
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)
extensions = {'.docx', '.xlsx', '.md', '.json', '.yaml', '.yml', '.sql'}
folders = ['01_项目总控', '02_架构与跨模块契约', '03_模块方案',
           '04_方案编写工作区/20261102_架构整合修订',
           '90_来源资料包/Agent项目_当前工作资料包_20261031']
paths = [ROOT / '00_先看这里.md', ROOT / '04_方案编写工作区/方案定稿工作区_20261031/编写约定.md']
paths += [p for folder in folders for p in (ROOT / folder).rglob('*') if p.is_file() and p.suffix.lower() in extensions]
paths = sorted(set(paths))
protected = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for f in ['01_项目总控', '02_架构与跨模块契约', '03_模块方案', '90_来源资料包']
             for p in (ROOT / f).rglob('*') if p.is_file()}
snapshot = CACHE / 'protected_originals.json'
if snapshot.exists():
    assert json.loads(snapshot.read_text(encoding='utf-8')) == protected, '原件发生变化'
else:
    snapshot.write_text(json.dumps(protected, ensure_ascii=False, indent=2), encoding='utf-8')
corpus = []
for i, p in enumerate(paths, 1):
    text = extractor.extract(p) if p.suffix.lower() in {'.docx', '.xlsx'} else p.read_text(encoding='utf-8-sig')
    extra = []
    if p.suffix.lower() in {'.docx', '.xlsx'}:
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if re.search(r'word/(header\d+|footer\d+|footnotes|endnotes|comments)\.xml$|xl/comments\d+\.xml$', n):
                    el = ET.fromstring(z.read(n))
                    words = [e.text for e in el.iter() if e.tag.endswith('}t') and e.text]
                    if words:
                        extra.append('EXTRA_PART ' + n + ': ' + ' '.join(words))
    text += '\n' + '\n'.join(extra)
    rel = p.relative_to(ROOT).as_posix()
    sid = f'S{i:03}'
    (CACHE / (sid + '.txt')).write_text(text, encoding='utf-8')
    corpus.append({'id': sid, 'path': rel, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
                   'bytes': p.stat().st_size, 'characters': len(text), 'lines': text.splitlines(),
                   'extra_parts': len(extra)})
(CACHE / 'corpus.json').write_text(json.dumps(corpus, ensure_ascii=False), encoding='utf-8')
ledger = [{k: v for k, v in c.items() if k != 'lines'} for c in corpus]
(OUT / '全文读取清单与源文件指纹.json').write_text(json.dumps({
    'status': 'FULL_TEXT_EXTRACTED_AND_INDEXED', 'semantic_review': '见逐文件缺陷定位表；提取成功不等于设计通过',
    'source_files': len(ledger), 'source_characters': sum(c['characters'] for c in ledger),
    'protected_files': len(protected), 'files': ledger}, ensure_ascii=False, indent=2), encoding='utf-8')
topics = {
    'BASELINE': r'唯一|基线|CR-.{0,16}03[23]|FACT01|Single.Writer|Writer|Owner|subject_person_id|acting_person_id|actor_person_id|consent_scope|consent_version',
    'STORAGE': r'Postgre|pgvector|向量|Neo4j|图数据库|Redis|Kafka|Rabbit|Outbox|Inbox|事务|JSONB|GIN|AGE|BM25',
    'FACT': r'假设|hypothes|effective_time|recorded_time|valid_until|TTL|衰减|过期|双时态|SUPERSEDED|CONFLICT|来源|source_tier',
    'ROUTER': r'路由|Fast.Path|Slow.Path|Planner|Executor|Verifier|反思|重试|预算|SSE|追问|澄清|EVOI|幂等|状态机',
    'REVOKE': r'撤权|撤销|RLS|隔离|脱敏|PII|取消|Cancellation|consent|授权|隐私',
    'BOUNDARY': r'红旗|特殊人群|DSSI|UL|DRIs|求解|确定性|LLM|算术|五大|五类|审核|审核任务|审核决定',
}
for c in corpus:
    c['hits'] = {topic: [i + 1 for i, line in enumerate(c['lines']) if re.search(pattern, line, re.I)] for topic, pattern in topics.items()}
(CACHE / 'corpus.json').write_text(json.dumps(corpus, ensure_ascii=False), encoding='utf-8')
print(json.dumps({'files': len(corpus), 'characters': sum(c['characters'] for c in corpus),
                  'protected_files': len(protected), 'cache': str(CACHE)}, ensure_ascii=False))
for c in corpus:
    print(f'{c["id"]}\t{len(c["lines"])}\t{c["path"]}')
