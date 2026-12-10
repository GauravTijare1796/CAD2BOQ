// Render actual editable controls and stored-version values; no API/hook mocks.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const ts = require('typescript');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
for (const ext of ['.tsx','.ts']) require.extensions[ext] = (mod,filename) => mod._compile(ts.transpileModule(fs.readFileSync(filename,'utf8'),{
  compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.React,esModuleInterop:true}
}).outputText,filename);
const { CostConfigEditor, StoredVersionView, TemplateEditor } = require('../src/components/BOQWorkspace.tsx');
const template = {id:1,name:'Sample',source:'Illustrative only',source_date:'2026-12-10',rules:[{
  key:'masonry',element_type:'wall',description:'Masonry',formula:'length * height * thickness',unit:'m3',category:'Walls',rate:'100'}]};
const config = {template_id:1,opening_map:{D:'W'},rates:{masonry:'0'},manual_items:[],contingency_percent:'5'};
const elements = [{element_id:'W',type:'wall',verification_status:'verified',measurements:{},properties:{}},
                  {element_id:'D',type:'door',verification_status:'verified',measurements:{width:.9,height:2.1},properties:{}}];
const form = renderToStaticMarkup(React.createElement(CostConfigEditor,{templates:[template],config,elements,onChange:()=>{},disabled:false}));
for(const label of ['Opening associations','Rate for masonry','Contingency percent','Manual items','SAMPLE RATES']) assert.ok(form.includes(label),label);
assert.ok(form.includes('value="0"'), 'A zero rate must be rendered as zero');
assert.ok(form.includes('value="W" selected=""'), 'Saved opening association must render');
const editor = renderToStaticMarkup(React.createElement(TemplateEditor,{draft:template,onChange:()=>{},disabled:false}));
for(const label of ['Template name','Rate source','Source date','Formula for masonry']) assert.ok(editor.includes(label),label);
const snapshot = {drawing_name:'Historical plan',rate_label:'SAMPLE RATES',template,items:[{
  key:'masonry',sr_no:1,description:'Masonry',unit:'m3',quantity:'2.7600',rate:'0',amount:'0.00',category:'Walls',formula:'length * height * thickness',calc_status:'calculated',traces:[]}],
  summary:{categories:{Walls:'0.00'},subtotal:'0.00',contingency_percent:'5',contingency:'0.00',grand_total:'0.00'}};
const view=renderToStaticMarkup(React.createElement(StoredVersionView,{snapshot}));
for(const value of ['2.7600','0.00','Historical plan','Grand total','Traceability','Illustrative only','2026-12-10']) assert.ok(view.includes(value),value);
assert.ok(!view.includes('Not configured'));
console.log('PASS: real BOQ config/template controls and exact stored-version quantity/rate/totals render.');
