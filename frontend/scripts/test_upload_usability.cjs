// Render real components; no hook/API mocks or simulated successful requests.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const ts = require('typescript');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const { StaticRouter } = require('react-router-dom/server');
for (const ext of ['.tsx', '.ts']) require.extensions[ext] = (mod, filename) => mod._compile(ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.React, esModuleInterop: true }
}).outputText, filename);
const upload = require('../src/pages/NewDrawing.tsx');
const { AuthProvider } = require('../src/AuthContext.tsx');
const { DrawingActions } = require('../src/pages/Dashboard.tsx');
const html = renderToStaticMarkup(React.createElement(StaticRouter, { location: "/new" },
  React.createElement(AuthProvider, null, React.createElement(upload.default))));
const rootClass = html.match(/class="([^"]+)"/)[1];
assert.ok(!(rootClass.includes('h-full') && rootClass.includes('justify-center')),
  'Upload page must grow/scroll, not shrink and clip its form');
assert.ok(html.includes('Upload &amp; continue'));
assert.ok(html.includes('for="drawing-name"') && html.includes('id="drawing-name"'));
assert.ok(html.includes('Choose DXF file'));
assert.equal(upload.validateDrawingFile(new File(['drawing'], 'floor.DXF')), null);
assert.ok(upload.validateDrawingFile(new File([], 'empty.dxf')).includes('empty'));
assert.ok(upload.validateDrawingFile(new File(['pdf'], 'floor.pdf')).includes('.dxf'));
const actions = renderToStaticMarkup(React.createElement(DrawingActions, {
  drawing: { id: 7, name: 'Ground floor' },
}));
assert.ok(actions.includes('Rename') && actions.includes('Delete'));
assert.ok(actions.includes('aria-label="Rename Ground floor"'));
assert.ok(!actions.includes('opacity-0'), 'Rename/Delete must be visible without hover');
console.log('PASS: upload form grows without clipping, explicit upload/name controls, file validation and always-visible drawing actions.');
