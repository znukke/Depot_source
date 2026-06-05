// NetArchAI — landing dynamique. Les formules viennent de /api/niveaux
// (généré depuis profil.py), donc le front reste synchro avec le back.

const $ = (sel) => document.querySelector(sel);
let NIVEAUX = {};

async function init() {
  try {
    NIVEAUX = await (await fetch("/api/niveaux")).json();
  } catch (e) {
    $("#cartes").innerHTML =
      "<p>Service momentanément indisponible. Réessayez plus tard.</p>";
    return;
  }
  renderCartes();
  $("#retour").onclick = () => montrer("formules");
  $("#recommencer").onclick = () => montrer("formules");
}

function montrer(section) {
  for (const id of ["formules", "questionnaire", "resultat"]) {
    $("#" + id).classList.toggle("hidden", id !== section);
  }
}

function renderCartes() {
  $("#cartes").innerHTML = "";
  for (const [cle, n] of Object.entries(NIVEAUX)) {
    const div = document.createElement("div");
    div.className = "carte";
    div.innerHTML = `<h3>${n.titre}</h3><p>${n.accroche}</p>`;
    div.onclick = () => ouvrirFormulaire(cle);
    $("#cartes").appendChild(div);
  }
}

function ouvrirFormulaire(cle) {
  const n = NIVEAUX[cle];
  $("#form-titre").textContent = `Formule « ${n.titre} »`;
  const form = $("#form");
  form.innerHTML = "";
  for (const q of n.questions) form.appendChild(champ(q));

  const btn = document.createElement("button");
  btn.type = "submit";
  btn.className = "btn";
  btn.textContent = "Voir ma recommandation";
  form.appendChild(btn);

  form.onsubmit = (ev) => { ev.preventDefault(); soumettre(cle, n); };
  montrer("questionnaire");
}

function champ(q) {
  const wrap = document.createElement("div");
  wrap.className = "champ";
  const aide = q.aide ? `<span class="aide">${q.aide}</span>` : "";

  if (q.type === "bool") {
    wrap.innerHTML = `<div class="switch">
      <input type="checkbox" id="q_${q.cle}" data-cle="${q.cle}" data-type="bool">
      <label for="q_${q.cle}">${q.libelle}</label></div>${aide}`;
  } else if (q.type === "number" || q.type === "sites") {
    const t = q.type === "sites" ? "text" : "number";
    wrap.innerHTML = `<label for="q_${q.cle}">${q.libelle}</label>${aide}
      <input type="${t}" id="q_${q.cle}" data-cle="${q.cle}" data-type="${q.type}">`;
  } else { // tags / texte
    wrap.innerHTML = `<label for="q_${q.cle}">${q.libelle}</label>${aide}
      <input type="text" id="q_${q.cle}" data-cle="${q.cle}" data-type="tags">`;
  }
  return wrap;
}

function collecter() {
  const reponses = {};
  for (const el of document.querySelectorAll("#form [data-cle]")) {
    const cle = el.dataset.cle;
    if (el.dataset.type === "bool") reponses[cle] = el.checked;
    else if (el.value.trim() !== "") reponses[cle] = el.value.trim();
  }
  return reponses;
}

async function soumettre(cle) {
  const btn = $("#form .btn");
  btn.disabled = true; btn.textContent = "Analyse en cours…";
  try {
    const res = await fetch("/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ niveau: cle, reponses: collecter() }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Erreur");
    afficherResultat(data);
  } catch (e) {
    alert("Impossible de calculer la recommandation : " + e.message);
  } finally {
    btn.disabled = false; btn.textContent = "Voir ma recommandation";
  }
}

function afficherResultat(data) {
  $("#res-resume").textContent = data.resume_simple || data.justification || "";
  $("#res-topo").textContent = "Solution recommandée : " + data.topologie;
  $("#res-justif").textContent = data.justification || "";
  const pdf = $("#res-pdf");
  if (data.pdf_path) { pdf.href = data.pdf_path; pdf.classList.remove("hidden"); }
  else pdf.classList.add("hidden");
  montrer("resultat");
}

init();
