"""Compare captured pre-Step-8 output with raw cleanup and explicit policy runs."""
import json
from pathlib import Path
import sys

if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from benchmark.evaluate import evaluate_corpus,evaluate_case,load_manifest,write_reports


def compare(root):
    root=Path(root)
    before=json.loads((root/'step8_before.json').read_text(encoding='utf-8'))
    after=evaluate_corpus(root)
    if before['manifest_sha256']!=after['manifest_sha256']:
        raise ValueError('Before/after manifests differ; do not compare different corpora')
    write_reports(root,after)
    baseline={d['drawing_id']:d for d in before['drawings']}
    configured=[]; rows=[]; regressions=[]
    manifest={row['drawing_id']:row for row in load_manifest(root)}
    for raw in after['drawings']:
        old=baseline[raw['drawing_id']]
        policy={}
        if raw['scenario']=='unmapped_layers':
            policy={f'LAYER_{index}':{'type':kind} for index,kind in enumerate(('wall','door','window','room'),1)}
        elif raw['scenario']=='double_line_walls':
            policy={'WALL':{'type':'wall','wall_mode':'double_line'}}
        configured_result={key:raw[key] for key in ('drawing_id','scenario','source','quality')}
        try:
            configured_result.update(evaluate_case(root,manifest[raw['drawing_id']],layer_mapping=policy))
        except Exception as error:
            configured_result.update(status='error',error=str(error),explicit_layer_mapping=policy)
        configured.append(configured_result)
        regressed=raw['status']=='error' and old['status']!='error'
        if old['status']!='error' and raw['status']!='error':
            regressed=regressed or any(raw['quantity_errors'][key]['absolute']>value['absolute']+value['tolerance']
                for key,value in old['quantity_errors'].items())
            regressed=regressed or any(raw['metrics'][kind]['fp']>value['fp'] or raw['metrics'][kind]['fn']>value['fn']
                for kind,value in old['metrics'].items())
        if regressed: regressions.append(raw['drawing_id'])
        rows.append({'drawing_id':raw['drawing_id'],'scenario':raw['scenario'],
            'before':old['status'],'raw_after':raw['status'],'configured':configured_result['status']})
    configured_report={'stage':'Explicit illustrative mappings/policies; NOT raw pre-correction accuracy',
        'real_count':after['real_count'],'synthetic_count':after['synthetic_count'],'drawings':configured}
    (root/'step8_configured.json').write_text(json.dumps(configured_report,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    summary={'before_mismatches':before['mismatch_count'],'raw_after_mismatches':after['mismatch_count'],
        'raw_execution_failures':after['execution_failures'],'raw_clean_gate':after['clean_gate_passed'],
        'configured_mismatches':sum(d['status']=='mismatch' for d in configured),
        'configured_errors':sum(d['status']=='error' for d in configured),
        'raw_regressions':regressions,'real_count':after['real_count'],'rows':rows}
    (root/'step8_comparison.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    lines=['# Step 8 before/after comparison','',
        'Same 40 synthetic drawings, unchanged annotations/checksums and matching tolerances. Real N=0; real performance not evaluated.',
        'Before: captured run after restoring checkout line endings to their recorded checksums, before cleanup changes.',
        'Raw after: default deterministic cleanup, no custom mapping, parallel centerlines preserved.',
        'Configured experiment: LAYER_1/2/3/4 explicitly mapped to wall/door/window/room for unmapped cases; WALL explicitly set to double_line for double-face cases. This supplied semantic knowledge is not raw accuracy or a trained model.',
        'Five unitless cases remain provisional even if quantities match. Quantities are gross benchmark quantities; Step 7 net-cost rules are not substituted.', '',
        f"Before mismatches: {summary['before_mismatches']}. Raw after: {summary['raw_after_mismatches']}. Execution errors: {summary['raw_execution_failures']}.",
        f"Clean quantity gate: {summary['raw_clean_gate']}. Raw regressions: {regressions or 'none under the declared matching/quantity protocol'}.",
        f"Configured mismatches: {summary['configured_mismatches']}; configured errors: {summary['configured_errors']}.",'',
        '| Drawing | Scenario | Before | Raw after | Explicitly configured |','| --- | --- | --- | --- | --- |']
    lines += ['| '+' | '.join([r['drawing_id'],r['scenario'],r['before'],r['raw_after'],r['configured']])+' |' for r in rows]
    lines += ['','Detailed raw P/R/F1, quantities, failure cases and hashes: report.md, results.json and CSVs. Configured traces and per-class metrics: step8_configured.json.',
        'The initial checkout-error run is preserved in step8_before_checkout_error.json: 40 checksum execution failures. CRLF-to-LF bytes were restored only where the result matched the existing manifest SHA-256; reference values were not changed. .gitattributes now protects generated bytes.','']
    (root/'step8_comparison.md').write_text('\n'.join(lines),encoding='utf-8')
    return summary


if __name__=='__main__':
    result=compare(Path(__file__).resolve().parent)
    print(json.dumps({key:value for key,value in result.items() if key!='rows'},sort_keys=True))
    raise SystemExit(int(result['raw_execution_failures']>0 or result['raw_clean_gate'] is not True or bool(result['raw_regressions']) or result['configured_errors']>0 or result['configured_mismatches']>0))
