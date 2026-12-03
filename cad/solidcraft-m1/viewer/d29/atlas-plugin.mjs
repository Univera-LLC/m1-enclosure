import {fileURLToPath} from 'node:url';
const local=name=>fileURLToPath(new URL(name,import.meta.url));
export const compactAtlasPlugin={
  name:'d29-atlas',
  setup(build) {
    build.onResolve({filter:/^\.\/catalog\.js$/},args=>
      /[\\/]d28[\\/]atlas-runtime[\\/]/.test(args.importer)?{path:local('catalog.js')}:null);
    build.onResolve({filter:/^three$/},args=>
      /[\\/](?:atlas-runtime[\\/]scene|compare[\\/]orbit)\.js$/.test(args.importer)?{path:local('hardware-three.js')}:null);
  }
};
