"""Dictionary-only representability of frozen real Wave3 labels; no runtime session or inference."""
import hashlib,json,collections,re,unicodedata
from pathlib import Path
import yaml
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
AQ=ROOT/'tft-vnext-train/modern-global-acquisition'
OCR=ROOT/'tft-vnext-train/pretrained-ocr'
V5=ROOT/'tft-public-footage/native-direct/level-ppv5-mobile-audit'
TESS=Path('/usr/share/tesseract-ocr/5/tessdata/eng.traineddata')
PINS={
 'SHOP':'37f5ace41a29a0e22d5f6f1dbdaf288b6c5c1ca92d3a3449295fa5bd043c83ce',
 'HUD':'5ecdb53dbb9ab1d1cd5f3badd71ab375fd5380c07c14c8535b6a0974808628e7',
 'TINY':'e16e242de5937ad92609223f19bc2aff3727ee40b095f996907c24749bad251b',
 'MEDIUM':'eef444829dbbe18d7fea59a3f6eb75647518d2b3a9568d27c92e42940204894b',
 'V5_GRAPH':'da72dc72ca4dc220df0dfde68c1dedc31c58d3e76a25871122e5056227d50092',
 'V5_YAML':'5dfeb2777f6d0db8177d8128a8acfcf6e6276dc4ac73ea3bf0dc06d6a5e85d8e',
 'ENG':'7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2'}
CODE={
 'tft-public-footage/native-direct/compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca',
 'tft-public-footage/native-highres/predictor.py':'bbfce09aa2d3e7a0a9345ec68fbf5ab98b22ac5b131df227682bc4371e8e4737',
 'tft-vnext-train/pretrained-ocr/probe.py':'4e64ebfa2af2a14ff241c8e958206ce8ee131859f1af0e7c23c2cf67b7e8dea5',
 'tft-vnext-train/pretrained-ocr/medium_probe.py':'31e21429400327c0b34036b45fde57a429fef4f13d06b40e1c9e5bc6762dcda1',
 'tft-public-footage/native-direct/level-ppv5-mobile-audit/v5_reader.py':'3a40f840cc41b9fbae0e2e6950ad48498a4c5b136316f4cda913528068389b4e',
 'tft-vnext-train/current-set19-identity/shop_evidence_cascade.py':'8438a1144b2310ba3ea1b6ac1237351eb264bf99202542cc14e66aa5c75de371'}
def read_pinned(p,h):
    b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!=h:raise ValueError('pin mismatch: '+p.name)
    return b
def varint(b,i):
    n=0
    for s in range(0,70,7):
        if i>=len(b):raise ValueError('truncated varint')
        x=b[i];i+=1;n|=(x&127)<<s
        if not x&128:return n,i
    raise ValueError('invalid varint')
def fields(b):
    i=0
    while i<len(b):
        key,i=varint(b,i);n=key>>3;w=key&7
        if n<=0:raise ValueError('bad protobuf field')
        if w==0:v,i=varint(b,i)
        elif w in (1,2,5):
            if w==2:sz,i=varint(b,i)
            else:sz=8 if w==1 else 4
            if i+sz>len(b):raise ValueError('truncated field')
            v=b[i:i+sz];i+=sz
        else:raise ValueError('unsupported protobuf wire type')
        yield n,w,v
def only(block,tag):
    v=[v for n,w,v in fields(block) if n==tag]
    if len(v)!=1:raise ValueError('expected one field')
    return v[0]
def graph_info(model):
    b=memoryview(model);graph=only(b,7);outputs=[v for n,w,v in fields(graph) if n==12]
    if len(outputs)!=1:raise ValueError('expected one recognition output')
    typ=only(outputs[0],2);tensor=only(typ,1);shape=only(tensor,2)
    dims=[v for n,w,v in fields(shape) if n==1]
    if len(dims)!=3:raise ValueError('not 3D sequence output')
    classes=only(dims[-1],1)
    meta={}
    for n,w,v in fields(b):
        if n==14:
            k=bytes(only(v,1)).decode();value=bytes(only(v,2)).decode()
            if k in meta:raise ValueError('duplicate metadata key')
            meta[k]=value
    return classes,meta
