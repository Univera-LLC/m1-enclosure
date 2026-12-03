// Let Three draw only on the exact context whose GPU was identified. Unknown or
// masked devices keep the atlas photographs and all file/fit links.
import {WebGLRenderer as ThreeRenderer} from 'three';
import {isHardwareRenderer} from '../d28/hardware-renderer.mjs';
export * from 'three';
export class WebGLRenderer extends ThreeRenderer {
  constructor(options={}) {
    const canvas=options.canvas||document.createElement('canvas');
    const context=canvas.getContext('webgl2',{...options,powerPreference:'high-performance',failIfMajorPerformanceCaveat:true});
    const ext=context?.getExtension('WEBGL_debug_renderer_info');
    if(!ext || !isHardwareRenderer(context.getParameter(ext.UNMASKED_RENDERER_WEBGL),context.getParameter(ext.UNMASKED_VENDOR_WEBGL))){
      context?.getExtension('WEBGL_lose_context')?.loseContext();
      throw Error('Апаратний GPU не підтверджено.');
    }
    // Three can recreate its renderer after a loss. Only a fresh page may
    // acquire and verify a replacement context.
    canvas.addEventListener('webglcontextrestored',e=>e.stopImmediatePropagation(),{capture:true});
    super({...options,canvas,context});
  }
}
