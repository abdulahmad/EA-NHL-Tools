// Paste into the browser console on an onlinesequencer.net/<id> page.
// Copies the sequence as "time,length,midi,volume%,instrument;..." gzip+base64 into window.__s
// and returns its length, the tempo and an 8-hex SHA-256 per 500 characters (to check a copy).
// Times are sequencer steps (16ths); one step = 60/bpm/4 seconds.
(async () => {
  const N = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
  const rows = song.notes.map(n => {
    const m = n.type.match(/^([A-G]#?)(-?\d+)$/);
    const p = 12 * (+m[2] + 1) + N.indexOf(m[1]);
    return [+n.time.toFixed(2), +n.length.toFixed(2), p, Math.round(n.volume * 100), n.instrument % 10000].join(',');
  }).join(';');
  const cs = new Blob([rows]).stream().pipeThrough(new CompressionStream('gzip'));
  const buf = new Uint8Array(await new Response(cs).arrayBuffer());
  let s = ''; for (const b of buf) s += String.fromCharCode(b);
  window.__s = btoa(s);
  const hs = [];
  for (let i = 0; i < window.__s.length; i += 500) {
    const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(window.__s.slice(i, i + 500)));
    hs.push([...new Uint8Array(d)].slice(0, 4).map(x => x.toString(16).padStart(2, '0')).join(''));
  }
  return window.__s.length + ' bpm ' + bpm + ' ' + hs.join(' ');
})();
