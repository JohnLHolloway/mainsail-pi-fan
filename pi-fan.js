(() => {
  if (window.mainsailPiFanLoaded) return;
  window.mainsailPiFanLoaded = true;
  let last, changed = 0;
  async function refresh() {
    try {
      if (document.hidden) return;
      const cells = [...document.querySelectorAll('td.name')].filter(c =>
        /^raspberry[ _]pi$/i.test(c.firstElementChild?.textContent.trim() || ''));
      if (!cells.length) return;
      let label = 'Fan unavailable';
      try {
        const r = await fetch('/pi-fan.json', {cache:'no-store', signal:AbortSignal.timeout(3500)});
        const {sample,rpm,pwm} = await r.json();
        if (sample !== last) { last = sample; changed = performance.now(); }
        const age = Date.parse(r.headers.get('Date')) - Date.parse(r.headers.get('Last-Modified'));
        if (r.ok && age >= 0 && age < 15000 && performance.now()-changed < 15000 &&
            [sample,rpm,pwm].every(Number.isInteger)) label = rpm.toLocaleString('en-US')+' RPM · '+pwm+'% PWM';
      } catch {}
      for (const cell of cells) {
        let line = cell.querySelector('.pi-fan-readout');
        if (!line) {
          line = document.createElement('small');
          line.className = 'pi-fan-readout';
          line.style.cssText = 'display:block;font-size:11px;line-height:14px;opacity:.85;white-space:normal';
          cell.append(line);
        }
        if (line.textContent !== label) line.textContent = label;
      }
    } finally { setTimeout(refresh, 5000); }
  }
  return refresh();
})();
