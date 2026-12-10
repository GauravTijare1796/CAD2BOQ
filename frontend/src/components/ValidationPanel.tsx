import React, { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import { apiClient } from '../api';
import type { LayerKind, LayerMappingData, LayerRule, ValidationData, ValidationFlagItem } from '../types';

export function FlagBadges({flags,elementId}:{flags:ValidationFlagItem[];elementId:string}) {
  const matching=flags.filter(flag=>flag.element_id===elementId);
  if (!matching.length) return null;
  return <div className="flex gap-1 flex-wrap my-2">{matching.map(flag=><span key={flag.id} title={flag.message} className="text-xs rounded border bg-amber-50 text-amber-900 px-2 py-1">{flag.code}</span>)}</div>;
}

export function AdvisoryFlags({data}:{data:ValidationData}) {
  return <section className="space-y-2"><h3 className="font-semibold">Advisory flags <span className="rounded bg-amber-100 text-amber-900 px-2 py-1 text-sm">{data.flags.length}</span></h3>
    <p className="text-sm">Advisory checks never change measurements, quantities or review decisions. These are inspection prompts, not compliance certification.</p>
    {data.stale && <p role="status" className="text-amber-800">Flags are out of date after an edit/review. Recheck advisory flags.</p>}
    {data.flags.length===0 && <p>{data.stale?'No current validation result.':'No advisory flags found by these checks.'}</p>}
    <div className="max-h-64 overflow-auto space-y-2">{data.flags.map(flag=><details key={flag.id} className="border rounded p-2 bg-white"><summary className="cursor-pointer"><span className="text-xs border rounded bg-amber-50 px-2 py-1 mr-2">{flag.code}</span>{flag.element_id && <strong className="mr-2">{flag.element_id}</strong>}{flag.message}</summary><pre className="text-xs whitespace-pre-wrap overflow-auto mt-2">{JSON.stringify(flag.details,null,2)}</pre></details>)}</div>
  </section>;
}

export function LayerMappingEditor({inventory,mapping,onChange,disabled}:{
  inventory:LayerMappingData['inventory'];mapping:Record<string,LayerRule>;
  onChange:(value:Record<string,LayerRule>)=>void;disabled:boolean;
}) {
  return <fieldset disabled={disabled} className="space-y-3 min-w-0"><legend className="font-semibold">Saved layer mappings and wall policy</legend>
    <p className="text-sm">Cleanup unions same-layer duplicates/overlap and snaps wall endpoints within 10 mm. Save mapping &amp; reprocess resets all reviews, element measurement edits and opening associations and makes the current BOQ stale. Historical versions are retained.</p>
    <p className="text-sm">Parallel lines are preserved by default. Select Double-line wall faces only when this layer represents paired faces. Unique coextensive pairs 0.05–0.60 m apart yield a centerline and extracted thickness; ambiguous candidates stay separate and flagged.</p>
    <div className="overflow-auto"><table className="w-full text-left text-sm"><thead><tr><th className="p-2">CAD layer / entities</th><th className="p-2">Interpret as</th><th className="p-2">Wall policy</th></tr></thead><tbody>
      {inventory.map(row=>{const rule=mapping[row.name];const wall=(rule?.type??row.detected_type)==='wall';return <tr className="border-t" key={row.name}><td className="p-2">{row.name} ({row.entity_count})</td><td className="p-2"><select aria-label={`Layer type for ${row.name}`} className="w-full border rounded p-2 bg-white" value={rule?.type??'auto'} onChange={e=>{
        const next={...mapping};if(e.target.value==='auto')delete next[row.name];else next[row.name]={type:e.target.value as LayerKind,wall_mode:'centerline'};onChange(next);
      }}><option value="auto">Automatic ({row.detected_type})</option>{['wall','door','window','room','dimension','text','ignore'].map(kind=><option key={kind} value={kind}>{kind}</option>)}</select></td>
        <td className="p-2">{wall?<select aria-label={`Wall policy for ${row.name}`} className="w-full border rounded p-2 bg-white" value={rule?.wall_mode??'centerline'} onChange={e=>onChange({...mapping,[row.name]:{type:'wall',wall_mode:e.target.value as LayerRule['wall_mode']}})}><option value="centerline">Preserve parallel centerlines</option><option value="double_line">Double-line wall faces</option></select>:<span>Not a wall layer</span>}</td></tr>;})}
    </tbody></table></div>
  </fieldset>;
}

export default function ValidationPanel({drawingId,revision,onReprocessed,onFlagsLoaded}:{
  drawingId:number;revision?:string;onReprocessed:()=>Promise<void>;
  onFlagsLoaded?: (flags:ValidationFlagItem[])=>void;
}) {
  const [saved,setSaved]=useState<LayerMappingData|null>(null);
  const [mapping,setMapping]=useState<Record<string,LayerRule>>({});
  const [data,setData]=useState<ValidationData|null>(null);
  const [busy,setBusy]=useState(false);
  const [dirty,setDirty]=useState(false);
  const draftIsDirty=useRef(false);
  const [error,setError]=useState('');
  const [notice,setNotice]=useState('');
  const [reload,setReload]=useState(0);
  useEffect(()=>{draftIsDirty.current=false;setDirty(false);setSaved(null);setData(null);},[drawingId]);
  useEffect(()=>{
    let active=true;
    Promise.all([apiClient.getLayerMapping(drawingId),apiClient.getValidation(drawingId)]).then(([m,v])=>{
      if(!active)return;setSaved(m.data);if(!draftIsDirty.current){setMapping(m.data.layers);setDirty(false);}setData(v.data);onFlagsLoaded?.(v.data.flags);setError('');
    }).catch(err=>{if(active)setError(axios.isAxiosError(err)?String(err.response?.data?.detail??err.message):'Failed to load layer mappings/validation');});
    return()=>{active=false;};
  },[drawingId,revision,reload,onFlagsLoaded]);
  const run=async(operation:()=>Promise<void>)=>{setBusy(true);setError('');setNotice('');try{await operation();}catch(err){setError(axios.isAxiosError(err)?String(err.response?.data?.detail??err.message):'Request failed. Please retry.');}finally{setBusy(false);}};
  return <section className="my-4 border rounded bg-slate-50 p-4 space-y-4 min-w-0">
    <h2 className="text-lg font-bold">Drawing validation and layer mapping</h2>
    {error && <p role="alert" className="text-red-800 bg-red-50 p-3 rounded">{error}</p>}{notice && <p role="status" className="bg-green-50 p-3 rounded">{notice}</p>}
    {!saved && !error && <p role="status">Loading saved validation…</p>}
    {data && <AdvisoryFlags data={data}/>}
    <div className="flex gap-3 flex-wrap"><button className="border rounded px-3 py-2 bg-white disabled:opacity-50" disabled={busy} onClick={()=>run(async()=>{const result=await apiClient.recheckValidation(drawingId);setData(result.data);onFlagsLoaded?.(result.data.flags);setNotice('Advisory flags saved. Quantities and review decisions unchanged.');})}>Recheck advisory flags</button><button className="border rounded px-3 py-2 bg-white disabled:opacity-50" disabled={busy||dirty} onClick={()=>setReload(n=>n+1)}>Reload saved validation</button></div>
    {saved && <details><summary className="cursor-pointer font-semibold">Layer mappings / cleanup policy</summary><form className="mt-3 space-y-3" onSubmit={e=>{e.preventDefault();run(async()=>{
      const result=await apiClient.saveLayerMapping(drawingId,mapping);setNotice(result.data.warning);draftIsDirty.current=false;setDirty(false);await onReprocessed();setReload(n=>n+1);
    });}}><LayerMappingEditor inventory={saved.inventory} mapping={mapping} onChange={value=>{draftIsDirty.current=true;setMapping(value);setDirty(true);setNotice('');}} disabled={busy}/>
      <p className="text-sm" role="status">{dirty?'Unsaved mapping draft.':'Mapping loaded from the database.'}</p><button type="submit" className="rounded px-4 py-2 bg-blue-700 text-white disabled:opacity-50" disabled={busy}>Save mapping &amp; reprocess</button>
      <p className="text-sm">Last cleanup: {saved.cleanup.wall_entities_before??'not processed'} wall entities before, {saved.cleanup.wall_entities_after??'not processed'} after; {saved.cleanup.snaps?.length??0} endpoint snaps. These are operations, not an accuracy score.</p>
    </form></details>}
  </section>;
}
