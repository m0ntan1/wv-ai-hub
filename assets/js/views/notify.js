// "Get notifications" box (front page). Left: feeds that work today, no sign-up. Right: the email waitlist,
// a Netlify form named "waitlist". Netlify registers it from the hidden copy in index.html; field names here must match it.
// Email itself is not running yet (the newsletter is on hold), so the form only collects a wish list and an address.
import { esc, GCAL_SUBSCRIBE } from '../lib.js';

const WANTS = [
  ['reads', "Rook's Read (weekdays)"],
  ['money', 'Money Week (Saturdays)'],
  ['longread', 'Weekend long read'],
  ['counties', 'County updates'],
  ['projects', 'Project updates'],
  ['events', 'Upcoming meetings and hearings'],
];

export function notifyHTML() {
  return `<section class="wrap fp-nl" id="notify" aria-labelledby="notifyH">
    <div class="fp-sh"><h2 id="notifyH">Get notifications</h2></div>
    <div class="nt-grid">
      <form class="nt-form" name="waitlist" method="POST" netlify-honeypot="bot-field" novalidate>
        <h3>Email waitlist</h3>
        <input type="hidden" name="form-name" value="waitlist">
        <p class="hp" aria-hidden="true"><label>Leave this empty <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>
        <div class="nt-row">
          <label class="nt-email"><span class="sr-only">Your email</span>
            <input type="email" name="email" required autocomplete="email" maxlength="200" placeholder="you@example.com">
          </label>
          <button type="submit" class="btn pri">Join the waitlist</button>
        </div>
        <fieldset class="nt-wants">
          <legend>What you'd like <span class="dim">(optional)</span></legend>
          ${WANTS.map(([k, l]) => `<label class="nt-pill"><input type="checkbox" name="want" value="${k}"> ${esc(l)}</label>`).join('')}
        </fieldset>
        <label class="nt-cty"><span>Which counties? <span class="dim">(optional)</span></span>
          <input type="text" name="counties" maxlength="200" autocomplete="off" placeholder="For example: Mason, Tucker">
        </label>
        <span class="cform-status" role="status" aria-live="polite"></span>
        <p class="dim nt-privacy">Email isn't sending yet. When it starts, we write once and ask you to confirm; nothing else until you do. Your address stays with our form provider (Netlify), never shared or sold. <a href="/contact">Tell us</a> and we delete it.</p>
      </form>
      <div class="nt-now">
        <h3>Follow now, no sign-up</h3>
        <ul class="nt-feeds">
          <li><a class="btn" href="feed.xml">Everything new <span class="dim">RSS</span></a></li>
          <li><a class="btn" href="rook.xml">Rook's Read <span class="dim">RSS</span></a></li>
          <li><a class="btn" href="webcal://wvaihub.com/calendar.ics">Meetings calendar</a></li>
          <li><a class="btn" href="${GCAL_SUBSCRIBE}" target="_blank" rel="noopener">Add to Google Calendar</a></li>
          <li><a class="btn" href="/counties">Follow a county or project</a></li>
        </ul>
        <p class="dim nt-hint">Each county and project page has its own Follow feed and calendar.</p>
      </div>
    </div>
  </section>`;
}

export function wireNotify(root) {
  const form = root.querySelector('form[name=waitlist]'); if (!form) return;
  const status = form.querySelector('.cform-status'), btn = form.querySelector('button[type=submit]');
  form.addEventListener('submit', async ev => {
    ev.preventDefault();
    if (!form.email.value.trim() || !form.email.checkValidity()) { status.textContent = 'Please enter a full email address.'; form.email.focus(); return; }
    btn.disabled = true; status.textContent = 'Sending…';
    try {
      const r = await fetch('/', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams(new FormData(form)).toString() });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      form.outerHTML = `<div class="nt-form"><h3>Email waitlist</h3><div class="side-box act nt-done"><h4>You're on the list</h4><p><b>Thank you.</b> When email starts, we'll write once to ask you to confirm. Until then, the feeds here work today.</p></div></div>`;
    } catch (err) {
      console.warn('waitlist form failed', err);
      btn.disabled = false;
      status.textContent = "That didn't go through. Please try again in a few minutes.";
    }
  });
}
