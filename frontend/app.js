"use strict";

const $ = selector => document.querySelector(selector);
const app = $("#app");
const labels = {queued:"Queued", processing:"Processing", retrying:"Retrying", review:"Review draft", succeeded:"Completed", failed:"Failed"};
const icons = {
  dashboard:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  studio:"M3 5h13v14H3zM16 10l6-4v12l-6-4",
  jobs:"M3 10a9 9 0 1 1 1 7M3 4v6h6M12 7v6l4 2",
  credits:"M2 5h20v14H2zM2 10h20M6 15h3",
  admin:"M12 2l9 4v6q-1 7-9 10-8-3-9-10V6zM8 12l3 3 5-6",
  arrow:"M5 12h14m-5-5 5 5-5 5",
  out:"M10 3H4v18h6M9 12h13m-5-5 5 5-5 5",
};
const icon = name => `<svg aria-hidden="true" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="${icons[name]}"/></svg>`;
const brand = '<a class="brand" href="#dashboard"><svg aria-hidden="true" viewBox="0 0 32 32"><rect width="32" height="32" rx="9" fill="#cbfa8b"/><path fill="#113e35" d="M7 8h13l6 6H13l7 7h5v4H12L6 18h12L11 12H7Z"/></svg> SecureGen AI</a>';
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const date = iso => iso ? new Date(iso).toLocaleString(undefined,{dateStyle:"medium",timeStyle:"medium"}) : "—";
const count = counts => Object.values(counts).reduce((x,y) => x+y,0);
const mode = j => j.mode === "ai" ? "Local AI" : "Simulation";
const badge = status => `<span class="badge ${esc(status)}" data-status="${esc(status)}">${esc(labels[status] || status)}</span>`;
const options = values => values.map(v => `<option>${esc(v)}</option>`).join("");
const details = (obj, style="grid") => `<dl class="${style}">${Object.entries(obj).map(([k,v]) => `<div class="${style==="stats"?"card":""}"><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`;
const heading = (title, subtitle) => `<div><h1 tabindex="-1">${esc(title)}</h1><p>${esc(subtitle)}</p></div>`;
const newJob = `<a href="#studio" class="button">New generation ${icon("arrow")}</a>`;
let timer, alertTimer, version = 0;
function newKey() {
  // Chromium restricts randomUUID on the Docker-internal HTTP origin.
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  return Array.from(bytes,(b,i)=>([4,6,8,10].includes(i)?"-":"")+b.toString(16).padStart(2,"0")).join("");
}

function notice(message) {
  clearTimeout(alertTimer);
  $("#alert").hidden = !message;
  $("#alert").textContent = message;
  alertTimer = setTimeout(() => {$("#alert").hidden = true;}, 7000);
}

async function api(path, body, key) {
  const headers = {"Accept":"application/json"};
  if (body) headers["Content-Type"] = "application/json";
  if (key) headers["Idempotency-Key"] = key;
  const res = await fetch("/api/" + path, {
    method:body?"POST":"GET", headers, body:JSON.stringify(body),
    cache:"no-store", signal:AbortSignal.timeout(15000)
  });
  const data = res.status === 204 ? {} : await res.json().catch(() => null);
  if (res.status === 429 && data?.challenge && path.startsWith("jobs?")) {
    const answer = prompt("History limit reached. For one more page solve " + data.challenge.join(" + "));
    if (answer !== null && /^\d{1,2}$/.test(answer)) {
      await api("history-check", {answer:Number(answer)});
      return api(path);
    }
  }
  if (res.status === 401 && path !== "login") location.hash = "login";
  if (!res.ok || data === null) {
    const fallback = res.status === 429 ? "Too many requests. Wait a minute and retry." : "Request failed (" + res.status + "). Check the details and try again.";
    throw Error(typeof data?.detail === "string" ? data.detail : fallback);
  }
  return data;
}

function bind(selector, callback) {
  const target = $(selector);
  target.addEventListener(target.tagName === "FORM" ? "submit" : "click", async e => {
    e.preventDefault();
    const button = e.submitter || target;
    const label = button.innerHTML;
    button.disabled = true;
    button.textContent = "Working…";
    notice("");
    try { await callback(target); }
    catch (err) { notice(err.message); }
    finally { button.disabled = false; button.innerHTML = label; }
  });
}

function auth(register) {
  const action = register ? "Create account" : "Sign in";
  app.innerHTML = `<div class="auth"><div class="cover">${brand}<div><h2>Product stories,<br>frame by frame.</h2><p>One workspace for your briefs, drafts and generations.</p></div></div>
    <main class="stack">${brand}
    ${heading(register?"Create your account":"Welcome back", register?"Start your private workspace.":"Sign in to your studio.")}
    <form id="auth" class="stack">
      <label>Email address<input name="email" type="email" autocomplete="username" required maxlength="254"></label>
      <label>Password<input name="password" type="password" autocomplete="${register?"new":"current"}-password" required minlength="10" maxlength="128">
      ${register?"<small>Use at least 10 characters.</small>":""}</label>
      <button>${action} ${icon("arrow")}</button>
    </form>
    <p>${register?'Already registered? <a href="#login">Sign in</a>':'New here? <a href="#register">Create account</a>'}</p>
    </main></div>`;
  bind("#auth", async form => {
    const body = Object.fromEntries(new FormData(form));
    if (register) await api("register",body);
    await api("login",body);
    location.hash = "dashboard";
  });
}

function shell(me, page) {
  const routes = {dashboard:"Overview",studio:"Studio",jobs:"History",credits:"Credits"};
  if (me.role === "admin") routes.admin = "Admin";
  app.innerHTML = `<header><div class="bar">${brand}
    <nav aria-label="Workspace">${Object.entries(routes).map(([key,label]) => `<a ${key===page?'aria-current="page"':""} href="#${key}">${icon(key)}${label}</a>`).join("")}</nav>
    <div class="row"><a class="profile sub" href="#credits">${me.available} credits</a>
    <button class="ghost" id="out">Sign out ${icon("out")}</button></div></div></header>
    <main class="stack" aria-live="polite">Loading…</main>`;
  bind("#out",async () => {await api("logout",{}); location.hash = "login";});
}

function entries(jobs) {
  if (!jobs.length) return '<div class="empty"><h3>No generations to show</h3><p>Start a generation in Studio or select another filter.</p></div>';
  return jobs.map(j => `<a class="entry" href="#jobs/${esc(j.id)}"><div><strong>${esc(j.title)}</strong><div class="sub">${mode(j)} · ${date(j.created_at)}</div></div>${badge(j.status)}${icon("arrow")}</a>`).join("");
}

function overview(me, jobs) {
  const c = me.counts;
  return `<div class="hero"><div><h1>Your workspace</h1><p>${me.ai_enabled ? "Local AI and simulation enabled" : "Assignment simulation · AI disabled"}</p></div><a class="button accent" href="#studio">New generation ${icon("arrow")}</a></div>
  ${details({"Available credits":me.available,"Reserved":me.reserved,"Consumed":me.consumed,"Generations":count(c)},"stats")}
  <div class="card stack"><div class="bar"><h2>Recent generations</h2><a href="#jobs">View history</a></div>
    <div class="row">${Object.entries(labels).map(([k,v])=>`<a class="sub" href="#jobs?status=${k}">${v} · ${c[k]||0}</a>`).join("")}</div>
    <div>${entries(jobs.items.slice(0,5))}</div>
  </div><div class="sub">Signed in as ${esc(me.email)} · ${esc(me.role)}</div>`;
}

function studio(me) {
  $("main").innerHTML = `${heading("Generation studio","Describe the product and choose how to process your brief.")}
    <form id="generate" class="grid studio">
    <div class="stack card">
      <label>Generation mode<select name="mode"><option value="simulation">Assignment simulation</option>${me.ai_enabled?'<option value="ai">Local AI + template video</option>':""}</select></label>
      <div id="info" class="note"></div>
      <label>Product title<input name="title" required maxlength="100" placeholder="e.g. Ridge water bottle"></label>
      <label>Product description<textarea name="description" rows="5" maxlength="800" required placeholder="What makes this product stand out?"></textarea></label>
      <div id="ai" class="stack" hidden>
        <label>Product image<input type="file" name="image" accept="image/jpeg,image/png"></label>
        <label>Target audience<input name="audience" maxlength="80" required></label>
        <div class="grid">
          <label>Language<select name="language">${options(["English","Hindi","Hinglish"])}</select></label>
          <label>Brand tone<select name="tone">${options(["Premium","Minimal","Cinematic","Energetic","Professional","Educational","Social media"])}</select></label>
          <label>Duration<select name="duration"><option value="15">15 seconds</option><option value="30">30 seconds</option></select></label>
          <label>Format<select name="aspect">${options(["16:9","9:16","1:1"])}</select></label>
        </div>
        <label>Marketing objective<input name="objective" required maxlength="80"></label>
        <label>Call to action<input name="cta" required maxlength="60"></label>
        <label>Platform<input name="platform" required maxlength="40"></label>
      </div>
    </div>
    <aside class="stack card"><h2>Credit summary</h2>
      ${details({"Available":me.available,"Cost":"1 credit"})}
      <p>We reserve one credit when you submit. Only completed jobs consume it. Failed jobs release it.</p>
      <button ${me.available<1?"disabled":""}>Generate video ${icon("studio")}</button>
      ${me.available<1?'<a href="#credits">Check your balance</a>':""}
    </aside></form>`;
  const form = $("#generate");
  function update() {
    const ai = form.elements.mode.value === "ai";
    $("#ai").hidden = !ai;
    $("#ai").querySelectorAll("input,select").forEach(el => {el.disabled = !ai;});
    $("#info").textContent = ai ? "Local model analysis, script and storyboard. Review your draft before a simulated wait and real template MP4 render." : "A worker simulates processing for 30–90 seconds. No AI inference or video file." + (me.ai_enabled?"":" Local AI is disabled.");
  }
  form.elements.mode.onchange = update;
  update();
  let key = newKey();
  form.oninput = () => {key = newKey();};
  bind("#generate", async f => {
    const {title,description,mode,image,...settings} = Object.fromEntries(new FormData(f));
    if (!title.trim() || !description.trim()) throw Error("Enter a title and product description.");
    const body = {title,description,mode};
    if (mode === "ai") {
      if (!image.size || image.size > 4*1024*1024) throw Error("Choose a JPEG or PNG up to 4 MB.");
      body.image = await new Promise((resolve,reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]);
        reader.onerror = () => reject(Error("Cannot read image."));
        reader.readAsDataURL(image);
      });
      body.settings = {...settings, duration:Number(settings.duration)};
    }
    const result = await api("generate",body,key);
    location.hash = "jobs/" + result.job_id;
  });
}

function pagination(route,total,page) {
  const link = i => `#${route}&page=${i}`;
  return `<div class="row">${page>1?`<a href="${link(page-1)}">Previous</a>`:""}<small>Page ${page} · ${total} ${total===1?"record":"records"}</small>${page*10<total?`<a href="${link(page+1)}">Next</a>`:""}</div>`;
}