def ctc_vocab(tokens,classes):
    vocab=['']+tokens+[' ']
    if len(vocab)!=classes or len(set(vocab))!=len(vocab) or any(not isinstance(x,str) or not x for x in tokens):raise ValueError('graph/vocab mismatch')
    return vocab
def segmentable(s,vocab):
    # Exact Unicode-codepoint sequence, no normalization or guessed text.
    # Search finite token concatenation, not merely per-character membership:
    # multi-codepoint tokens can represent a sequence even if parts aren't IDs.
    if not isinstance(s,str) or not s:return False
    by=collections.defaultdict(set)
    for t in vocab:
        if t:by[t[0]].add(t)
    reach={0}
    for i in range(len(s)):
        if i not in reach:continue
        for tok in by.get(s[i],()):
            if s.startswith(tok,i):reach.add(i+len(tok))
    return len(s) in reach
def tesseract_lexical(s,chars):
    # Tesseract word spacing is handled by its recognizer/layout. This is only
    # nonspace literal lexical character representability, not CTC blank/recoder.
    return isinstance(s,str) and bool(s) and segmentable(''.join(c for c in s if not c.isspace()),chars)
def script_inventory(v):
    def hangul(c):return '\u1100'<=c<='\u11ff' or '\u3130'<=c<='\u318f' or '\uac00'<=c<='\ud7af'
    def thai(c):return '\u0e00'<=c<='\u0e7f'
    return {'tokens_with_hangul':sum(any(hangul(c) for c in x) for x in v),'tokens_with_thai':sum(any(thai(c) for c in x) for x in v),'tokens_with_latin':sum(any('LATIN' in unicodedata.name(c,'') for c in x) for x in v),'all_ascii_digits':all(str(i) in v for i in range(10)),'ascii_stage_hyphen':'-' in v}
def get_models():
    for n,h in CODE.items():read_pinned(ROOT/n,h)
    ret={}
    for label,file,pin in [('ppocrv6_tiny','PP-OCRv6_rec_tiny.onnx','TINY'),('ppocrv6_medium','PP-OCRv6_rec_medium.onnx','MEDIUM')]:
        classes,m=graph_info(read_pinned(OCR/file,PINS[pin]))
        ret[label]=ctc_vocab(m['character'].splitlines(),classes)
    cfg=yaml.safe_load(read_pinned(V5/'private/inference.yml',PINS['V5_YAML']))
    if cfg['Global']['model_name']!='PP-OCRv5_mobile_rec' or cfg['PostProcess']['name']!='CTCLabelDecode':raise ValueError('v5 model identity mismatch')
    classes,meta=graph_info(read_pinned(V5/'private/inference.onnx',PINS['V5_GRAPH']))
    ret['ppocrv5_mobile']=ctc_vocab(cfg['PostProcess']['character_dict'],classes)
    b=read_pinned(TESS,PINS['ENG'])
    # Offsets fixed by combine_tessdata -d for this exact traineddata SHA.
    # The leading four NUL bytes are a serialized component prefix.
    chunk=b[4105682:4105682+6360]
    if chunk[:4]!=bytes(4):raise ValueError('unexpected unicharset prefix')
    lines=chunk[4:].decode('utf-8').splitlines()
    if int(lines[0])!=len(lines)-1:raise ValueError('unicharset size mismatch')
    chars={ln.split()[0] for ln in lines[1:]};chars-={'NULL','Joined','|Broken|0|1'}
    ret['tesseract_eng_lexical_only']=sorted(chars)
    return ret
