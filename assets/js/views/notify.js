// "Get notifications" box (front page). Left: feeds that work today, no sign-up. Right: the email waitlist,
// a Netlify form named "waitlist". Netlify registers it from the hidden copy in index.html; field names here must match it.
// Email itself is not running yet (the newsletter is on hold), so the form only collects a wish list and an address.
import { esc, GCAL_SUBSCRIBE } from '../lib.js';

const WANTS = [
  ['reads', "Rook's Read, weekday mornings"],
  ['money', 'Money Week, Saturdays'],
  ['longread', 'The weekend long read'],
  ['counties', 'County updates'],
  ['projects', 'Project updates'],
  ['events', 'Meetings and hearings coming up'],
];

export function notifyHTML() {
  return `<section class="wrap fp-nl" id="notify" aria-labelledby="notifyH">
    <div class="fp-sh"><h2 id="notifyH">Get notifications</h2></div>
    <div class="nt-grid">
      <div class="nt-now">
        <h3>Follow now, no sign-up</h3>
        <ul class="nt-feeds">
          <li><span><b>Everything new</b> on the site</span><span class="nt-acts"><a class="btn" href="feed.xml">RSS</a></span></li>
          <li><span><b>Rook's Read</b>, weekday mornings</span><span class="nt-acts"><a class="btn" href="rook.xml">RSS</a></span></li>
          <li><span><b>Meetings and hearings</b> in your calendar</span><span class="nt-acts"><a class="btn" href="webcal://wvaihub.com/calendar.ics">Subscribe</a><a class="btn" href="${GCAL_SUBSCRIBE}" target="_blank" rel="noopener">Google Calendar</a></span></li>
          <li><span><b>One county or project</b>: open its page and use Follow</span><span class="nt-acts"><a class="btn" href="/counties">Counties</a></span></li>
        </ul>
      </div>
      <form class="cform nt-form" name="waitlist" method="POST" netlify-honeypot="bot-field" novalidate>
        <h3>Email waitlist</h3>
        <input type="hidden" name="form-name" value="waitlist">
        <p class="hp" aria-hidden="true"><label>Leave this empty <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>
        <fieldset>
          <legend>Tick what you'd like</legend>
          ${WANTS.map(([k, l]) => `<label class="radio"><input type="checkbox" name="want" value="${k}"> ${esc(l)}</label>`).join('')}
        </fieldset>
        <label class="fld">Which counties? <span class="dim">(optional)</span>
          <input type="text" name="counties" maxlength="200" autocomplete="off" placeholder="For example: Mason, Tucker">
        </label>
        <label class="fld">Your email
          <input type="email" name="email" required autocomplete="email" maxlength="200">
        </label>
        <div class="cform-actions"><button type="submit" class="btn pri">Join the waitlist</button><span class="cform-status" role="status" aria-live="polite"></span></div>
        <p class="dim nt-privacy">Email isn't running yet. We keep your address with our form provider (Netlify) for one purpose: when email starts, we write once and ask you to confirm. Nothing else is sent until you do. We never share or sell it. To be taken off, <a href="/contact">tell us</a> and we delete it.</p>
      </form>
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
      form.outerHTML = `<div><h3>Email waitlist</h3><div class="side-box act"><h4>You're on the list</h4><p><b>Thank you.</b> When email starts, we'll write once to ask you to confirm. Until then, the feeds here work today.</p></div></div>`;
    } catch (err) {
      console.warn('waitlist form failed', err);
      btn.disabled = false;
      status.textContent = "That didn't go through. Please try again in a few minutes.";
    }
  });
}