function historyView(data,page,status) {
  $("main").innerHTML = `<div class="bar">${heading("Generation history","Open a generation to see its status and results.")}${newJob}</div>
    <section class="card stack"><div class="bar"><h2>All generations</h2>
    <select aria-label="Filter by status" id="filter"><option value="">All statuses</option>${Object.entries(labels).map(([key,value])=>`<option ${key===status?"selected":""} value="${key}">${value}</option>`).join("")}</select></div>
    <div>${entries(data.items)}</div>${pagination("jobs?status="+status,data.total,page)}</section>`;
  $("#filter").onchange = e => {location.hash = "jobs?status=" + e.target.value;};
}

function credits(me,data,page) {
  return `${heading("Credits",me.email)}
  ${details({"Initial grant":me.funded,"Available":me.available,"Reserved":me.reserved,"Consumed":me.consumed},"stats")}
  <section class="card stack"><h2>Transactions</h2><div>${data.items.map(row => `<div class="entry"><div><strong>${esc(row.kind)} · ${date(row.created_at)}</strong><div class="sub">Transaction ${esc(row.id)}</div>
  ${row.job_id?`<a href="#jobs/${esc(row.job_id)}">Job ${esc(row.job_id)}</a>`:""}</div><strong>${esc(row.amount)} cr</strong></div>`).join("")}</div>
  ${pagination("credits?",data.total,page)}</section>`;
}

