/** Before a photo is sent: turn it upright (EXIF), shrink it, make it grey with stretched contrast, and warn about
 *  dark or blurry photos while the student can still retake them. Runs in the browser; nothing is stored.
 *  HEIC cannot be decoded by most browsers, so it is sent unchanged. */

export type Quality = 'ok' | 'dark' | 'blurry';
export interface Prepared { file: File; url: string | null; quality: Quality }

const MAX_SIDE = 1800;

export async function preparePhoto(f: File): Promise<Prepared> {
  if (f.type === 'image/heic' || f.type === 'image/heif' || typeof createImageBitmap !== 'function') {
    return { file: f, url: null, quality: 'ok' };
  }
  try {
    const bmp = await createImageBitmap(f, { imageOrientation: 'from-image' } as ImageBitmapOptions);
    const k = Math.min(1, MAX_SIDE / Math.max(bmp.width, bmp.height));
    const w = Math.max(1, Math.round(bmp.width * k)), h = Math.max(1, Math.round(bmp.height * k));
    const canvas = document.createElement('canvas');
    canvas.width = w; canvas.height = h;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    if (!ctx) return { file: f, url: URL.createObjectURL(f), quality: 'ok' };
    ctx.drawImage(bmp, 0, 0, w, h);
    bmp.close?.();
    const img = ctx.getImageData(0, 0, w, h);
    const quality = enhance(img.data, w, h);
    ctx.putImageData(img, 0, 0);
    const blob: Blob | null = await new Promise((res) => canvas.toBlob(res, 'image/jpeg', 0.9));
    if (!blob) return { file: f, url: URL.createObjectURL(f), quality };
    const out = new File([blob], f.name.replace(/\.\w+$/, '') + '.jpg', { type: 'image/jpeg' });
    return { file: out, url: URL.createObjectURL(out), quality };
  } catch {
    return { file: f, url: URL.createObjectURL(f), quality: 'ok' };
  }
}

/** Grey + contrast stretch (ink .. paper) in place. Returns a quality verdict measured BEFORE the stretch. */
function enhance(d: Uint8ClampedArray, w: number, h: number): Quality {
  const n = w * h;
  const grey = new Uint8ClampedArray(n);
  const hist = new Uint32Array(256);
  let sum = 0;
  for (let i = 0, p = 0; i < n; i++, p += 4) {
    const g = (d[p] * 299 + d[p + 1] * 587 + d[p + 2] * 114) / 1000;
    grey[i] = g; hist[grey[i]]++; sum += g;
  }
  const mean = sum / n;
  // Sharpness: variance of the Laplacian on a sample grid (handwriting on a sharp photo has strong edges).
  let lsum = 0, lsq = 0, cnt = 0;
  const step = Math.max(1, Math.floor(Math.min(w, h) / 300));
  for (let y = 1; y < h - 1; y += step) {
    for (let x = 1; x < w - 1; x += step) {
      const i = y * w + x;
      const lap = 4 * grey[i] - grey[i - 1] - grey[i + 1] - grey[i - w] - grey[i + w];
      lsum += lap; lsq += lap * lap; cnt++;
    }
  }
  const lapVar = cnt ? lsq / cnt - (lsum / cnt) ** 2 : 999;
  const pct = (q: number) => { let acc = 0; for (let v = 0; v < 256; v++) { acc += hist[v]; if (acc >= q * n) return v; } return 255; };
  // The paper (most pixels) becomes white; the black point is the darkest ink, but never closer than 100 levels
  // to the paper, so a clean page with very little ink is not stretched into a black one.
  const hi = Math.max(pct(0.9), 60);
  const lo = Math.max(0, Math.min(pct(0.005), hi - 100));
  const scale = 255 / (hi - lo);
  for (let i = 0, p = 0; i < n; i++, p += 4) {
    const v = (grey[i] - lo) * scale;
    d[p] = d[p + 1] = d[p + 2] = v;
  }
  if (mean < 70) return 'dark';
  if (lapVar < 12) return 'blurry';
  return 'ok';
}

export const QUALITY_TEXT: Record<Quality, string> = {
  ok: '',
  dark: 'This photo looks dark. Handwriting is read far better in daylight or with the room light on.',
  blurry: 'This photo looks blurry. Hold the phone still, a little further away, and tap the page to focus.',
};

export const RETAKE_TEXT: Record<string, string> = {
  blurry: 'The photo was too blurry to read the handwriting. Hold the phone still and tap the page to focus.',
  dark: 'The photo was too dark. Retake it in daylight or with the light on, without a shadow across the page.',
  cut_off: 'Part of the working was cut off. Fit every line, top to bottom, inside the frame.',
  rotated: 'The page was sideways or upside down. Hold the phone upright over the page.',
  not_maths: 'I could not find maths working in the photo. Please photograph the page with your attempt.',
  too_small: 'The writing was too small to read. Move the phone closer so the working fills the frame.',
  several_questions: 'The photo shows more than one question. Photograph just the one you want help with, or cover the others.',
};
