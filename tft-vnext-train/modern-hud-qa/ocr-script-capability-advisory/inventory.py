"""Metadata-only authorized project recognizer inventory; no external retrieval."""
import hashlib,json
from pathlib import Path
from router import audited_models,load_prior
D=Path(__file__).resolve().parent;ROOT=D.parents[2]
BEST=ROOT/'tft-public-footage/ocr-reuse-report'
def sha(b):return hashlib.sha256(b).hexdigest()
def result():
    m=audited_models();prior=load_prior()
    manifest=prior.read_pinned(BEST/'download-manifest.json','a5d587414b3f497f95bd7025d4b723209b090b301b967e46574ca60f1943f1a8')
    refs=[r for r in json.loads(manifest) if r['source_path']=='eng.traineddata']
    b=prior.read_pinned(BEST/'tesseract-best/eng.traineddata','8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba')
    if len(refs)!=1 or refs[0]['sha256']!=sha(b) or refs[0]['bytes']!=len(b):raise ValueError('official English best manifest mismatch')
    installed=prior.read_pinned(prior.TESS,prior.PINS['ENG'])
    c=b[15393145:15393145+6360];d=installed[4105682:4105682+6360]
    if c!=d:raise ValueError('additional English dictionary differs')
    allowed_roots=['tft-public-footage','tft-vnext-train','tft-progress','tft-cloud-test','tft-intelligence','tft-leopard-public','tft-static-checkpoint','tft-vision-next']
    files=[]
    for p in [ROOT/q for q in allowed_roots]:
        for a in p.rglob('*'):
            if a.is_symlink() or not a.is_file():continue
            n=a.name.lower()
            if a.suffix.lower() in {'.onnx','.traineddata','.pdmodel','.pdiparams'} or ('ocr' in n and a.suffix.lower() in {'.pt','.pth','.bin','.safetensors'}):files.append(a)
    # Additional custom OCR files may use numeric-specific .npz / torch weights.
    # Inspect their source contracts; inventory extension scan is not universal.
    custom={'sequence_ocr_numeric':'db9937d1d0f9dbb9875dc26b1b0bf55dc66121300ed8e663211f2e23fecf05e3','numeric_ctc_generated':'2d73108d72614131d40705118819488ac10bc9089b66f5691a3e92bcdc16343f'}
    prior.read_pinned(ROOT/'tft-vnext-train/sequence-ocr/train_ocr.py',custom['sequence_ocr_numeric'])
    prior.read_pinned(ROOT/'tft-progress/numeric-ctc-synthetic/generator.py',custom['numeric_ctc_generated'])
    by={}
    for p in files:
        n=p.name
        if n in ('PP-OCRv6_rec_tiny.onnx','PP-OCRv6_rec_medium.onnx','inference.onnx'):k='previously_hash_verified_PP_recognition'
        elif n=='eng.traineddata':k='extra_provenance_checked_English'
        elif n in ('sigmoid.onnx','mul_1.onnx','logreg_iris.onnx') and 'onnxruntime/datasets' in str(p):k='runtime_examples_not_OCR'
        elif n in ('mnv3s_feat_fp16.onnx','model_quantized.onnx') and 'current-set19-identity/private/pretrained' in str(p):k='image_feature_encoder_not_OCR'
        else:k='undetermined_no_authorization_for_routing'
        by[k]=by.get(k,0)+1
    installed_languages=sorted(p.stem for p in prior.TESS.parent.glob('*.traineddata'))
    return {'scope':'Metadata inventory in named project trees and installed Tesseract tessdata only; no universal machine scan or new weights, no inference. Existing authorized local vocabulary capability from prior audit. Unknown/unpinned files never activated.','workspace_matching_asset_files':len(files),'file_classes':by,'installed_tesseract_languages':installed_languages,'osd_is_orientation_script_detection_not_text_recognition':True,'extra_best_english_model_sha256':sha(b),'extra_best_lexical_component_sha256':sha(c),'extra_best_lexical_dictionary_exact_equal_installed':True,'existing_numeric_heads_checked_source_only':custom,'dictionary_script_inventory':{k:prior.script_inventory(v) for k,v in m.items()},'suitable_known_korean_or_thai_route':False,'negative_inventory_limit':'No matching authorized capable recognizer in checked project assets; filenames and known custom numeric source contracts are not universal discovery of hidden machine models.'}
if __name__=='__main__':print(json.dumps(result(),indent=2))