function editor(draft) {
  const fields = (obj,prefix) => Object.entries(obj).filter(([,v])=>typeof v==="string").map(([k,v]) => {
    const name = prefix+"."+esc(k);
    if (k==="transition") return `<label>Transition<select name="${name}">${options(v==="cut"?["cut","fade"]:["fade","cut"])}</select></label>`;
    const label = (k[0].toUpperCase()+k.slice(1)).replaceAll("_"," ");
    return `<label>${esc(label)}<input name="${name}" required maxlength="${k==="headline"?50:240}" value="${esc(v)}"></label>`;
  }).join("");
  return `<form id="approve" class="stack"><section class="card stack"><h2>Product analysis</h2>${details(draft.analysis)}
    <hr><h2>Review script</h2><p>Check all claims before approving. Only scene headlines appear in the silent video.</p>
    ${fields(draft.script,"script")}</section>
    ${draft.storyboard.scenes.map((scene,i)=>`<section class="card stack"><h2>Scene ${i+1} · ${scene.duration_seconds}s</h2>${fields(scene,"storyboard.scenes."+i)}</section>`).join("")}
    <button>Approve and render</button></form>`;
}

function jobView(job,me) {
  $(".profile").textContent = me.available+" credits";
  const path = "jobs/"+job.id;
  const complete = job.status === "succeeded";
  const failed = job.status === "failed";
  const review = job.status === "review";
  const video = "/api/"+path+"/video";
  $("main").innerHTML = `<div class="bar">${heading(job.title, mode(job)+" · "+date(job.created_at))}${badge(job.status)}</div>
    <div class="card stack">
      <div class="bar"><h2>${esc(labels[job.status])}</h2><a href="#jobs">Back to history</a></div>
      <p>${esc(job.description)}</p>
      ${details({"Stage":job.stage.replaceAll("_"," "),"Attempts":job.attempts,"Started":date(job.started_at),"Finished":date(job.finished_at),"Job / ledger reference":job.id,"Credit":complete?"Consumed":failed?"Released":"Reserved"})}
      ${failed?`<div class="note">${esc(job.error || "Generation failed. Try again later.")}</div><button id="retry">Retry generation</button>`:""}
      ${complete && job.mode === "ai" && !job.has_video ? '<div class="note">Video expired after seven days.</div>' :
        complete ? job.mode === "ai" ? `<video controls preload="metadata" src="${video}"></video><a class="button" download="advertisement.mp4" href="${video}">Download MP4</a>` : `<div class="note">${esc(job.result)}. No AI inference or video file.</div>` : ""}
      ${!complete&&!failed&&!review?"<p>Processing continues if you close this page. Status refreshes automatically.</p>":""}
    </div>
    ${review ? editor(job.script) : ""}
    ${complete && job.script ? `<section class="card stack"><h2>Approved script</h2>${details(job.script.script)}</section>`:""}
    ${details({"Available":me.available,"Reserved":me.reserved,"Consumed":me.consumed},"stats")}`;
  if (failed) {
    const key = newKey();
    bind("#retry", async () => {location.hash = "jobs/" + (await api(path+"/retry",{},key)).job_id;});
  }
  if (review) bind("#approve",async form => {
    const draft = structuredClone(job.script);
    for (const [name,value] of new FormData(form)) {
      const keys = name.split(".");
      const last = keys.pop();
      keys.reduce((obj,k)=>obj[k],draft)[last] = value;
    }
    await api(path+"/approve",{script:draft});
    route();
  });
}

