from __future__ import annotations

from selenium.webdriver.remote.webdriver import WebDriver


def click_center_with_offset(driver: WebDriver, y_offset: int = 0) -> dict:
	script = r"""
	const dy = arguments[0] || 0;
	const x = Math.floor(window.innerWidth / 2);
	const y = Math.floor(window.innerHeight*0.61) + dy;
	const el = document.elementFromPoint(x, y);
	if (!el) return { ok: false, reason: 'No element at point', x, y };
	const eventInit = { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y };
	['mouseover','mousemove','mousedown','mouseup','click'].forEach(type => {
	  el.dispatchEvent(new MouseEvent(type, eventInit));
	});
	return { ok: true, tag: el.tagName, id: el.id, classes: el.className, x, y };
	"""
	return driver.execute_script(script, y_offset)


def click_center_with_offset_visual(driver: WebDriver, y_offset: int = 0) -> dict:
	script = r"""
	const dy = arguments[0] || 0;
	const x = Math.floor(window.innerWidth / 2);
	const y = Math.floor(window.innerHeight*0.61) + dy;
	if (!document.getElementById('__cursor_style')) {
	  const style = document.createElement('style');
	  style.id = '__cursor_style';
	  style.textContent = `
	    @keyframes cursor-pop {
	      0%   { transform: translate(-50%, -50%) scale(0.5); opacity: 0.9; }
	      50%  { transform: translate(-50%, -50%) scale(1.1); opacity: 0.7; }
	      100% { transform: translate(-50%, -50%) scale(1.0); opacity: 0.0; }
	    }
	  `;
	  document.head.appendChild(style);
	}
	const dot = document.createElement('div');
	Object.assign(dot.style, {
	  position: 'fixed', left: x + 'px', top: y + 'px', width: '18px', height: '18px',
	  borderRadius: '50%', border: '3px solid #ff2d55', boxShadow: '0 0 0 2px rgba(255,45,85,0.15)',
	  background: 'rgba(255,45,85,0.1)', transform: 'translate(-50%, -50%)',
	  animation: 'cursor-pop 700ms ease-out', pointerEvents: 'none', zIndex: '2147483647',
	});
	document.body.appendChild(dot);
	setTimeout(() => dot.remove(), 800);
	const el = document.elementFromPoint(x, y);
	if (!el) return { ok: false, reason: 'No element at point', x, y };
	const eventInit = { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y };
	['mouseover','mousemove','mousedown','mouseup','click'].forEach(type => {
	  el.dispatchEvent(new MouseEvent(type, eventInit));
	});
	return { ok: true, tag: el.tagName, id: el.id, classes: el.className, x, y };
	"""
	return driver.execute_script(script, y_offset)


