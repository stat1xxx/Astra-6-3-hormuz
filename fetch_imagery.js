// Fetch real Sentinel-2 imagery of the Strait of Hormuz (13 Dec, cloud-free) from Microsoft Planetary Computer.
// Paste into the browser console on https://planetarycomputer.microsoft.com/api/stac/v1
// Downloads one archive, hormuz_pack.tar:
//   hormuz_ov.jpg            whole strait, 60 m/px
//   str20.jpg, fuj20.jpg     strait and Fujairah side, 20 m/px
//   ba10.jpg                 Bandar Abbas anchorage, 10 m/px
//   fuj10.jpg, fujS10.jpg    Fujairah anchorage (north and south), 10 m/px
// Allow "automatic downloads" for planetarycomputer.microsoft.com in Chrome if the save is blocked.

(async () => {
  const r0 = await fetch('/api/stac/v1/search', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ collections: ['sentinel-2-l2a'], bbox: [54.8, 24.5, 57.6, 27.4],
      datetime: '2026-12-13T00:00:00Z/2026-12-13T23:59:59Z', limit: 40 }),
  }).then(r => r.json());
  const L = r0.features.filter(f => f.properties['eo:cloud_cover'] < 3)
    .map(f => ({ id: f.id, b: [f.bbox[0] + 0.01, f.bbox[1] + 0.01, f.bbox[2] - 0.01, f.bbox[3] - 0.01] }));

  // Render lon/lat box R at `mpp` metres per pixel, stitching every overlapping tile.
  async function renderR(R, mpp, latc) {
    const k = Math.cos(latc * Math.PI / 180);
    const W = Math.round((R[2] - R[0]) * 111320 * k / mpp), H = Math.round((R[3] - R[1]) * 110950 / mpp);
    const c = new OffscreenCanvas(W, H), g = c.getContext('2d'), T = 2000;
    for (const ly of L) {
      const b = ly.b;
      for (let ty = 0; ty < H; ty += T) for (let tx = 0; tx < W; tx += T) {
        const tw = Math.min(T, W - tx), th = Math.min(T, H - ty);
        const t = [R[0] + tx / W * (R[2] - R[0]), R[3] - (ty + th) / H * (R[3] - R[1]),
                   R[0] + (tx + tw) / W * (R[2] - R[0]), R[3] - ty / H * (R[3] - R[1])];
        const I = [Math.max(b[0], t[0]), Math.max(b[1], t[1]), Math.min(b[2], t[2]), Math.min(b[3], t[3])];
        if (I[0] >= I[2] || I[1] >= I[3]) continue;
        const x0 = (I[0] - R[0]) / (R[2] - R[0]) * W, x1 = (I[2] - R[0]) / (R[2] - R[0]) * W;
        const y0 = (R[3] - I[3]) / (R[3] - R[1]) * H, y1 = (R[3] - I[1]) / (R[3] - R[1]) * H;
        const w = Math.round(x1 - x0), h = Math.round(y1 - y0);
        if (w < 2 || h < 2) continue;
        const res = await fetch(`/api/data/v1/item/bbox/${I.join(',')}/${w}x${h}.png?collection=sentinel-2-l2a&item=${ly.id}&assets=visual&nodata=0`);
        if (!res.ok) continue;
        g.drawImage(await createImageBitmap(await res.blob()), x0, y0, x1 - x0, y1 - y0);
      }
    }
    return c.convertToBlob({ type: 'image/jpeg', quality: 0.92 });
  }

  function tar(files) {
    const parts = [], enc = new TextEncoder();
    for (const [name, data] of files) {
      const h = new Uint8Array(512), put = (s, o) => h.set(enc.encode(s), o);
      put(name, 0); put('0000644\0', 100); put('0000000\0', 108); put('0000000\0', 116);
      put(data.byteLength.toString(8).padStart(11, '0') + '\0', 124);
      put(Math.floor(Date.now() / 1000).toString(8).padStart(11, '0') + '\0', 136);
      put('        ', 148); put('0', 156); put('ustar\0', 257); put('00', 263);
      let s = 0; for (const x of h) s += x;
      put(s.toString(8).padStart(6, '0') + '\0 ', 148);
      parts.push(h, new Uint8Array(data));
      const pad = (512 - data.byteLength % 512) % 512;
      if (pad) parts.push(new Uint8Array(pad));
    }
    parts.push(new Uint8Array(1024));
    return new Blob(parts);
  }

  const jobs = [
    ['hormuz_ov.jpg', [54.9, 24.6, 57.6, 27.4], 60, 26],
    ['str20.jpg', [55.85, 26.25, 56.95, 27.25], 20, 26.7],
    ['fuj20.jpg', [56.30, 24.62, 57.10, 25.50], 20, 25],
    ['ba10.jpg', [56.22, 26.94, 56.50, 27.13], 10, 27.0],
    ['fuj10.jpg', [56.41, 25.10, 56.70, 25.45], 10, 25.3],
    ['fujS10.jpg', [56.42, 24.70, 56.70, 25.00], 10, 24.85],
  ];
  const files = [];
  for (const [name, R, mpp, lat] of jobs) {
    files.push([name, await (await renderR(R, mpp, lat)).arrayBuffer()]);
    console.log('rendered', name);
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(tar(files)); a.download = 'hormuz_pack.tar';
  document.body.appendChild(a); a.click();
})();