def references():
    shop=json.loads(read_pinned(AQ/'PRIVATE-wave3-own-shop-blind-geometry-receipt.json',PINS['SHOP']))
    hud=json.loads(read_pinned(AQ/'PRIVATE-wave3-independent-hud-labels.json',PINS['HUD']))
    if shop['model_outputs_consulted'] is not False:raise ValueError('not independent manual receipt')
    group={f['source_sha256']:f for f in shop['frames']}
    if len(group)!=3 or set(group)!={f['source_sha256'] for f in hud}:raise ValueError('source membership mismatch')
    labels=[];unknown=collections.Counter()
    for f in shop['frames']:
        direct=bool(f['layout_supported_for_full_viewport'])
        for s in f['slots']:
            if s['status']!='visible_occupied':
                unknown['shop_'+s['status']]+=1;continue
            if type(s['printed_name']) is not str or type(s['printed_price']) is not int:raise ValueError('wrong reference type')
            typ='korean' if s['locale']=='ko_KR' else 'english_printed'
            grouping=('indexed_direct' if direct and s['slot_index'] is not None else 'cropped_unindexed')
            labels.append((grouping+'_name_'+typ,s['printed_name']))
            labels.append((grouping+'_price_numeric',str(s['printed_price'])))
    for f in hud:
        for x in f['fields']:
            if not x['visible']:
                unknown['hud_hidden_or_unreadable_'+x['field']]+=1;continue
            if x['field'] not in ('stage','level','gold'):raise ValueError('unknown field')
            # integer level/gold values are canonical numeric semantic probes;
            # do not fabricate Korean/Thai/full localized level prefixes.
            labels.append(('hud_'+x['field']+'_canonical_numeric',str(x['value'])))
    return labels,unknown
def run():
    models=get_models();refs,unknown=references();summary={}
    ort_meta=read_pinned(OCR/'private_deps/onnxruntime-1.23.2.dist-info/METADATA','0681c4f873cc6fdd4f27591efa63e630b79d09f0a00f4a211a1463b7c4893f23')
    if b'Version: 1.23.2\n' not in ort_meta:raise ValueError('runtime metadata mismatch')
    read_pinned(Path('/usr/lib/x86_64-linux-gnu/libtesseract.so.5'),'66b27d857aa90bb7a31059c65bb624e918e96a7c276699bd5ac5dca4cf1ba322')
    for k,v in models.items():
        out=collections.defaultdict(collections.Counter)
        for typ,s in refs:
            ok=tesseract_lexical(s,v) if k.startswith('tesseract') else segmentable(s,v)
            out[typ].update(['representable' if ok else 'unrepresentable'])
        summary[k]={'token_inventory_size_includes_blank_space_for_PP_CTC':len(v),'blank_index':None if k.startswith('tesseract') else 0,'space_index':None if k.startswith('tesseract') else len(v)-1,'script_inventory_not_language_coverage':script_inventory(v),'coverage':out}
    return {'scope':'Actual frozen Wave3 prior-development text representability only. Three static edited source groups, no runtime inference, calibration, accuracy or promotion. Existing shop English Tesseract audited via lexical unicharset, no recoder/blank inference; PP v6 tiny is active HUD, medium and v5 mobile research alternatives.','reference_sequences':len(refs),'actual_printed_name_literals':sum('_name_' in k for k,v in refs),'canonical_numeric_probes':sum('_name_' not in k for k,v in refs),'runtime_metadata':{'onnxruntime_package_version':'1.23.2','package_metadata_sha256':'0681c4f873cc6fdd4f27591efa63e630b79d09f0a00f4a211a1463b7c4893f23','tesseract_shared_library_sha256':'66b27d857aa90bb7a31059c65bb624e918e96a7c276699bd5ac5dca4cf1ba322','observed_tesseract_version':'5.5.0','runtime_session_created':False},'nonvisible_unscored':unknown,'Thai_literal_label_count':0,'models':summary,'pins':PINS,'no_raw_literals_exported':True,'route_caution':'No locale inference from shared digits or English printed names; no Thai literal truth. Dictionary support is necessary, not sufficient for actual OCR, grammar, ROI or scene support.'}
if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))
