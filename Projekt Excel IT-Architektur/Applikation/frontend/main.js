// Elements
const dzInternal = document.getElementById("dz-internal");
const dzPdf      = document.getElementById("dz-pdf");
const inputInternal = document.getElementById("internalFile");
const inputPdfs     = document.getElementById("pdfFiles");
 
const listInternal  = document.getElementById("list-internal");
const listPdfs      = document.getElementById("list-pdfs");
const pdfCount      = document.getElementById("pdfCount");
 
const pingButton    = document.getElementById("pingButton");
const exportButton  = document.getElementById("exportButton");
const resetAllBtn   = document.getElementById("resetAll");
const clearPdfBtn   = document.getElementById("clearPdf");
 
const tolInput      = document.getElementById("tolInput");
const tolRange      = document.getElementById("tolRange");
const colorize      = document.getElementById("colorize");
 
const toast         = document.getElementById("toast");
const overlay       = document.getElementById("overlay");
const progressList  = document.getElementById("progressList");
const overallFill   = document.getElementById("overallFill");
const overallPct    = document.getElementById("overallPct");
 
// State
let internalFile = null;
let pdfFiles = [];
 
// Helpers
function showToast(msg, type="ok"){
  toast.textContent = msg;
  toast.className = ""; // reset
  toast.classList.add("show", type);
  setTimeout(() => { toast.classList.remove("show"); }, 3500);
}
function setOverlay(show){
  overlay.classList.toggle("show", !!show);
}
function bytesToSize(bytes){
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes/1024; if (kb < 1024) return `${kb.toFixed(1)} KB`;
  const mb = kb/1024; return `${mb.toFixed(2)} MB`;
}
 
// UI sync Toleranz
function syncTol(fromInput){
  if (fromInput){
    tolRange.value = tolInput.value || "0.01";
  } else {
    tolInput.value = tolRange.value;
  }
}
tolInput.addEventListener("input", ()=>syncTol(true));
tolRange.addEventListener("input", ()=>syncTol(false));
syncTol(true);
 
// File lists
function renderInternal(){
  listInternal.innerHTML = "";
  if (!internalFile){ return; }
  const li = document.createElement("li");
  li.innerHTML = `<div>${internalFile.name}</div><div class="meta">${bytesToSize(internalFile.size)}</div>`;
  listInternal.appendChild(li);
}
function renderPdfs(){
  listPdfs.innerHTML = "";
  pdfCount.textContent = String(pdfFiles.length);
  pdfFiles.forEach(f=>{
    const li = document.createElement("li");
    li.innerHTML = `<div>${f.name}</div><div class="meta">${bytesToSize(f.size)}</div>`;
    listPdfs.appendChild(li);
  });
}
 
// Dropzone generic
function wireDropzone(zone, input){
  const onClick = () => input.click();
  zone.addEventListener("click", onClick);
  zone.addEventListener("keydown", (e)=>{ if(e.key==="Enter"||e.key===" "){ e.preventDefault(); input.click(); } });
 
  ["dragenter","dragover"].forEach(evt=>{
    zone.addEventListener(evt, (e)=>{ e.preventDefault(); e.stopPropagation(); zone.classList.add("dragover"); });
  });
  ["dragleave","drop"].forEach(evt=>{
    zone.addEventListener(evt, (e)=>{ e.preventDefault(); e.stopPropagation(); zone.classList.remove("dragover"); });
  });
 
  zone.addEventListener("drop", (e)=>{
    const files = Array.from(e.dataTransfer.files || []);
    if (!files.length) return;
    if (input === inputInternal){
      const f = files.find(x=>/\.xlsx$|\.xls$/i.test(x.name));
      if (!f){ showToast("Bitte eine Excel (.xlsx/.xls) ablegen.", "warn"); return; }
      internalFile = f; renderInternal();
    } else {
      const valid = files.filter(x=>/\.pdf$/i.test(x.name));
      if (!valid.length){ showToast("Nur PDF-Dateien sind erlaubt.", "warn"); return; }
      pdfFiles = pdfFiles.concat(valid);
      renderPdfs();
    }
  });
 
  input.addEventListener("change", ()=>{
    const files = Array.from(input.files || []);
    if (!files.length) return;
    if (input === inputInternal){
      const f = files[0];
      if (!/\.xlsx$|\.xls$/i.test(f.name)){ showToast("Bitte eine Excel (.xlsx/.xls) wählen.", "warn"); input.value=""; return; }
      internalFile = f; renderInternal();
    } else {
      const valid = files.filter(x=>/\.pdf$/i.test(x.name));
      if (!valid.length){ showToast("Nur PDF-Dateien sind erlaubt.", "warn"); input.value=""; return; }
      pdfFiles = pdfFiles.concat(valid);
      renderPdfs();
    }
  });
}
wireDropzone(dzInternal, inputInternal);
wireDropzone(dzPdf, inputPdfs);
 
