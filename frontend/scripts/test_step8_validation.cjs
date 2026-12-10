const assert=require('node:assert/strict');
const fs=require('node:fs');
const ts=require('typescript');
const React=require('react');
const {renderToStaticMarkup}=require('react-dom/server');
for(const ext of ['.tsx','.ts']) require.extensions[ext]=(mod,path)=>mod._compile(ts.transpileModule(fs.readFileSync(path,'utf8'),{
  compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.React,esModuleInterop:true}}).outputText,path);
const {LayerMappingEditor,AdvisoryFlags,FlagBadges}=require('../src/components/ValidationPanel.tsx');
const props={inventory:[{name:'LAYER_1',entity_count:8,detected_type:'unmapped'}],
  mapping:{LAYER_1:{type:'wall',wall_mode:'double_line'}},onChange:()=>{},disabled:false};
const editor=renderToStaticMarkup(React.createElement(LayerMappingEditor,props));
for(const text of ['LAYER_1','Layer type for LAYER_1','Wall policy for LAYER_1','Double-line wall faces','10 mm','reviews']) assert.ok(editor.includes(text),text);
assert.ok(editor.includes('value="double_line" selected=""'));
const flags=[{id:1,code:'wall_gap',severity:'warning',element_id:'WALL-1',message:'Inspect gap',details:{}}];
const html=renderToStaticMarkup(React.createElement(AdvisoryFlags,{data:{stale:true,advisory_only:true,flags}}));
for(const text of ['Advisory','wall_gap','Inspect gap','out of date','quantities']) assert.ok(html.includes(text),text);
const badges=renderToStaticMarkup(React.createElement(FlagBadges,{flags,elementId:'WALL-1'}));
assert.ok(badges.includes('wall_gap'));
assert.equal(renderToStaticMarkup(React.createElement(FlagBadges,{flags,elementId:'WALL-2'})),'');
console.log('PASS: saved layer/policy controls, advisory-only stale status and per-element flag badges render.');
