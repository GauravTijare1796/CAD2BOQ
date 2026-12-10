// Server-render real components without a browser, server or network.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const ts = require('typescript');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
for (const extension of ['.tsx', '.ts']) {
  require.extensions[extension] = (module, filename) => module._compile(ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.React, esModuleInterop: true }
  }).outputText, filename);
}
const Measurement = require('../src/components/Measurement.tsx');
const Viewer = require('../src/components/SVGViewer.tsx').default;
const Badge = require('../src/components/ConfidenceBadge.tsx').default;
assert.equal(Measurement.measurementUnit('length'), 'm');
assert.equal(Measurement.measurementUnit('area'), 'm²');
assert.equal(Measurement.measurementUnit('volume'), 'm³');
assert.equal(Measurement.measurementUnit('count'), 'nos');
const label = renderToStaticMarkup(React.createElement(Measurement.default, {
  name: 'height', value: 3, sources: { height: 'assumed (default)' }
}));
assert.ok(label.includes('3.000 m') && label.includes('assumed (default)'));
assert.ok(renderToStaticMarkup(React.createElement(Badge, { confidence: .9 })).includes('Rule match score: 90.0%'));
const geometries = [
  { type: 'block_ref', points: [[0,0],[2,0],[2,1],[0,1]], children: [{ type: 'line', points: [[0,0],[2,1]] }] },
  { type: 'circle', points: [[3,0],[4,1],[3,2],[2,1],[3,0]] },
  { type: 'arc', points: [[5,0],[6,1],[5,2]] },
  { type: 'text', x: 1, y: 2, height: .5, text: 'Living room', points: [[1,2],[1,2.5]] }
];
const elements = geometries.map((geometry, id) => ({ id, element_id: `E-${id}`, type: 'door', geometry }));
const html = renderToStaticMarkup(React.createElement(Viewer, { elements, preferences: { showCadText: true } }));
assert.ok(html.includes('M0,0 L2,1')); // actual block child, not just its bounds
assert.ok(html.includes('M3,0 L4,1 L3,2 L2,1 L3,0 Z'));
assert.ok(html.includes('M5,0 L6,1 L5,2'));
assert.ok(html.includes('Living room') && html.includes('translate(0,4) scale(1,-1)'));
console.log('PASS: measurement units/provenance, Rule match score, INSERT child, circle, arc and upright text server rendering.');
