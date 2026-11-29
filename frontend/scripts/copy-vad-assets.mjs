import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const destDir = path.join(root, 'public', 'vad');
fs.mkdirSync(destDir, { recursive: true });

const copyMatches = (srcDir, predicate) => {
  if (!fs.existsSync(srcDir)) return;
  for (const file of fs.readdirSync(srcDir)) {
    if (predicate(file)) {
      fs.copyFileSync(path.join(srcDir, file), path.join(destDir, file));
    }
  }
};

copyMatches(
  path.join(root, 'node_modules', '@ricky0123', 'vad-web', 'dist'),
  (f) => f === 'vad.worklet.bundle.min.js' || f.endsWith('.onnx'),
);
copyMatches(
  path.join(root, 'node_modules', 'onnxruntime-web', 'dist'),
  (f) => f.endsWith('.wasm') || f.endsWith('.mjs'),
);

console.log('Copied VAD & ONNX WASM assets to public/vad');
