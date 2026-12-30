"use strict";

const $ = selector => document.querySelector(selector);
const app = $("#app");
const labels = {queued:"Queued", processing:"Processing", retrying:"Retrying", review:"Review draft", succeeded:"Completed", failed:"Failed or cancelled"};
const icons = {
  dashboard:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  studio:"M3 5h13v14H3zM16 10l6-4v12l-6-4",
  jobs:"M3 10a9 9 0 1 1 1 7M3 4v6h6M12 7v6l4 2",
  credits:"M2 5h20v14H2zM2 10h20M6 15h3",
  admin:"M12 2l9 4v6q-1 7-9 10-8-3-9-10V6zM8 12l3 3 5-6",
  arrow:"M5 12h14m-5-5 5 5-5 5",
  plus:"M5 12h14M12 5v14",
  download:"M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4",
  upload:"M12 16V3m-5 5 5-5 5 5M4 16v4h16v-4",
  frame:"M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5M10 9l5 3-5 3z",
  out:"M10 3H4v18h6M9 12h13m-5-5 5 5-5 5",
};
const icon = name => `<svg aria-hidden="true" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="${icons[name]}"/></svg>`;
const brand = '<a class="brand" href="#dashboard"><svg aria-hidden="true" viewBox="0 0 36 36"><rect width="36" height="36" rx="11" fill="#6545ed"/><path d="M8 14 21 7l7 4-13 7zM8 24l13-7 7 4-13 7z" fill="white"/></svg>SecureGen AI</a>';
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const date = iso => iso ? new Date(iso).toLocaleString(undefined,{dateStyle:"medium",timeStyle:"medium"}) : "—";
const count = counts => Object.values(counts).reduce((x,y) => x+y,0);
const mode = j => ({ai:"Local AI",template:"Template video",simulation:"Simulation"})[j.mode];
const caption = job => job.mode === "simulation" ? "Simulation · Receipt only" :
  `${mode(job)} · ${esc(job.settings.aspect)} · ${esc(job.settings.duration)}s`;
