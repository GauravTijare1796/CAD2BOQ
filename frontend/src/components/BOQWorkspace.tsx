import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { Link, useParams } from 'react-router-dom';
import { apiClient } from '../api';
import type { CostConfig, CostRule, CostSnapshot, CostTemplate, Drawing, Element, VersionDiff, VersionHeader } from '../types';

const field = 'border rounded px-2 py-2 w-full bg-white text-slate-900';
const button = 'border rounded px-4 py-2 disabled:opacity-50';
const emptyConfig: CostConfig = { template_id: null, opening_map: {}, rates: {}, manual_items: [], contingency_percent: '0' };
const emptyRule: CostRule = { key: 'new_rule', element_type: 'wall', description: 'New work item', formula: 'length * height * thickness', unit: 'm3', category: 'Masonry', rate: '0' };
const blankTemplate = (): CostTemplate => ({ name: 'My local schedule', source: 'User-entered sample; verify locally', source_date: new Date().toISOString().slice(0, 10), rules: [{ ...emptyRule }] });
const copyTemplate = (t: CostTemplate): CostTemplate => ({ ...t, name: `${t.name} (copy)`, rules: t.rules.map(({ id: _id, ...r }) => r) });
function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map(item => `${item.loc?.join('.')}: ${item.msg}`).join('; ');
  }
  return error instanceof Error ? error.message : 'Request failed. Please retry.';
}