def measure_viewport_and_click(
	driver: WebDriver,
	x_ratio: float = 0.5,
	y_ratio: float = 0.5,
	y_offset: int = 0,
	do_click: bool = False,
	visual: bool = False,
) -> dict:
	script = r"""
	const xr = arguments[0] ?? 0.5;
	const yr = arguments[1] ?? 0.5;
	const dy = arguments[2] ?? 0;
	const doClick = !!arguments[3];
	const visual = !!arguments[4];
	const iw = window.innerWidth;
	const ih = window.innerHeight;
	const x = Math.round(iw * xr);
	const y = Math.round(ih * yr) + dy;
	if (visual) {
	  if (!document.getElementById('__cursor_style2')) {
	    const style = document.createElement('style');
	    style.id = '__cursor_style2';
	    style.textContent = `
	      @keyframes cursor-pop2 {
	        0%   { transform: translate(-50%, -50%) scale(0.5); opacity: 0.9; }
	        50%  { transform: translate(-50%, -50%) scale(1.1); opacity: 0.7; }
	        100% { transform: translate(-50%, -50%) scale(1.0); opacity: 0.0; }
	      }
	    `;
	    document.head.appendChild(style);
	  }
	  const dot = document.createElement('div');
	  Object.assign(dot.style, {
	    position: 'fixed', left: x + 'px', top: y + 'px', width: '18px', height: '18px',
	    borderRadius: '50%', border: '3px solid #0ea5e9', boxShadow: '0 0 0 2px rgba(14,165,233,0.15)',
	    background: 'rgba(14,165,233,0.1)', transform: 'translate(-50%, -50%)',
	    animation: 'cursor-pop2 700ms ease-out', pointerEvents: 'none', zIndex: '2147483647',
	  });
	  document.body.appendChild(dot);
	  setTimeout(() => dot.remove(), 800);
	}
	const el = document.elementFromPoint(x, y);
	if (doClick && el) {
	  const evt = { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y };
	  ['mouseover','mousemove','mousedown','mouseup','click'].forEach(type => el.dispatchEvent(new MouseEvent(type, evt)));
	}
	return {
	  viewport: { innerWidth: iw, innerHeight: ih },
	  outerSize: { outerWidth: window.outerWidth, outerHeight: window.outerHeight },
	  devicePixelRatio: window.devicePixelRatio,
	  scroll: { x: window.scrollX, y: window.scrollY },
	  viewportPoint: { x, y },
	  pagePoint: { x: x + window.scrollX, y: y + window.scrollY },
	  ratios: { xRatio: xr, yRatio: yr },
	  offset: { yOffset: dy },
	  element: el ? { tag: el.tagName, id: el.id || null, class: el.className || null } : null
	};
	"""
	return driver.execute_script(script, x_ratio, y_ratio, y_offset, do_click, visual)


def click_actionable_at_ratio(
	driver: WebDriver,
	x_ratio: float,
	y_ratio: float,
	y_offset: int = 0,
	visual: bool = False,
) -> dict:
	script = r"""
	const xr = arguments[0];
	const yr = arguments[1];
	const dy = arguments[2] || 0;
	const visual = !!arguments[3];
	const x = Math.round(window.innerWidth * xr);
	const y = Math.round(window.innerHeight * yr) + dy;
	if (visual) {
	  const dot = document.createElement('div');
	  Object.assign(dot.style, {
	    position: 'fixed', left: x + 'px', top: y + 'px', width: '18px', height: '18px',
	    borderRadius: '50%', border: '3px solid #22c55e', boxShadow: '0 0 0 2px rgba(34,197,94,0.15)',
	    background: 'rgba(34,197,94,0.1)', transform: 'translate(-50%, -50%)',
	    pointerEvents: 'none', zIndex: '2147483647',
	  });
	  document.body.appendChild(dot);
	  setTimeout(() => dot.remove(), 700);
	}
	function actionable(el){
	  let cur = el;
	  while (cur && cur !== document.body){
	    const tag = cur.tagName;
	    const role = (cur.getAttribute && cur.getAttribute('role')) || '';
	    if ((tag === 'A' && cur.href) || tag === 'BUTTON' || role === 'button' || cur.onclick) return cur;
	    cur = cur.parentElement;
	  }
	  return el;
	}
	const el = document.elementFromPoint(x, y);
	if (!el) return { ok:false, reason:'no_element', x, y };
	const target = actionable(el);
	try {
	  target.click();
	} catch(e) {
	  const evt = { bubbles:true, cancelable:true, view:window, clientX:x, clientY:y };
	  ['mouseover','mousemove','mousedown','mouseup','click'].forEach(t => target.dispatchEvent(new MouseEvent(t, evt)));
	}
	return { ok:true, x, y, tag: target.tagName, id: target.id||'', class: target.className||'' };
	"""
	return driver.execute_script(script, x_ratio, y_ratio, y_offset, visual)


