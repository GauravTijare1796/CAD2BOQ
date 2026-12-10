// Check actual rendered SVG transforms, not just whether paths exist.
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
const viewer = require('../src/components/SVGViewer.tsx');
function applyTransform(transform, point) {
  const operations = [...transform.matchAll(/(translate|scale)\(([^)]+)\)/g)];
  let [x, y] = point;
  for (const [, name, args] of operations.reverse()) {
    const [a, b] = args.trim().split(/[ ,]+/).map(Number);
    if (name === 'translate') { x += a; y += b || 0; }
    else { x *= a; y *= b === undefined ? a : b; }
  }
  return [x, y];
}
const html = renderToStaticMarkup(React.createElement(viewer.default, {
  elements: [{ id: 1, element_id: 'WALL-001', type: 'wall', geometry: { type: 'line', points: [[0,0],[9,4]] } }]
}));
const transform = html.match(/<g transform="([^"]+)"/)[1];
// The initial viewport is [0,0,100,100]. CAD origin must land on its bottom edge.
assert.deepEqual(applyTransform(transform, [0,0]), [0,100]);
assert.deepEqual(applyTransform(transform, [100,100]), [100,0]);
const box = { x: 1000, y: 2000, w: 9000, h: 4000 };
const fitted = viewer.getViewerTransform(box, { x: 0, y: 0 }, 1);
assert.deepEqual(applyTransform(fitted, [1000,2000]), [1000,6000]);
assert.deepEqual(applyTransform(fitted, [10000,6000]), [10000,2000]);
const zoomed = viewer.getViewerTransform(box, { x: 10, y: 20 }, 2);
assert.deepEqual(applyTransform(zoomed, [5500,4000]), [5510,4020]);
console.log('PASS: rendered CAD origin stays in viewport; offset bounds reflect correctly; zoom keeps the viewport centre.');