export function CostConfigEditor({ templates, config, elements, onChange, disabled }: {
  templates: CostTemplate[]; config: CostConfig; elements: Element[]; onChange: (config: CostConfig) => void; disabled: boolean;
}) {
  const template = templates.find(t => t.id === config.template_id);
  const accepted = elements.filter(e => ['verified', 'modified'].includes(e.verification_status));
  const walls = accepted.filter(e => e.type === 'wall');
  const openings = accepted.filter(e => ['door', 'window'].includes(e.type));
  return <fieldset disabled={disabled} className="space-y-4 min-w-0">
    <legend className="text-xl font-semibold mb-3">Rules and rates</legend>
    <p className="p-3 bg-amber-50 border rounded">SAMPLE RATES - replace with your local DSR/CPWD schedule. Defaults are illustrative INR rates, not a certified schedule.</p>
    <label className="block">Saved template<select aria-label="Saved template" className={field} value={config.template_id ?? ''} onChange={e => onChange({ ...config, template_id: Number(e.target.value) || null, rates: {} })}>
      <option value="">Choose a template</option>{templates.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
    </select></label>
    {template && <><p className="text-sm">Source: {template.source} | Date: {template.source_date}. Rate edits are user-entered overrides. Create a template copy to record a different source/date.</p>
      <div className="overflow-auto"><table className="w-full text-left text-sm"><thead><tr>{['Work / rule', 'Formula', 'Unit', 'Category', 'Rate (INR)'].map(x => <th key={x} className="p-2">{x}</th>)}</tr></thead>
        <tbody>{template.rules.map(rule => <tr key={rule.key} className="border-t"><td className="p-2">{rule.description}<small className="block">{rule.key}</small></td><td className="p-2 font-mono">{rule.formula}</td><td className="p-2">{rule.unit}</td><td className="p-2">{rule.category}</td>
          <td className="p-2 min-w-32"><input aria-label={`Rate for ${rule.key}`} className={field} inputMode="decimal" value={config.rates[rule.key] ?? rule.rate} onChange={e => onChange({ ...config, rates: { ...config.rates, [rule.key]: e.target.value } })} /></td></tr>)}</tbody></table></div></>}
    <h3 className="font-semibold">Opening associations</h3>
    <p className="text-sm">Assign every accepted door/window to its wall. Geometry validates placement; overlapping deductions stop generation. Dimensions are in metres. Default wall heights/thicknesses and opening sizes are assumed unless marked user-entered or extracted in Verification. Window sill defaults to an assumed 0.9 m, door sill to 0 m.</p>
    {openings.length === 0 && <p>No accepted openings to deduct.</p>}
    {openings.map(opening => <label className="block" key={opening.element_id}>{opening.element_id} ({opening.type}, {opening.measurements.width} × {opening.measurements.height} m)
      <select aria-label={`Wall for ${opening.element_id}`} className={field} value={config.opening_map[opening.element_id] ?? ''} onChange={e => { const map = { ...config.opening_map }; if (e.target.value) map[opening.element_id] = e.target.value; else delete map[opening.element_id]; onChange({ ...config, opening_map: map }); }}>
        <option value="">Choose associated wall</option>{walls.map(w => <option key={w.element_id} value={w.element_id}>{w.element_id} — {w.measurements.length} m</option>)}</select></label>)}
    {Object.keys(config.opening_map).some(key => !openings.some(o => o.element_id === key)) && <p role="alert" className="text-amber-800">Saved associations include removed/rejected openings. <button type="button" className="underline" onClick={() => onChange({ ...config, opening_map: Object.fromEntries(Object.entries(config.opening_map).filter(([key]) => openings.some(o => o.element_id === key))) })}>Remove obsolete associations from draft</button></p>}
    <h3 className="font-semibold">Manual items</h3><p className="text-sm">User-entered quantities, not CAD measurements. Add/edit drafts, then Save configuration.</p>
    {config.manual_items.map((item, index) => <div key={index} className="border rounded p-3 grid sm:grid-cols-3 gap-3">
      {(['description', 'category', 'quantity', 'rate'] as const).map(key => <label key={key}>{key}<input aria-label={`Manual ${index + 1} ${key}`} className={field} value={item[key]} onChange={e => onChange({ ...config, manual_items: config.manual_items.map((row, i) => i === index ? { ...row, [key]: e.target.value } : row) })} /></label>)}
      <label>Unit<select className={field} value={item.unit} onChange={e => onChange({ ...config, manual_items: config.manual_items.map((row, i) => i === index ? { ...row, unit: e.target.value as typeof item.unit } : row) })}>{['item', 'm', 'm2', 'm3', 'nos'].map(x => <option key={x}>{x}</option>)}</select></label>
      <button type="button" className={button} onClick={() => onChange({ ...config, manual_items: config.manual_items.filter((_, i) => i !== index) })}>Remove draft item</button></div>)}
    <button type="button" className={button} onClick={() => onChange({ ...config, manual_items: [...config.manual_items, { description: 'Site clearance', category: 'Site', unit: 'item', quantity: '1', rate: '0' }] })}>Add manual item to draft</button>
    <label className="block max-w-xs">Contingency percent<input aria-label="Contingency percent" className={field} value={config.contingency_percent} inputMode="decimal" onChange={e => onChange({ ...config, contingency_percent: e.target.value })} /></label>
  </fieldset>;
}

export function TemplateEditor({ draft, onChange, disabled }: { draft: CostTemplate; onChange: (value: CostTemplate) => void; disabled: boolean }) {
  const changeRule = (index: number, patch: Partial<CostRule>) => onChange({ ...draft, rules: draft.rules.map((r, i) => i === index ? { ...r, ...patch } : r) });
  return <fieldset disabled={disabled} className="space-y-3 min-w-0"><legend className="font-semibold">Create a saved template copy</legend>
    <p className="text-sm">Saved templates are copied when edited here. Existing snapshots keep their original rules and rates. Formulas allow measurements, numeric constants and + - * /; calls and attribute access are rejected.</p>
    <div className="grid md:grid-cols-3 gap-3">{(['name', 'source', 'source_date'] as const).map((key, i) => <label key={key}>{['Template name', 'Rate source', 'Source date'][i]}<input required aria-label={['Template name', 'Rate source', 'Source date'][i]} type={key === 'source_date' ? 'date' : 'text'} className={field} value={draft[key]} onChange={e => onChange({ ...draft, [key]: e.target.value })} /></label>)}</div>
    {draft.rules.map((rule, index) => <div className="border rounded p-3 space-y-2" key={index}><div className="grid md:grid-cols-3 gap-2">{(['key', 'description', 'category', 'formula', 'rate'] as const).map(key => <label key={key}>{key}<input required aria-label={key === 'formula' ? `Formula for ${rule.key}` : `${key} for rule ${index + 1}`} className={field} value={rule[key]} onChange={e => changeRule(index, { [key]: e.target.value })} /></label>)}
      <label>Element type<select className={field} value={rule.element_type} onChange={e => changeRule(index, { element_type: e.target.value as CostRule['element_type'] })}>{['wall', 'room', 'door', 'window'].map(x => <option key={x}>{x}</option>)}</select></label>
      <label>Output unit<select className={field} value={rule.unit} onChange={e => changeRule(index, { unit: e.target.value as CostRule['unit'] })}>{['m', 'm2', 'm3', 'nos'].map(x => <option key={x}>{x}</option>)}</select></label>
    </div><button type="button" className={button} disabled={draft.rules.length <= 1} onClick={() => onChange({ ...draft, rules: draft.rules.filter((_, i) => i !== index) })}>Remove draft rule</button></div>)}
    <button type="button" className={button} disabled={draft.rules.length >= 40} onClick={() => onChange({ ...draft, rules: [...draft.rules, { ...emptyRule, key: `rule_${draft.rules.length + 1}` }] })}>Add draft rule</button>
  </fieldset>;
}

export function StoredVersionView({ snapshot }: { snapshot: CostSnapshot }) {
  return <section className="space-y-4"><h3 className="text-xl font-semibold">{snapshot.drawing_name}</h3>
    <p className="bg-amber-50 p-3 border rounded">{snapshot.rate_label}<br />Source: {snapshot.template.source} | Date: {snapshot.template.source_date}</p>
    <div className="overflow-auto border rounded"><table className="w-full text-left text-sm"><thead className="bg-slate-100"><tr>{['Work', 'Unit', 'Quantity', 'Rate (INR)', 'Amount (INR)', 'Category'].map(label => <th className="p-3" key={label}>{label}</th>)}</tr></thead>
      <tbody>{snapshot.items.map(row => <tr key={row.key} className="border-t"><td className="p-3">{row.description}<small className="block">{row.formula} · {row.calc_status}</small></td><td className="p-3">{row.unit}</td><td className="p-3 font-mono">{row.quantity}</td><td className="p-3 font-mono">{row.rate}</td><td className="p-3 font-mono">{row.amount}</td><td className="p-3">{row.category}</td></tr>)}</tbody></table>{snapshot.items.length === 0 && <p className="p-3">No accepted work items in this version.</p>}</div>
    <dl className="grid sm:grid-cols-2 gap-2 max-w-xl">{Object.entries(snapshot.summary.categories).map(([key, value]) => <React.Fragment key={key}><dt>{key} subtotal</dt><dd className="font-mono">{value} INR</dd></React.Fragment>)}
      <dt>Subtotal</dt><dd>{snapshot.summary.subtotal} INR</dd><dt>Contingency ({snapshot.summary.contingency_percent}%)</dt><dd>{snapshot.summary.contingency} INR</dd><dt className="font-bold">Grand total</dt><dd className="font-bold">{snapshot.summary.grand_total} INR</dd></dl>
    <details><summary className="cursor-pointer font-semibold">Traceability — stored source entities, measurements, provenance and formulas</summary>{snapshot.items.map(row => <details key={row.key} className="border rounded p-3 my-2"><summary>{row.key} — {row.description}</summary><pre className="text-xs overflow-auto whitespace-pre-wrap">{JSON.stringify(row.traces, null, 2)}</pre></details>)}</details>
  </section>;
}

export default function BOQWorkspace() {
  const { id } = useParams<{ id: string }>();
  const drawingId = Number(id);
  const [drawing, setDrawing] = useState<Drawing | null>(null);
  const [elements, setElements] = useState<Element[]>([]);
  const [templates, setTemplates] = useState<CostTemplate[]>([]);
  const [config, setConfig] = useState<CostConfig>(emptyConfig);
  const [draft, setDraft] = useState<CostTemplate>(blankTemplate);
  const [versions, setVersions] = useState<VersionHeader[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [compare, setCompare] = useState<number | null>(null);
  const [snapshot, setSnapshot] = useState<CostSnapshot | null>(null);
  const [diff, setDiff] = useState<VersionDiff[]>([]);
  const [diffLoading, setDiffLoading] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true); setError(''); setSnapshot(null); setDiff([]); setNotice('');
    Promise.all([apiClient.getDrawing(drawingId), apiClient.getElements(drawingId), apiClient.getCostTemplates(drawingId), apiClient.getCostConfig(drawingId), apiClient.getCostVersions(drawingId)])
      .then(([d, e, t, c, v]) => {
        if (!active) return;
        setDrawing(d.data); setElements(e.data.elements); setTemplates(t.data); setVersions(v.data);
        const next = { ...emptyConfig, ...c.data };
        if (!next.template_id) next.template_id = t.data[0]?.id ?? null;
        setConfig(next); setDirty(!c.data.template_id);
        setSelected(next.selected_version_id === null ? null : v.data.some(row => row.id === next.selected_version_id) ? next.selected_version_id! : v.data[0]?.id ?? null);
        setCompare(next.compare_version_id ?? null);
        const chosen = t.data.find(row => row.id === next.template_id);
        setDraft(chosen ? copyTemplate(chosen) : blankTemplate());
      }).catch(err => { if (active) { setDrawing(null); setError(errorMessage(err)); } }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [drawingId, refresh]);
  useEffect(() => {
    let active = true;
    setSnapshot(null); setDiff([]); setDiffLoading(false);
    if (selected !== null) {
      apiClient.getCostVersion(drawingId, selected).then(r => { if (active) setSnapshot(r.data); }).catch(err => { if (active) setError(errorMessage(err)); });
      if (compare !== null) {
        setDiffLoading(true);
        apiClient.getCostDiff(drawingId, selected, compare).then(r => { if (active) setDiff(r.data); }).catch(err => { if (active) setError(errorMessage(err)); }).finally(() => { if (active) setDiffLoading(false); });
      }
    }
    return () => { active = false; };
  }, [drawingId, selected, compare, refresh]);
  const run = async (operation: () => Promise<void>) => { setBusy(true); setError(''); setNotice(''); try { await operation(); } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); } };
  const save = async () => {
    const result = await apiClient.saveCostConfig(drawingId, config);
    setConfig(result.data); setDirty(false); setDrawing(previous => previous ? { ...previous, boq_stale: true } : previous);
    setNotice('Configuration saved. Regenerate to apply changes.');
  };
  const generate = () => run(async () => { await save(); const result = await apiClient.generateCostVersion(drawingId); setVersions((await apiClient.getCostVersions(drawingId)).data); setSelected(result.data.id); setDrawing(previous => previous ? { ...previous, boq_stale: false } : previous); setNotice(`Stored version ${result.data.id} created.`); });
  const chooseView = (version: number | null, other: number | null) => run(async () => { await apiClient.saveCostVersionView(drawingId, version, other); setSelected(version); setCompare(other); setNotice('Version selection saved.'); });
  const download = () => run(async () => {
    if (selected === null) return;
    const response = await apiClient.exportCostVersion(drawingId, selected); const url = URL.createObjectURL(response.data);
    const anchor = document.createElement('a'); anchor.href = url; anchor.download = `BOQ_${drawingId}_version_${selected}.xlsx`;
    document.body.appendChild(anchor); anchor.click(); anchor.remove(); URL.revokeObjectURL(url); setNotice(`Downloaded stored version ${selected}.`);
  });
  const downloadPDF = () => run(async () => {
    if (selected === null) return;
    const response = await apiClient.exportCostPDF(drawingId, selected);
    const url = URL.createObjectURL(response.data);
    const anchor = document.createElement('a'); anchor.href = url; anchor.download = `BOQ_${drawingId}_version_${selected}.pdf`;
    document.body.appendChild(anchor); anchor.click(); anchor.remove(); URL.revokeObjectURL(url);
    setNotice(`Downloaded stored version ${selected} as PDF.`);
  });
  const pending = elements.filter(e => e.verification_status === 'pending');
  const blocked = pending.length > 0 || !drawing?.unit_confident || drawing?.status !== 'processed';
  return <main className="p-4 sm:p-8 max-w-7xl mx-auto space-y-5 min-w-0">
    <Link className="text-blue-700 underline" to={`/drawing/${id}`}>Back to Drawing</Link><h1 className="text-3xl font-bold">Bill of Quantities and Cost</h1>
    <div className="flex gap-3 flex-wrap"><Link className={button} to={`/drawing/${id}/verify`}>Go to Verification</Link><button className={button} disabled={busy || loading || dirty} onClick={() => setRefresh(n => n + 1)}>Refresh saved data</button></div>
    {loading && <p role="status">Loading saved rules, rates and versions…</p>}{error && <p role="alert" className="border border-red-300 bg-red-50 p-4 rounded">{error}</p>}{notice && <p role="status" className="border bg-green-50 p-3 rounded">{notice}</p>}
    {!loading && drawing && <><h2 className="text-xl">Drawing: {drawing.name}</h2>
      {blocked && <div role="alert" className="p-4 bg-amber-50 border rounded">{pending.length ? `${pending.length} elements still need review: ${pending.map(e => e.element_id).join(', ')}` : !drawing.unit_confident ? 'Confirm drawing units before generation.' : 'Process this drawing before generation.'} <Link className="underline" to={`/drawing/${id}/verify`}>Review pending elements</Link></div>}
      {drawing.boq_stale && <p className="p-3 bg-amber-50 border rounded">BOQ out of date - regenerate for current reviewed measurements. Historical versions remain unchanged and can be exported as historical records.</p>}
      <form className="border rounded p-4 bg-white space-y-4" onSubmit={e => { e.preventDefault(); run(save); }}>
        <CostConfigEditor templates={templates} config={config} elements={elements} disabled={busy} onChange={value => { setConfig(value); setDirty(true); setNotice(''); }} />
        <p className="text-sm" role="status">{dirty ? 'Unsaved configuration draft. Save before leaving or use Save & generate.' : 'Configuration saved.'}</p>
        <div className="flex gap-3 flex-wrap"><button className={button} disabled={busy || !config.template_id} type="submit">Save configuration</button><button type="button" className={`${button} bg-blue-700 text-white`} disabled={busy || blocked || !config.template_id} onClick={generate}>Save &amp; generate immutable version</button></div>
      </form>
      <details className="border rounded p-4 bg-white"><summary className="font-semibold cursor-pointer">Create / edit rules as a new template</summary><form className="mt-4 space-y-4" onSubmit={e => { e.preventDefault(); run(async () => {
        const { id: _id, ...body } = draft;
        const result = await apiClient.createCostTemplate(drawingId, { ...body, rules: body.rules.map(({ id: _ruleId, ...rule }) => rule) });
        const next = { ...config, template_id: result.data.id!, rates: {} };
        const saved = await apiClient.saveCostConfig(drawingId, next);
        setTemplates((await apiClient.getCostTemplates(drawingId)).data); setConfig(saved.data); setDirty(false);
        setDrawing(previous => previous ? { ...previous, boq_stale: true } : previous); setNotice('Template copy and configuration saved. Regenerate to apply it.');
      }); }}>
        <button type="button" className={button} disabled={busy} onClick={() => { const current = templates.find(t => t.id === config.template_id); setDraft(current ? copyTemplate(current) : blankTemplate()); }}>Load selected rules into draft</button>
        <TemplateEditor draft={draft} onChange={setDraft} disabled={busy} /><button className={button} disabled={busy} type="submit">Save new template and select it</button>
      </form></details>
      <section className="border rounded p-4 bg-white space-y-4"><h2 className="text-2xl font-semibold">Stored BOQ versions</h2><p className="text-sm">Selections are saved to this drawing. Values below, Excel and PDF come from the selected snapshot, not current rates or measurements.</p>
        <div className="flex gap-4 flex-wrap"><label>Selected version<select className={field} aria-label="Selected version" disabled={busy} value={selected ?? ''} onChange={e => chooseView(Number(e.target.value) || null, compare)}><option value="">Choose version</option>{versions.map(v => <option key={v.id} value={v.id}>Version {v.id} · {v.created_at} · {v.created_by}</option>)}</select></label>
          <label>Compare from<select className={field} aria-label="Compare from version" disabled={busy} value={compare ?? ''} onChange={e => chooseView(selected, Number(e.target.value) || null)}><option value="">No comparison</option>{versions.map(v => <option key={v.id} value={v.id}>Version {v.id}</option>)}</select></label><button className={button} disabled={busy || blocked || drawing?.boq_stale || selected === null || !snapshot} onClick={download}>Export selected version to Excel</button></div>
        <button className={button} disabled={busy || blocked || drawing?.boq_stale || selected === null || !snapshot} onClick={downloadPDF}>Export selected version to PDF</button>
        {snapshot && <StoredVersionView snapshot={snapshot} />}{!versions.length && <p>No versions yet. Complete review, assign openings and generate.</p>}{selected !== null && !snapshot && <p role="status">Loading stored version…</p>}
        {compare !== null && selected !== null && <section><h3 className="text-xl font-semibold">Diff: version {compare} → {selected}</h3>{diffLoading ? <p role="status">Loading differences…</p> : diff.length === 0 ? <p>No differences.</p> : diff.map(row => <details className="border rounded p-3 my-2" key={row.key}><summary>{row.key} — {row.status}</summary><pre className="text-xs overflow-auto whitespace-pre-wrap">{JSON.stringify(row.changes, null, 2)}</pre></details>)}</section>}
      </section>
    </>}
  </main>;
}
