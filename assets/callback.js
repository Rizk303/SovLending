// Sovereign Lending callback boosters (same idea as the Lockfold waitlist boosters):
// 1. a quick callback box placed inside guide articles,
// 2. every .cbform on the page sends straight to Formspree without leaving the page,
// 3. a small bar that appears when the reader pauses scrolling, and jumps to the nearest callback form.
(() => {
const FORM_ENDPOINT = "https://formspree.io/f/mjywgnga";   // same Formspree form as the homepage
const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } },
                set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
const AMOUNTS = ["£5,000 to £25,000", "£25,000 to £50,000", "£50,000 to £100,000", "£100,000 to £250,000", "£250,000 to £500,000"];

let n = 0;
function formHTML() {
  const id = "cb" + (++n);
  return `<form novalidate>
    <div class="cb-hp" aria-hidden="true"><label>Leave this empty <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
    <div class="cb-row">
      <div><label class="cb-l" for="${id}n">Your name</label><input id="${id}n" name="name" autocomplete="name" required></div>
      <div><label class="cb-l" for="${id}p">Mobile number</label><input id="${id}p" name="phone" type="tel" autocomplete="tel" inputmode="tel" required></div>
    </div>
    <div><label class="cb-l" for="${id}a">How much do you need?</label><select id="${id}a" name="amount" required><option value="">Choose an amount</option>${AMOUNTS.map(a => `<option>${a}</option>`).join("")}</select></div>
    <button type="submit">Request my free callback</button>
  </form>
  <p class="cb-err" role="alert"></p>
  <p class="cb-fine">Limited companies only. We'll only use your details to call you about your enquiry. <a href="/privacy/">Privacy notice</a></p>
  <div class="cb-done" role="status"><strong>Callback requested</strong><p>Thanks. A case manager will call you within 24 hours on working days (Monday to Saturday, 9am to 5pm). In a hurry? <a href="tel:+447354007264">Call 07354 007264</a>.</p></div>`;
}

function box(title, text, tag) {
  const d = document.createElement("div");
  d.className = "cbbox";
  d.innerHTML = `<div class="cb-copy"><${tag}></${tag}><p></p><ul class="cb-points"><li>Free, no-obligation assessment</li><li>Won't affect your credit score</li><li>One case manager from first call to funds</li></ul></div><div class="cbform">${formHTML()}</div>`;
  d.querySelector(tag).textContent = title;
  d.querySelector(".cb-copy p").textContent = text;
  return d;
}

// Fill any empty .cbform placeholders written into the page
document.querySelectorAll(".cbform:empty").forEach(el => { el.innerHTML = formHTML(); });

// 1. In-article box on guide and industry pages
const prose = document.querySelector("main .prose");
if (prose && !prose.querySelector(".cbbox:not(#callback)")) {
  const hs = [...prose.querySelectorAll(":scope > h2")];
  const at = hs.find(h => /lender|loan can|when .*loan|how .*help|what it costs|compared/i.test(h.textContent) && hs.indexOf(h) >= 2)
          || hs[Math.min(3, hs.length - 1)];
  if (at && hs.length >= 3) prose.insertBefore(box("Want to know what your business could borrow?",
    "Leave your name and number and a case manager will call you back. Unsecured loans from £5,000 to £500,000 for UK limited companies.", "h3"), at);
}

// 2. Wire up every callback form
const ukPhone = v => v.replace(/\D/g, "").replace(/^44/, "0").length >= 10;
function wire(wrap) {
  if (!wrap.querySelector("form")) wrap.innerHTML = formHTML();
  const form = wrap.querySelector("form"); if (form.dataset.wired) return; form.dataset.wired = "1";
  const err = wrap.querySelector(".cb-err"), btn = form.querySelector("button");
  const show = m => { err.textContent = m; err.style.display = m ? "block" : "none"; };
  form.addEventListener("submit", async e => {
    e.preventDefault(); show("");
    const name = form.name.value.trim(), phone = form.phone.value.trim(), amount = form.amount.value;
    if (name.length < 2) { show("Enter your name."); form.name.focus(); return; }
    if (!ukPhone(phone)) { show("Enter a UK phone number, for example 07700 900123."); form.phone.focus(); return; }
    if (!amount) { show("Choose how much you need."); form.amount.focus(); return; }
    if (form.website.value) { wrap.classList.add("sent"); return; }
    btn.disabled = true; btn.textContent = "Sending…";
    try {
      const r = await fetch(FORM_ENDPOINT, { method: "POST", headers: { "Accept": "application/json", "Content-Type": "application/json" },
        body: JSON.stringify({ _subject: "Callback request: " + name, name, phone, amount, form: "Quick callback", page: location.pathname, notes: form.dataset.note || "" }) });
      if (!r.ok) throw new Error();
      wrap.classList.add("sent");
      store.set("sl_requested", "1"); document.querySelector(".cbbar")?.remove();
    } catch {
      show("That didn't send. Please try again, or call us on 07354 007264.");
    }
    btn.disabled = false; btn.textContent = "Request my free callback";
  });
}
document.querySelectorAll(".cbform").forEach(wire);
// lets the homepage drop a callback form into the eligibility-check result
window.SLCallback = { mount: (el, note) => { wire(el); if (note) el.querySelector("form").dataset.note = note; } };

// 3. Pause bar
if (!store.get("sl_requested") && !store.get("sl_bar_closed")) {
  const bar = document.createElement("div");
  bar.className = "cbbar";
  bar.setAttribute("role", "region"); bar.setAttribute("aria-label", "Request a callback");
  bar.innerHTML = `<span><span class="cb-long">Need funding for your business? </span><b>Free callback, no obligation.</b></span><button type="button" class="cbbar-go">Request a callback</button><button type="button" class="cbbar-x" aria-label="Close">×</button>`;
  document.body.appendChild(bar);
  const forms = () => [...document.querySelectorAll(".cbform, #callback")].filter(f => f.offsetParent !== null && !f.classList.contains("sent"));
  bar.querySelector(".cbbar-go").addEventListener("click", () => {
    const mid = innerHeight / 2;
    const f = forms().sort((a, b) => Math.abs(a.getBoundingClientRect().top - mid) - Math.abs(b.getBoundingClientRect().top - mid))[0];
    if (f) { f.scrollIntoView({ behavior: "smooth", block: "center" }); setTimeout(() => f.querySelector("input:not([type=hidden]):not([name=website])")?.focus({ preventScroll: true }), 500); }
    else location.href = "/#contact";
  });
  bar.querySelector(".cbbar-x").addEventListener("click", () => { bar.remove(); store.set("sl_bar_closed", "1"); });
  // keep the bar out of the way while a callback form is on screen
  const seen = new Set();
  const io = new IntersectionObserver(es => { es.forEach(e => e.isIntersecting ? seen.add(e.target) : seen.delete(e.target)); bar.classList.toggle("off", seen.size > 0); });
  document.querySelectorAll(".cbform, #callback, #contact").forEach(f => io.observe(f));
  // show when the reader pauses after reading a little; hide while they scroll
  let t = null; const startY = scrollY;
  addEventListener("scroll", () => {
    bar.classList.remove("on");
    clearTimeout(t);
    t = setTimeout(() => {
      if (Math.abs(scrollY - startY) > innerHeight * 0.6 || scrollY > innerHeight) bar.classList.add("on");
    }, 900);
  }, { passive: true });
}

// The homepage's full form tells us when it has been sent, so the bar stops showing
document.addEventListener("sl:requested", () => { store.set("sl_requested", "1"); document.querySelector(".cbbar")?.remove(); });
})();
