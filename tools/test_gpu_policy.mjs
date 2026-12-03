// Exercise the launch gate using recorded-style CDP responses, without starting a browser or drawing a frame.
import assert from 'node:assert/strict';
import test from 'node:test';
import {hardwareRenderer, launch} from '../cad/solidcraft-m1/viewer/d28/browser-lib.mjs';

const intel = 'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x00009A49) Direct3D11 vs_5_0 ps_5_0, D3D11)';
const swiftShader = 'ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)';
function gpu(renderer = intel) {
  return {
    // A real card can be present even when the active WebGL renderer is software.
    devices: [{vendorId: 0x8086, deviceId: 0x9a49, vendorString: 'Intel', deviceString: 'Iris Xe Graphics'}],
    featureStatus: {webgl: 'enabled', webgl2: 'enabled'},
    auxAttributes: {glRenderer: renderer}
  };
}

test('accept the active hardware renderer; do not infer acceleration from the adapter inventory', () => {
  assert.equal(hardwareRenderer(gpu()), intel);
  const sharedWebGL = gpu();
  delete sharedWebGL.featureStatus.webgl2; // Chromium may publish just one WebGL status.
  assert.equal(hardwareRenderer(sharedWebGL), intel);
  for (const renderer of [
    swiftShader,
    'ANGLE (Microsoft, Microsoft Basic Render Driver Direct3D11, D3D11)',
    'llvmpipe (LLVM 19.1.7, 256 bits)',
    'Mesa X11 softpipe',
    'Unknown renderer', ''
  ]) {
    assert.throws(() => hardwareRenderer(gpu(renderer)), undefined, renderer || 'empty renderer');
  }
});

test('reject a disabled, software-only or unreported WebGL capability even with a real GPU', () => {
  for (const status of ['disabled_software', 'unavailable_software', 'disabled_off', 'unknown', '']) {
    const report = gpu();
    report.featureStatus.webgl = status;
    assert.throws(() => hardwareRenderer(report), undefined, status || 'empty status');
  }
  const missing = gpu();
  delete missing.featureStatus;
  assert.throws(() => hardwareRenderer(missing));
  const onlyWebGL1 = gpu();
  onlyWebGL1.featureStatus.webgl2 = 'unavailable_software';
  assert.throws(() => hardwareRenderer(onlyWebGL1), undefined, 'the viewer uses WebGL 2');
});

// This driver has no page, context, canvas or draw API. Any attempt to open the viewer fails this test.
function fakeDriver(inspect) {
  const called = [], opts = [];
  const session = {
    async send(method) {
      called.push(method);
      assert.equal(method, 'SystemInfo.getInfo');
      return {gpu: inspect()};
    },
    async detach() { called.push('detach'); }
  };
  const browser = {
    async newBrowserCDPSession() { called.push('session'); return session; },
    async close() { called.push('close'); }
  };
  const driver = {async launch(options) { opts.push(options); return browser; }};
  return {browser, called, opts, driver};
}

test('launch forbids software fallback and removes the Playwright SwiftShader default before returning a browser', async () => {
  const {driver, browser, called, opts} = fakeDriver(gpu);
  assert.equal(await launch(driver), browser);
  assert.deepEqual(called, ['session', 'SystemInfo.getInfo', 'detach']);
  assert.equal(opts.length, 1);
  assert.ok(opts[0].args.includes('--disable-software-rasterizer'));
  assert.ok(opts[0].args.includes('--disable-software-compositing-fallback'));
  assert.ok(opts[0].ignoreDefaultArgs.includes('--enable-unsafe-swiftshader'));
  assert.ok(!opts[0].args.some(arg => /swiftshader|^--disable-gpu$/.test(arg)));
});

test('close the browser when the renderer is software or the capability query fails', async () => {
  for (const inspect of [() => gpu(swiftShader), () => { throw Error('No GPU information'); }]) {
    const {driver, called} = fakeDriver(inspect);
    await assert.rejects(launch(driver));
    assert.equal(called.at(-1), 'close');
    assert.ok(called.includes('SystemInfo.getInfo'));
  }
});
