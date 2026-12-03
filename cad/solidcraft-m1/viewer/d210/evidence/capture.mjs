import {readFile} from 'node:fs/promises';
import {captureAtlas} from '../../d29/evidence/capture.mjs';
await captureAtlas(process.argv[2],process.argv[3],await readFile(process.argv[4]||new URL('./geometry.json',import.meta.url)),'D2.10');