function admin(data) {
  return `${heading("Operations","Administrator overview")}
    ${details({"Users":data.users,"Jobs":data.jobs,"Queue":data.queue,"Worker":data.worker_ok?"Online":"Offline","Credit mismatches":data.mismatches},"stats")}
    <div class="card stack"><h2>Job distribution</h2>${details(data.counts)}</div>
    <div class="split"><div class="card stack"><h2>Recent failures</h2>${data.failures.map(f=>`<p>${esc(f.id)} · ${esc(f.error)}</p>`).join("")||"No recent failures."}</div>
    <div class="card stack"><h2>Security events</h2>${data.security.map(e=>`<p>${date(e.created_at)} · ${esc(e.event)}</p>`).join("")||"No recent events."}</div></div>`;
}

async function route() {
  const current = ++version;
  clearTimeout(timer);
  notice("");
  const [fragment,q] = location.hash.slice(1).split("?");
  const [page,id] = (fragment || "dashboard").split("/");
  const params = new URLSearchParams(q);
  const n = Math.max(1,parseInt(params.get("page"),10)||1);
  const status = Object.hasOwn(labels,params.get("status")) ? params.get("status") : "";
  document.title = page[0].toUpperCase()+page.slice(1)+" · SecureGen AI";
  if (["register","login"].includes(page)) return auth(page==="register");
  try {
    const me = await api("me");
    if (current !== version) return;
    shell(me,page);
    const main = $("main");
    if (page==="studio") studio(me);
    else if (page==="jobs" && id && /^[0-9a-f-]{36}$/.test(id)) {
      const refresh = async previous => {
        try {
          const job = await api("jobs/"+id);
          const signature = [job.status,job.stage,job.attempts].join("/");
          if (current !== version) return;
          if (signature !== previous) {
            const account = previous ? await api("me") : me;
            if (current !== version) return;
            jobView(job,account);
          }
          if (["queued","retrying","processing"].includes(job.status))
            timer = setTimeout(()=>refresh(signature),2000);
        } catch (err) {
          if (current !== version) return;
          if (!previous) throw err;
          notice("Status unavailable. Retrying in 5 seconds.");
          timer = setTimeout(()=>refresh(previous),5000);
        }
      };
      await refresh();
    } else if (page==="jobs") {
      const data = await api("jobs?page="+n+(status?"&status="+status:""));
      if (current === version) historyView(data,n,status);
    } else if (page==="credits") main.innerHTML = credits(me,await api("credits/history?page="+n),n);
    else if (page==="admin" && me.role==="admin") main.innerHTML = admin(await api("admin"));
    else main.innerHTML = overview(me,await api("jobs?page=1"));
    if (current === version) $("h1")?.focus();
  } catch (err) {
    if (current !== version) return;
    app.innerHTML = `<main class="stack"><h1>Unable to open page</h1><p>${esc(err.message)}</p><div class="row"><button id="reload">Retry</button><a href="#dashboard">Overview</a><a href="#login">Sign in</a></div></main>`;
    $("#reload").onclick = route;
  }
}
window.addEventListener("hashchange",route);
route();
