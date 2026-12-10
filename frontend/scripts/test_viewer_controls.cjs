const assert = require('node:assert/strict');
const fs = require('node:fs');
const ts = require('typescript');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
for (const ext of ['.tsx', '.ts']) require.extensions[ext] = (mod, filename) => mod._compile(ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.React, esModuleInterop: true }
}).outputText, filename);
const viewer = require('../src/components/SVGViewer.tsx');
const elements = Array.from({ length: 8 }, (_, i) => ({
  id: i + 1, element_id: `WALL-${i + 1}`, type: 'wall', layer: 'WALL',
  geometry: { type: 'line', points: [[40,50],[60,50]] }, properties: {}, measurements: { length: 20 },
}));
const html = renderToStaticMarkup(React.createElement(viewer.default, { elements }));
assert.ok(html.includes('aria-label="Zoom in"'), 'Zoom in must be accessible');
assert.ok(html.includes('aria-label="Zoom out"'));
assert.ok(html.includes('Fit drawing'));
assert.ok(html.includes('Dark mode'));
assert.ok(html.includes('CAD text'));
assert.ok(!html.includes('data-element-label='), 'IDs must not clutter the default unselected view');
const box = { x: 0, y: 0, w: 100, h: 100 };
const layout = viewer.layoutViewerLabels(elements, box, { x: 0, y: 0 }, 1, 1, 'all', 'WALL-8');
assert.equal(layout[0].id, 'WALL-8', 'Selected label gets placement priority');
assert.ok(layout.length > 0 && layout.length < elements.length, 'Dense labels should be omitted rather than overlapped');
for (let i = 0; i < layout.length; i++) for (let j = i + 1; j < layout.length; j++) {
  const a = layout[i].rect, b = layout[j].rect;
  assert.ok(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top, 'Label rectangles must not intersect');
}
assert.equal(viewer.layoutViewerLabels(elements, box, { x: 0, y: 0 }, 1, 1, 'none', 'WALL-8').length, 0);
assert.equal(viewer.layoutViewerLabels(elements, box, { x: 0, y: 0 }, 1, 1, 'selected', 'WALL-8').length, 1);
const dark = renderToStaticMarkup(React.createElement(viewer.default, { elements, preferences: { theme: 'dark' } }));
assert.ok(dark.includes('data-viewer-theme="dark"'));
console.log('PASS: accessible zoom/fit/theme controls, quiet defaults, selected-label priority and collision-free dense labels.');