def wait_until_click_target_ready(
	driver: WebDriver,
	x_ratio: float = 0.5,
	y_ratio: float = 0.61,
	y_offset: int = 0,
	timeout_sec: float = 30.0,
	stable_cycles: int = 3,
	interval_sec: float = 0.3,
) -> dict:
	"""Wait until the element at (x_ratio, y_ratio, + offset) is present and stable.

	Returns the last probe info: {tag, id, class, x, y, width, height, ok}.
	"""
	script = r"""
	const xr = arguments[0];
	const yr = arguments[1];
	const dy = arguments[2];
	const iw = window.innerWidth;
	const ih = window.innerHeight;
	const x = Math.round(iw * xr);
	const y = Math.round(ih * yr) + dy;
	const el = document.elementFromPoint(x, y);
	if (!el) return { ok: false, reason: 'No element', x, y };
	const r = el.getBoundingClientRect();
	return {
		ok: r && r.width > 0 && r.height > 0,
		tag: el.tagName,
		id: el.id || null,
		class: el.className || null,
		x, y,
		width: r?.width || 0,
		height: r?.height || 0
	};
	"""
	import time as _t
	deadline = _t.time() + timeout_sec
	last_sig = None
	stable = 0
	while _t.time() < deadline:
		info = driver.execute_script(script, x_ratio, y_ratio, y_offset)
		if info and info.get('ok'):
			sig = (info.get('tag'), info.get('id'), info.get('class'), int(info.get('x',0)), int(info.get('y',0)))
			if sig == last_sig:
				stable += 1
			else:
				stable = 1
				last_sig = sig
			if stable >= stable_cycles:
				return info
		_t.sleep(interval_sec)
	return info if 'info' in locals() else { 'ok': False, 'reason': 'timeout' }


def click_in_element_by_ratio(
	driver: WebDriver,
	selector: str,
	x_ratio: float = 0.5,
	y_ratio: float = 0.61,
	y_offset: int = 0,
	visual: bool = False,
) -> dict:
	script = r"""
	const sel = arguments[0];
	const xr = arguments[1] ?? 0.5;
	const yr = arguments[2] ?? 0.5;
	const dy = arguments[3] ?? 0;
	const visual = !!arguments[4];
	const el = document.querySelector(sel);
	if (!el) return { ok: false, reason: 'selector_not_found', selector: sel };
	const r = el.getBoundingClientRect();
	if (!r || r.width < 2 || r.height < 2) return { ok: false, reason: 'element_not_visible', selector: sel };
	const x = Math.round(r.left + r.width * xr);
	const y = Math.round(r.top + r.height * yr) + dy;
	if (visual) {
	  const dot = document.createElement('div');
	  Object.assign(dot.style, {
	    position: 'fixed', left: x + 'px', top: y + 'px', width: '18px', height: '18px',
	    borderRadius: '50%', border: '3px solid #22c55e', boxShadow: '0 0 0 2px rgba(34,197,94,0.15)',
	    background: 'rgba(34,197,94,0.1)', transform: 'translate(-50%, -50%)',
	    pointerEvents: 'none', zIndex: '2147483647',
	  });
	  document.body.appendChild(dot);
	  setTimeout(() => dot.remove(), 700);
	}
	const target = document.elementFromPoint(x, y) || el;
	const evt = { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y };
	['mouseover','mousemove','mousedown','mouseup','click'].forEach(type => target.dispatchEvent(new MouseEvent(type, evt)));
	return { ok: true, selector: sel, x, y, tag: target.tagName, id: target.id||'', class: target.className||'' };
	"""
	return driver.execute_script(script, selector, x_ratio, y_ratio, y_offset, visual)


def click_in_first_visible(
	driver: WebDriver,
	selectors: list[str],
	x_ratio: float = 0.5,
	y_ratio: float = 0.61,
	y_offset: int = 0,
	visual: bool = False,
) -> dict:
	for sel in selectors:
		res = click_in_element_by_ratio(driver, sel, x_ratio=x_ratio, y_ratio=y_ratio, y_offset=y_offset, visual=visual)
		if res and res.get('ok'):
			return res
	return { 'ok': False, 'reason': 'no_visible_selector', 'tried': selectors }
