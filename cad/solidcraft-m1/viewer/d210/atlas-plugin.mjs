import {fileURLToPath} from 'node:url';
export const makeAtlasPlugin=(name,catalog)=>({
  name,
  setup(build){
    build.onResolve({filter:/^\.\/catalog\.js$/},args=>
      /[\\/]d28[\\/]atlas-runtime[\\/]/.test(args.importer)?{path:fileURLToPath(catalog)}:null);
    build.onResolve({filter:/^three$/},args=>
      /[\\/](?:atlas-runtime[\\/]scene|compare[\\/]orbit)\.js$/.test(args.importer)?
        {path:fileURLToPath(new URL('../d29/hardware-three.js',import.meta.url))}:null);
  }
});
export const lowerAtlasPlugin=makeAtlasPlugin('d210-atlas',new URL('catalog.js',import.meta.url));