const badge = ({status,stage}) => `<span class="badge ${esc(status)}" data-status="${esc(status)}">${esc(stage==="cancelled"?"Cancelled":status==="failed"?"Failed":labels[status] || status)}</span>`;
const options = values => values.map(v => `<option>${esc(v)}</option>`).join("");
const details = (obj, style="grid") => `<dl class="${style}">${Object.entries(obj).map(([k,v]) => `<div class="${style==="stats"?"card":""}"><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`;
const heading = (title, subtitle) => `<div><h1 tabindex="-1">${esc(title)}</h1><p>${esc(subtitle)}</p></div>`;
const newJob = `<a href="#studio" class="button">${icon("plus")} New video</a>`;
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
    throw Object.assign(Error(typeof data?.detail === "string" ? data.detail : fallback), {status:res.status});
  }
  return data;
}

function bind(selector, callback) {
  const target = $(selector);
  target.addEventListener(target.tagName === "FORM" ? "submit" : "click", async e => {
    e.preventDefault();
    const button = e.submitter || (target.tagName === "FORM" ? target.querySelector("button") : target);
    if (button.disabled) return;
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
  app.innerHTML = `<div class="auth"><div class="cover">${brand}<div><h2>One photo.<br>A three-scene ad.</h2><p>Write your copy, choose a format and export a silent MP4.</p></div><img src="/art.svg" alt="Fictional Zest citrus soda"><div class="eyebrow">Fictional product · Zest</div></div>
    <main class="stack">${brand}
    ${heading(register?"Create your account":"Welcome back", register?"Use a fictional .test address and a unique password. Your workspace starts with 10 demo credits.":"Sign in to your video workspace.")}
    <form id="auth" class="stack">
      <label>Email address<input name="email" type="email" placeholder="creator@example.test" autocomplete="username" required maxlength="254"></label>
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
    <div class="row"><a class="profile sub" href="#credits">${icon("credits")} <span>${me.available} credits</span></a>
    <button class="ghost" id="out">Sign out ${icon("out")}</button></div></div></header>
    <main class="stack" aria-live="polite">Loading…</main>`;
  bind("#out",async () => {await api("logout",{}); location.hash = "login";});
}

function entries(jobs) {
  if (!jobs.length) return `<div class="empty">${icon("studio")}<h3>No generations here yet</h3><p>Try a different filter or <a href="#studio">start a video</a>.</p></div>`;
  return jobs.map(j => `<a class="entry" href="#jobs/${esc(j.id)}">
    <span class="tile">${icon(j.mode==="simulation"?"jobs":"studio")}</span>
    <div><strong>${esc(j.title)}</strong><div class="sub">${caption(j)}</div></div>
    <span class="sub when">${date(j.created_at)}</span>${badge(j)}${icon("arrow")}</a>`).join("");
}

function overview(me, jobs) {
  const c = me.counts;
  return `<div class="hero">
    <div><div class="eyebrow">Video studio</div><h1 tabindex="-1">Create a product ad</h1>
      <p>Bring a product photo or try the fictional Zest sample.<br>Export a 15- or 30-second MP4 in three formats.</p>
      <a class="button accent" href="#studio">${icon("plus")} New video</a>
    </div><img src="/art.svg" alt="Fictional Zest citrus drink"></div>
  ${details({"Available credits":me.available,"Reserved":me.reserved,"Consumed":me.consumed,"Generations":count(c)},"stats")}
  <section class="card stack"><div class="bar"><h2>Recent generations</h2><a href="#jobs">View history</a></div>
    <div class="row filters">${Object.entries(labels).map(([k,v])=>`<a class="sub" href="#jobs?status=${k}">${v} · ${c[k]||0}</a>`).join("")}</div>
    <div>${entries(jobs.items.slice(0,5))}</div>
  </section><div class="sub">Signed in as ${esc(me.email)} · ${esc(me.role)}</div>`;
}

async function sampleProduct() {
  const img = new Image();
  img.src = "/art.svg";
  await img.decode();
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 860;
  canvas.getContext("2d").drawImage(img,0,0);
  const blob = await new Promise(resolve => canvas.toBlob(resolve,"image/png"));
  if (!blob) throw Error("Sample unavailable. Choose a product photo instead.");
  const transfer = new DataTransfer();
  transfer.items.add(new File([blob],"zest-sample.png",{type:"image/png"}));
  return transfer.files;
}

const copyLimits = {title:40,description:120,cta:28};
function studio(me) {
  $("main").innerHTML = `<div class="bar">${heading("Video studio","Use fictional products and test data only.")}
    <label class="mode">Mode<select name="mode" form="generate"><option value="template">Template video</option>${me.ai_enabled?'<option value="ai">Local AI + video</option>':""}<option value="simulation">Queue simulation</option></select></label></div>
    <form id="generate" class="studio">
    <section class="stack card">
      <div class="bar"><h2>Product details</h2><input id="sample" type="button" value="Use sample"></div>
      <label id="upload" class="upload">
        <input type="file" name="image" required accept="image/jpeg,image/png">
        ${icon("upload")}<span><strong id="filename">Choose a product photo or drop it here</strong>
          <small>JPEG or PNG · Up to 4 MiB and 12 MP · 32–4096 px per side</small></span>
      </label>
      <div id="copyGuide" class="sub">Use English text with standard keyboard punctuation.</div>
      <label><span>Product title <small id="titleCount"></small></span><input name="title" required placeholder="e.g. Zest Citrus Fizz"></label>
      <label><span>Product description <small id="descriptionCount"></small></span><textarea name="description" rows="3" required placeholder="Describe the main benefit in one line."></textarea></label>
      <div class="stack" id="media">
        <label><span>Call to action <small id="ctaCount"></small></span><input name="cta" required value="Learn more"></label>
        <div class="grid">
          <label>Format<select name="aspect"><option value="16:9">16:9 · Landscape</option><option value="9:16">9:16 · Portrait</option><option value="1:1">1:1 · Square</option></select></label>
          <label>Duration<select name="duration"><option value="15">15 seconds</option><option value="30">30 seconds</option></select></label>
        </div>
      </div>
      <div id="ai" class="stack" hidden>
        <label>Target audience<input name="audience" maxlength="80" required></label>
        <div class="grid">
          <label>Language<select name="language">${options(["English","Hindi","Hinglish"])}</select></label>
          <label>Brand tone<select name="tone">${options(["Premium","Minimal","Cinematic","Energetic","Professional","Educational","Social media"])}</select></label>
        </div>
        <label>Marketing objective<input name="objective" required maxlength="80"></label>
        <label>Platform<input name="platform" required maxlength="40"></label>
      </div>
    </section>
    <aside class="stack card">
      <div class="bar"><h2 id="previewTitle">Creative preview</h2><span id="spec" class="sub"></span></div>
      <div id="preview">
        <div class="mat"><div id="frame">
          <img id="photo" hidden alt="Product preview">
          <div id="placeholder">${icon("frame")}<span>Add a photo or use the sample</span></div>
        </div></div>
        <div class="copy"><strong id="preview-title"></strong><span id="preview-description"></span><span id="preview-cta"></span></div>
      </div>
      <p id="info" class="sub"></p><div id="delayed" hidden></div>
      <hr>
      <div class="bar"><span class="sub">${me.available} credits available</span><strong>1 credit</strong></div>
      <button type="submit" ${me.available<1?"disabled":""}></button>
      ${me.available<1?'<a href="#credits">Check your balance</a>':""}
      <small>One credit is held on submission. Failed and cancelled jobs release it automatically.</small>
    </aside></form>`;
  const form = $("#generate");
  const fields = form.elements;
  let nextKey = newKey();
  function update() {
    const ai = fields.mode.value === "ai";
    const simulation = fields.mode.value === "simulation";
    const template = fields.mode.value === "template";
    for (const [selector,show] of [["#media",!simulation],["#upload",!simulation],["#ai",ai]]) {
      const section = $(selector);
      section.hidden = !show;
      section.querySelectorAll("input,select").forEach(el => {el.disabled = !show;});
    }
    $("#sample").hidden = $("#preview").hidden = simulation;
    $("#copyGuide").hidden = !template;
    $("#previewTitle").textContent = simulation ? "Queue simulation" : "Creative preview";
    $("#spec").textContent = simulation ? "" : fields.aspect.value + " · " + fields.duration.value + "s";
    $("#frame").className = ({"16:9":"wide","9:16":"tall","1:1":"square"})[fields.aspect.value];
    for (const [name,max] of Object.entries(template?copyLimits:{title:100,description:800,cta:60})) {
      const field = fields[name];
      const value = field.value;
      field.maxLength = max;
      field.setCustomValidity(value.length>max ? "Shorten this field to "+max+" characters." :
        template && /[^ -~]/.test(value) ? "Use English text with standard keyboard punctuation on a single line." : "");
      $("#"+name+"Count").textContent = value.length + " / " + max;
      $("#preview-"+name).textContent = value.trim() || ({title:"Product title",description:"Your product description",cta:"Call to action"})[name];
    }
    const warning = workerNotice(me,fields.mode.value);
    $("#delayed").hidden = !warning;
    $("#delayed").innerHTML = warning;
    $("#info").textContent = ai ? "The local model drafts your storyboard. Review the headlines before rendering a silent MP4." :
      template ? "Your photo and copy appear across three scenes. The final layout may differ from this preview. Silent MP4, no model required." :
      "Test the background worker and credit ledger with a 30-second delay. You receive a receipt only. No video is created.";
    $("#generate button").innerHTML = icon(simulation?"jobs":"studio")+(simulation?"Run simulation":ai?"Generate draft":"Generate video");
  }
  function preview() {
    const image = fields.image.files[0];
    const photo = $("#photo");
    const valid = image && ["image/jpeg","image/png"].includes(image.type) && image.size > 0 && image.size <= 4*1024*1024;
    fields.image.setCustomValidity(image && !valid ? "Choose a JPEG or PNG up to 4 MiB." : "");
    $("#filename").textContent = image ? image.name : "Choose a product photo or drop it here";
    photo.hidden = true;
    $("#placeholder").hidden = false;
    photo.removeAttribute("src");
    if (valid) {
      const reader = new FileReader();
      reader.onload = () => {
        if (!form.isConnected || image !== fields.image.files[0]) return;
        photo.src = reader.result;
        photo.hidden = false;
        $("#placeholder").hidden = true;
      };
      reader.readAsDataURL(image);
    }
  }
  fields.image.onchange = preview;
  $("#sample").onclick = async () => {
    try {
      const files = await sampleProduct();
      if (!form.isConnected) return;
      fields.image.files = files;
      if (!fields.title.value) fields.title.value = "Zest Citrus Fizz";
      if (!fields.description.value) fields.description.value = "A splash of sunshine in every sip.";
      preview();
      nextKey = newKey();
      update();
    } catch (err) { notice(err.message); }
  };
  fields.mode.onchange = form.oninput = () => {nextKey = newKey(); update();};
  update();
  bind("#generate", async f => {
    // Preserve the submitted version if the form changes while reading a file.
    const key = nextKey;
    const {title,description,mode,image,...settings} = Object.fromEntries(new FormData(f));
    if (!title.trim() || !description.trim()) throw Error("Enter a title and product description.");
    const body = {title,description,mode};
    if (mode !== "simulation") {
      if (!settings.cta.trim()) throw Error("Enter a call to action.");
      if (!image.size || image.size > 4*1024*1024) throw Error("Choose a JPEG or PNG up to 4 MiB.");
      body.image = await new Promise((resolve,reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]);
        reader.onerror = () => reject(Error("Cannot read image."));
        reader.readAsDataURL(image);
      });
      body.settings = {...settings, duration:Number(settings.duration)};
    }
    const result = await api("generate",body,key);
    if (f.isConnected) location.hash = "jobs/" + result.job_id;
  });
}

function pagination(route,total,page) {
  const link = i => `#${route}&page=${i}`;
  return `<div class="row">${page>1?`<a href="${link(page-1)}">Previous</a>`:""}<small>Page ${page} · ${total} ${total===1?"record":"records"}</small>${page*10<total?`<a href="${link(page+1)}">Next</a>`:""}</div>`;
}

