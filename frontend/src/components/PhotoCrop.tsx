import { useEffect, useState } from 'react';

/** Shows just the strip of the student's photo where one line was read, so they compare what they wrote with
 *  what was read without hunting through the page. box = [ymin, xmin, ymax, xmax] in 0..1000. */
export default function PhotoCrop({ url, box, height = 44, label }: { url: string; box: number[]; height?: number; label: string }) {
  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  useEffect(() => {
    const img = new Image();
    img.onload = () => setSize({ w: img.naturalWidth, h: img.naturalHeight });
    img.src = url;
  }, [url]);
  if (!size || box.length !== 4) return null;
  const pad = 15;                                           // a little margin around the line
  const [y0, x0, y1, x1] = [Math.max(0, box[0] - pad), Math.max(0, box[1] - pad), Math.min(1000, box[2] + pad), Math.min(1000, box[3] + pad)];
  const bw = ((x1 - x0) / 1000) * size.w, bh = ((y1 - y0) / 1000) * size.h;
  if (bw < 4 || bh < 4) return null;
  const scale = height / bh;
  const width = Math.min(360, bw * scale);
  return (
    <span role="img" aria-label={label} title={label}
      className="inline-block shrink-0 overflow-hidden rounded-lg border border-slate-300 bg-white shadow-inner"
      style={{
        width, height,
        backgroundImage: `url(${url})`, backgroundRepeat: 'no-repeat',
        backgroundSize: `${size.w * scale}px ${size.h * scale}px`,
        backgroundPosition: `-${(x0 / 1000) * size.w * scale}px -${(y0 / 1000) * size.h * scale}px`,
      }} />
  );
}
