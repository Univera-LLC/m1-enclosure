// Chromium diagnostics for automation and the local trial viewer's own WebGL context.
const software=/swiftshader|subzero|software|llvmpipe|softpipe|swrast|lavapipe|\b(?:warp|swr|unknown|cpu)\b|basic (?:display|render)|gdi generic|remote (?:display|graphics)|remotefx|virtual|vmware|virgl|virtio|parallels/i;
const hardware=/\b(?:GeForce|Quadro|Tesla|Tegra|Radeon|FirePro|Instinct|Adreno|Mali|Immortalis|PowerVR|VideoCore|V3D)\b|\bNVIDIA\s+(?:RTX|[AHLT]\d{1,3}\b)|\bIntel(?:\(R\))?\s+(?:UHD|HD|Iris|Arc|Graphics|Xe)\b|\bApple\s+[AM]\d+\b/i;
export function isHardwareRenderer(renderer, ...details) {
  return typeof renderer === 'string' && hardware.test(renderer) && !software.test([renderer,...details].join(' '));
}