function historyView(data,page,status) {
  $("main").innerHTML = `<div class="bar">${heading("Generation history","Open a generation to see its status and results.")}${newJob}</div>
    <section class="card stack"><div class="bar"><h2>All generations</h2>
    <div class="row"><button class="ghost" id="refresh">Refresh</button><select aria-label="Filter by status" id="filter"><option value="">All statuses</option>${Object.entries(labels).map(([key,value])=>`<option ${key===status?"selected":""} value="${key}">${value}</option>`).join("")}</select></div></div>
    <div>${entries(data.items)}</div>${pagination("jobs?status="+status,data.total,page)}</section>`;
  $("#refresh").onclick = route;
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

function workerNotice(me,mode) {
  const label = me.reconciler_ok === false ? "Queue reconciler" :
    mode === "template" && me.renderer_ok === false ? "Video renderer" : "";
  return label ? `<div class="note">${label} heartbeat missing. Jobs may be delayed. Check History before resubmitting or cancel a pending job to release the hold.</div>` : "";
}

function stageLabel(stage) {
  const stages = {
    validating_input:"Validating input",
    simulating_generation:"30-second simulation",
    rendering_video:"Encoding MP4",
    review:"Awaiting approval",
    retrying:"Waiting to retry"
  };
  return stages[stage] || stage.replaceAll("_"," ");
}

function journey(job) {
  return `<section class="card stack">
    <h2>Job timeline</h2>
    <ol class="timeline">${job.events.map(event=>`<li>
      <strong>${esc(stageLabel(event.stage))}</strong>
      <div class="sub">${date(event.created_at)}${event.attempt ? " · Attempt "+esc(event.attempt) : ""}</div>
    </li>`).join("")}</ol>
    <hr>
    ${details({"Job ID":job.id,"Request ID":job.request_id,"Started":date(job.started_at),"Finished":date(job.finished_at)},"references")}
  </section>`;
}

function jobView(job,me) {
  $(".profile span").textContent = me.available+" credits";
  const path = "jobs/"+job.id;
  const complete = job.status === "succeeded";
  const failed = job.status === "failed";
  const review = job.status === "review";
  const video = "/api/"+path+"/video";
  const cancelFocused = document.activeElement?.id === "cancel";
  let output;
  if (failed) {
    output = `<div class="note">${esc(job.error || "Generation failed. Your credit was released.")}</div>
      <div class="row"><button id="retry" ${me.available<1?"disabled":""}>Retry for 1 credit</button><a href="#studio">Start over</a></div>`;
  } else if (complete) {
    output = job.mode === "simulation" ? `<div class="note">${esc(job.result)}. This queue test produces a receipt only.</div>${newJob}` :
      job.has_video ? `<video controls playsinline preload="metadata" aria-label="Generated ad" src="${video}"></video>
        <div class="bar"><small>Available for seven days after completion</small>
        <a class="button" download="securegen-${esc(job.id)}.mp4" href="${video}">${icon("download")} Download MP4</a></div>` :
      '<div class="note">Video unavailable. Completed media expires after seven days.</div>';
  } else {
    output = `${workerNotice(me,job.mode)}
      <p>${review?"Check your storyboard below before approving the render.":"You can close this page and return from History. Status refreshes automatically."}</p>
      <div class="row"><button id="cancel" class="ghost">Cancel job</button></div>`;
  }
  $("main").innerHTML = `<div class="bar">${heading(job.title, mode(job)+" · "+date(job.created_at))}<a href="#jobs">Back to history</a></div>
    <div class="result">
      <div class="stack">
        <section class="card stack">
          <div class="bar">${badge(job)}<span class="sub">${caption(job)}</span></div>
          ${output}
          <hr>
          <p>${esc(job.description)}</p>
          ${details({"Stage":stageLabel(job.stage),"Attempts":job.attempts,"Credit":complete?"Consumed":failed?"Released":"Reserved"},"summary")}
        </section>
        ${review ? editor(job.script) : ""}
        ${complete && job.mode==="ai" && job.script ? `<section class="card stack"><h2>Approved script</h2>${details(job.script.script)}</section>`:""}
        ${details({"Available":me.available,"Reserved":me.reserved,"Consumed":me.consumed},"stats")}
      </div>
      ${journey(job)}
    </div>`;
  if (failed) {
    const key = newKey();
    bind("#retry", async button => {
      const result = await api(path+"/retry",{},key);
      if (button.isConnected) location.hash = "jobs/" + result.job_id;
    });
  }
  if (!complete && !failed) {
    if (cancelFocused) $("#cancel").focus({preventScroll:true});
    bind("#cancel",async () => {
      if (!confirm("Cancel this job and release the reserved credit?")) return;
      const current = version;
      try {
        await api(path+"/cancel",{});
      } catch (err) {
        if (err.status!==409) throw err;
        if (current===version) {
          await route();
          notice("This job already changed state. Check the latest status.");
        }
        return;
      }
      if (current===version) await route();
    });
  }
  if (review) bind("#approve",async form => {
    const draft = structuredClone(job.script);
    for (const [name,value] of new FormData(form)) {
      const keys = name.split(".");
      const last = keys.pop();
      keys.reduce((obj,k)=>obj[k],draft)[last] = value;
    }
    await api(path+"/approve",{script:draft});
    if (form.isConnected) route();
  });
}

function admin(data) {
  return `${heading("Operations","Administrator overview · Refreshes every 10 seconds")}
    ${details({"Users":data.users,"Jobs":data.jobs,"Queue":data.queue,"Worker":data.worker_ok?"Online":"Offline","Credit mismatches":data.mismatches},"stats")}
    <div class="card stack"><h2>Video rendering</h2>
      ${details({"Renderer":data.renderer_ok?"Online":"Offline","Reconciler":data.reconciler_ok?"Online":"Offline","Template jobs pending":data.template_pending,"Oldest pending (seconds)":data.template_oldest_seconds,"Template failures":data.template_failed,"Cancellations":data.cancelled})}
    </div>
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
  const n = Math.min(1000000,Math.max(1,parseInt(params.get("page"),10)||1));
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
      let account = me;
      let checked = Date.now();
      const refresh = async previous => {
        try {
          const job = await api("jobs/"+id);
          if (current!==version) return;
          const state = [job.status,job.stage,job.attempts].join("/");
          const changed = previous && previous.state !== state;
          if (changed || Date.now()-checked>10000 || !previous && ["succeeded","failed"].includes(job.status)) {
            account = await api("me");
            checked = Date.now();
          }
          const balance = [account.available,account.reserved,account.renderer_ok,account.reconciler_ok].join("/");
          if (current !== version) return;
          if (!previous || changed || balance!==previous.balance) {
            jobView(job,account);
          }
          if (["queued","retrying","processing"].includes(job.status))
            timer = setTimeout(()=>refresh({state,balance}),2000);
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
    else if (page==="admin" && me.role==="admin") {
      main.innerHTML = admin(await api("admin"));
      const updateAdmin = async () => {
        if (current !== version) return;
        try {
          const data = await api("admin");
          if (current===version) main.innerHTML = admin(data);
        } catch {
          if (current===version) notice("Operations data may be stale. Retrying in 10 seconds.");
        }
        if (current===version) timer = setTimeout(updateAdmin,10000);
      };
      if (current===version) timer = setTimeout(updateAdmin,10000);
    }
    else main.innerHTML = overview(me,await api("jobs?page=1"));
    if (current === version) { window.scrollTo(0,0); $("h1")?.focus({preventScroll:true}); }
  } catch (err) {
    if (current !== version) return;
    app.innerHTML = `<main class="stack"><h1>Unable to open page</h1><p>${esc(err.message)}</p><div class="row"><button id="reload">Retry</button><a href="#dashboard">Overview</a><a href="#login">Sign in</a></div></main>`;
    $("#reload").onclick = route;
  }
}
window.addEventListener("hashchange",route);
route();