// Buttons
pingButton.addEventListener("click", async ()=>{
  try{
    const r = await fetch("/ping");
    const d = await r.json();
    if (d.status === "ok") showToast(`Backend läuft (Port ${d.port})`, "ok");
    else showToast("Backend antwortet mit Fehler.", "warn");
  }catch(e){
    console.error(e);
    showToast("Backend nicht erreichbar.", "error");
  }
});
 
clearPdfBtn?.addEventListener("click", ()=>{
  pdfFiles = []; renderPdfs(); showToast("PDF-Liste geleert.", "ok");
});
resetAllBtn?.addEventListener("click", ()=>{
  internalFile = null; pdfFiles = []; inputInternal.value=""; inputPdfs.value="";
  renderInternal(); renderPdfs(); showToast("Zurückgesetzt.", "ok");
});
 
// Progress UI: eine Zeile pro Datei
function buildProgressUI(){
  progressList.innerHTML = "";
  const files = [];
  if (internalFile) files.push({ label: `INTERN · ${internalFile.name}`, size: internalFile.size, kind: "internal" });
  pdfFiles.forEach(f => files.push({ label: `PDF · ${f.name}`, size: f.size, kind: "pdf" }));
 
  files.forEach((f,i)=>{
    const li = document.createElement("li");
    li.innerHTML = `
      <div class="progress-file">${f.label}</div>
      <div class="progress-row">
        <div class="mini-bar"><div class="mini-fill" id="pf-${i}" style="width:0%"></div></div>
        <div class="pct" id="pt-${i}">0%</div>
      </div>`;
    progressList.appendChild(li);
  });
  return files;
}
 
// Upload mit XHR (für Upload-Progress-Events)
function uploadAndDownload(formData, perFileMeta){
  return new Promise((resolve, reject)=>{
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/compare-export");
    xhr.responseType = "blob";
 
    // Fortschritt: Upload
    const totalBytes = perFileMeta.reduce((a,b)=>a + (b.size||0), 0);
    const cumBreaks = perFileMeta.reduce((arr, f, idx)=>{
      const prev = idx===0 ? 0 : arr[idx-1];
      arr.push(prev + (f.size||0));
      return arr;
    }, []);
 
    xhr.upload.onprogress = (e)=>{
      if (!e.lengthComputable) return;
      const uploaded = e.loaded;
      const overall = totalBytes ? Math.min(100, Math.round(uploaded * 100 / totalBytes)) : 100;
      overallFill.style.width = overall + "%";
      overallPct.textContent = overall + "%";
 
      // Verteile Gesamt-Bytes auf die einzelnen Dateien
      perFileMeta.forEach((f, idx)=>{
        const start = idx === 0 ? 0 : cumBreaks[idx-1];
        const end   = cumBreaks[idx];
        let pct = 0;
        if (uploaded <= start) pct = 0;
        else if (uploaded >= end) pct = 100;
        else pct = Math.round((uploaded - start) * 100 / Math.max(1, (end - start)));
 
        const fill = document.getElementById(`pf-${idx}`);
        const txt  = document.getElementById(`pt-${idx}`);
        if (fill) fill.style.width = pct + "%";
        if (txt)  txt.textContent  = pct + "%";
      });
    };
 
    xhr.onerror = ()=> reject(new Error("XHR Fehler"));
    xhr.onload = ()=>{
      if (xhr.status !== 200){
        // Versuche Text zu lesen
        const reader = new FileReader();
        reader.onload = ()=> reject(new Error(`Serverfehler ${xhr.status}: ${reader.result}`));
        reader.readAsText(xhr.response);
        return;
      }
      resolve(xhr.response);
    };
 
    xhr.send(formData);
  });
}
 
// Export Button
exportButton.addEventListener("click", async ()=>{
  if (!internalFile){ showToast("Bitte interne Excel auswählen.", "warn"); return; }
  if (!pdfFiles.length){ showToast("Bitte mindestens eine PDF auswählen.", "warn"); return; }
 
  // FormData
  const form = new FormData();
  form.append("internalFile", internalFile);
  pdfFiles.forEach(f => form.append("pdfFiles", f));
  form.append("tolerance", tolInput.value || "0.01");
  form.append("colorize", colorize.checked ? "true" : "false");
 
  // Progress UI
  const meta = buildProgressUI();
  setOverlay(true);
  overallFill.style.width = "0%"; overallPct.textContent = "0%";
 
  try{
    const blob = await uploadAndDownload(form, meta);
    // Download
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "Ergebnis.xlsx";
    document.body.appendChild(a); a.click(); a.remove();
    window.URL.revokeObjectURL(url);
    showToast("Export abgeschlossen. Datei 'Ergebnis.xlsx' heruntergeladen.", "ok");
  }catch(e){
    console.error(e);
    showToast(`Fehler: ${e.message}`, "error");
  }finally{
    setOverlay(false);
  }
});
 